"""Public Flask UI backed exclusively by configured Final Azure services."""

from pathlib import Path

from flask import Flask, render_template, request, g, redirect, url_for, jsonify
from urllib.parse import urlsplit
import os
import secrets
import hmac
import uuid
import time
from emerald.telemetry import measurement
from emerald.upload_diagnostics import upload_attempt, upload_stage
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from emerald.errors import Invalid, Denied, Unavailable
from emerald.runtime import get_backend, get_staff_backend
from werkzeug.exceptions import RequestEntityTooLarge

app = Flask(__name__)


def csrf_signer():
    secret=os.environ.get('EMERALD_SECRET','')
    if len(secret)<32: raise Unavailable('Service unavailable')
    return URLSafeTimedSerializer(secret,salt='emerald-csrf-v1')


@app.before_request
def request_context():
    g.started_at=time.monotonic()
    if request.path=='/contact':
        request.max_content_length=MAX_FILE_BYTES+128*1024
    g.cookie=None; g.csrf_cookie=None; g.csrf=''; g.backend=None; g.available=False
    if request.path.startswith(('/staff/','/api/staff/')): return  # Entra auth precedes any SQL/session composition.
    if request.path=='/health/ready' or request.path.startswith('/static/'): return
    try:
        signer=csrf_signer()
        try: g.csrf=signer.loads(request.cookies.get('__Host-emerald-csrf',''),max_age=86400)
        except (BadSignature,SignatureExpired): g.csrf=secrets.token_urlsafe(32)
        g.csrf_cookie=signer.dumps(g.csrf)
        if os.environ.get('EMERALD_BACKEND_ENABLED')=='true':
            g.backend=get_backend(); g.backend.require_serving()
            try:
                _,row=g.backend.session(request.cookies.get('__Host-emerald-session',''))
                g.csrf=row['csrf']
            except Denied:
                if request.method!='GET': raise
                g.cookie,g.csrf=g.backend.new_session()
            g.csrf_cookie=signer.dumps(g.csrf)
            if request.path=='/contact':
                if os.environ.get('EMERALD_SUPPORT_ENABLED')!='true': raise Unavailable('Support unavailable')
                g.backend.require_component('support')
            g.available=True
    except Exception:
        # Never include SDK details, tokens, file names or personal data in logs/copy.
        g.available=False


def enforce_csrf():
    token=request.form.get('csrf_token','')
    try: expected=csrf_signer().loads(request.cookies.get('__Host-emerald-csrf',''),max_age=86400)
    except (BadSignature,SignatureExpired): raise Denied('Invalid request') from None
    if not isinstance(token,str) or not isinstance(expected,str) or not hmac.compare_digest(token,expected):
        raise Denied('Invalid request')


@app.context_processor
def public_context():
    return {'csrf_token':getattr(g,'csrf',''), 'service_available':getattr(g,'available',False),
            'resume_available':getattr(g,'available',False) and os.environ.get('EMERALD_RESUME_INTAKE_ENABLED','true')=='true',
            'idempotency_key':getattr(g,'idempotency',secrets.token_urlsafe(24)),
            'contact_mode':os.environ.get('EMERALD_CONTACT_MODE','demo'),
            'contact_attachments_available':os.environ.get('EMERALD_CONTACT_ATTACHMENTS_ENABLED')=='true' and os.environ.get('EMERALD_RELEASE_ACCESS_READY')=='true'}

MAX_FILE_BYTES = 5 * 1024 * 1024
# Leave room for multipart form headers while separately enforcing the file limit.
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_BYTES + 64 * 1024
# Werkzeug reads multipart data in 64 KiB chunks and can retain boundary bytes
# between reads. Give that buffer headroom; this does not change the file limit.
app.config["MAX_FORM_MEMORY_SIZE"] = 128 * 1024
app.config["MAX_FORM_PARTS"] = 10


def validate_format(data, extension):
    from emerald.documents import validate_upload
    try: validate_upload(data,'resume'+extension)
    except Invalid as exc: return str(exc)
    return None


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        return render_template("index.html")
    upload=None
    with upload_attempt() as trace:
        try:
            upload_stage('R03')
            upload=request.files.get('resume')
            upload_stage('R04')
            if upload is None or not upload.filename or not upload.filename.strip(): raise Invalid('Choose a PDF or DOCX resume first.')
            extension=Path(upload.filename).suffix.lower()
            if extension not in {'.pdf','.docx'}: raise Invalid('Only PDF and DOCX files are supported.')
            data=upload.stream.read(MAX_FILE_BYTES+1)
            if not data: raise Invalid('The selected file is empty. Choose a resume with content.')
            if len(data)>MAX_FILE_BYTES: raise RequestEntityTooLarge()
            error=validate_format(data,extension)
            if error: raise Invalid(error)
            upload_stage('R01'); enforce_csrf()
            if not g.available:
                upload_stage(getattr(g,'upload_preflight_stage','R02'))
                raise Unavailable('Unavailable')
            upload_stage('R02')
            if os.environ.get('EMERALD_RESUME_INTAKE_ENABLED','true')!='true':
                raise Unavailable('Resume intake temporarily unavailable')
            g.backend.upload(request.cookies.get('__Host-emerald-session',''),request.form['csrf_token'],data,upload.filename)
            return redirect(url_for('processing'),code=303)
        except Exception as exc:
            trace.failure()
            if isinstance(exc,RequestEntityTooLarge):
                message='The file is too large or the request exceeds a safety limit. Choose one PDF or DOCX file of 5 MB or less, without extra form fields.'; status=413
            elif isinstance(exc,Invalid):
                # Only our fixed local validator messages are shown. Provider exceptions never are.
                message=(str(exc) if trace.stage=='R04' else 'The resume could not be accepted. Check the file requirements, refresh the page and try again.'); status=400
            else: message='Your request could not be completed. Please try again later.'; status=503
            return render_template('index.html',error=message,error_reference=trace.reference,error_stage=trace.stage),status
        finally:
            if upload is not None: upload.close()


@app.get("/how-it-works")
def how_it_works():
    return render_template("how.html", title="How it works")


@app.get("/about")
def about():
    return render_template("about.html", title="About Us")


@app.route("/contact",methods=['GET','POST'])
def contact():
    # Explicit Web activation remains off until the Contact cloud gate passes.
    if request.method=='POST' and os.environ.get('EMERALD_CONTACT_MODE','demo')!='live':
        return render_template('contact.html',title='Contact Us',contact_error='Contact requests are temporarily unavailable'),503
    if request.method=='GET': return render_template('contact.html',title='Contact Us')
    files=[]; received=[]; values={}
    with upload_attempt() as trace:
        try:
            upload_stage('C11')
            values={k:request.form.get(k,'')[:limit] for k,limit in [('name',120),('email',254),('category',30),('subject',160),('message',2000),('error_reference',120)]}
            g.idempotency=request.form.get('idempotency_key','')[:100]
            received=[part for _,parts in request.files.lists() for part in parts]
            upload_stage('C04')
            selected=[part for part in received if part.filename]
            if any(not part.filename and part.read(1) for part in received): raise Invalid('Choose a named attachment.')
            if selected and (os.environ.get('EMERALD_CONTACT_ATTACHMENTS_ENABLED')!='true' or os.environ.get('EMERALD_RELEASE_ACCESS_READY')!='true'):
                raise Invalid('Attachments are currently unavailable.')
            if len(selected)>1 or any(name!='attachments' for name,parts in request.files.lists() if any(part.filename for part in parts)):
                raise Invalid('Choose at most one attachment.')
            files=[(part.read(MAX_FILE_BYTES+1),part.filename) for part in selected]
            from emerald.support import validate_support
            validate_support(request.form,files)
            upload_stage('C10'); enforce_csrf()
            if not g.available:
                upload_stage(getattr(g,'upload_preflight_stage','C01'))
                raise Unavailable('Unavailable')
            rid=g.backend.contact(request.cookies.get('__Host-emerald-session',''),request.form['csrf_token'],request.form.get('idempotency_key',''),request.form,files)
            return render_template('contact.html',title='Contact Us',receipt={'confirmed':True,'reference':rid})
        except Exception as exc:
            trace.failure()
            if isinstance(exc,RequestEntityTooLarge): message='The request exceeds the safety limit. Choose one file up to 5 MB.'; status=413
            elif isinstance(exc,Invalid): message=(str(exc) if trace.stage=='C04' else 'Please check the fields, refresh the page and try again.'); status=400
            else:
                message='Contact requests are temporarily unavailable'; status=503; g.available=False
            return render_template('contact.html',title='Contact Us',contact_error=message,error_reference=trace.reference,error_stage=trace.stage,values=values),status
        finally:
            for attachment in received: attachment.close()



@app.get("/faq")
def faq():
    return render_template("faq.html", title="FAQ")


@app.get("/privacy")
def privacy():
    return render_template("privacy.html", title="Privacy")


@app.template_filter("salary_display")
def salary_display_filter(value):
    from emerald.salary import salary_display
    return salary_display(value)


@app.template_filter("job_link")
def job_link(value):
    """Only render web URLs from the future validated job dataset."""
    if not isinstance(value, str):
        return None
    try:
        url = urlsplit(value)
        if url.scheme.lower() in {"https", "http"} and url.hostname and not url.username and not any(ord(c) < 32 for c in value):
            return value
    except ValueError:
        pass
    return None


def presented_resume(row):
    """Presentation only; retain queue retries and persisted state unchanged."""
    shown=dict(row)
    try: reference=str(uuid.UUID(str(row.get('error_reference'))))
    except (ValueError,TypeError,AttributeError):reference=None
    shown['error_reference']=reference
    if row.get('state')=='queued' and reference:shown['state']='retrying'
    return shown


@app.get("/processing")
def processing():
    try:
        if not g.available: raise Unavailable('Unavailable')
        row=g.backend.status(request.cookies.get('__Host-emerald-session',''))
        if not row: raise Denied('Missing')
        row=presented_resume(row)
        if row['state']=='completed':
            return redirect(url_for('results'))
        return render_template('processing.html',title='Processing',state=row['state'],processing_confirmed=True,error_reference=row.get('error_reference'))
    except Denied:
        return render_template('processing.html',title='Processing',state='expired',processing_confirmed=True)
    except Exception:
        return render_template('processing.html',title='Processing',state='unavailable')


@app.get("/results")
def results():
    try:
        if not g.available: raise Unavailable('Unavailable')
        row,matches=g.backend.results(request.cookies.get('__Host-emerald-session',''))
        if not row: raise Denied('Missing')
        row=presented_resume(row)
        if row['state']!='completed':
            return render_template('results.html',title='Job matches',state='regional-unavailable' if row['state']=='regional-unavailable' else 'loading' if row['state'] in {'waiting','queued','processing','retrying'} else 'failed',results_confirmed=True,processing_state=row['state'],matches=[],error_reference=row.get('error_reference'))
        return render_template('results.html',title='Job matches',state=row.get('result_state') or ('ready' if matches else 'empty'),results_confirmed=True,matches=matches)
    except Denied:
        return render_template('results.html',title='Job matches',state='expired',results_confirmed=True,matches=[])
    except Exception:
        return render_template('results.html',title='Job matches',state='unavailable',matches=[])


@app.get("/analytics")
def analytics():
    try:
        if not g.available or g.backend is None: raise Unavailable('Job statistics unavailable')
        report=g.backend.job_analytics()
        return render_template("analytics.html",title="Aggregate analytics",**report)
    except Exception:
        # No SQL/provider details or fabricated zeroes are exposed on failure.
        return render_template("analytics.html",title="Aggregate analytics",state="unavailable",analytics_confirmed=False)


@app.get('/health/ready')
def readiness():
    try:
        backend=get_backend(); backend.require_serving()
        return '',200
    except Exception: return '',503


@app.get('/processing/status')
def processing_status():
    try:
        if not g.available: raise Unavailable('Unavailable')
        row=g.backend.status(request.cookies.get('__Host-emerald-session',''))
        if not row: raise Denied('Missing')
        row=presented_resume(row)
        return jsonify(state=row['state'],error_reference=row.get('error_reference') if row['state']=='retrying' else None)
    except Denied: return jsonify(state='expired'),410
    except Exception: return jsonify(state='unavailable'),503


@app.errorhandler(RequestEntityTooLarge)
def too_large(_error):
    return render_template("index.html", error="The upload request exceeds a safety limit. Choose one PDF or DOCX of 5 MB or less, without extra form fields."), 413


@app.after_request
def response_headers(response):
    if getattr(g,'started_at',None) and os.environ.get('EMERALD_BACKEND_ENABLED')=='true':
        measurement('request_duration_ms',int((time.monotonic()-g.started_at)*1000))
    if getattr(g,'csrf_cookie',None):
        response.set_cookie('__Host-emerald-csrf',g.csrf_cookie,secure=True,httponly=True,samesite='Lax',max_age=86400,path='/')
    if getattr(g,'cookie',None):
        response.set_cookie('__Host-emerald-session',g.cookie,secure=True,httponly=True,samesite='Lax',max_age=86400,path='/')
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers.setdefault("Content-Security-Policy", "default-src 'self'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'self'")
    return response


from emerald.staff_viewer import register as register_staff_viewer
register_staff_viewer(app,lambda:get_staff_backend())

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
