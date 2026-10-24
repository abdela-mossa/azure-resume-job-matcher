"""Public Flask UI backed exclusively by configured Final Azure services."""

from io import BytesIO
from pathlib import Path
from zipfile import BadZipFile, ZipFile
import xml.etree.ElementTree as ET

from flask import Flask, render_template, request, g, redirect, url_for, jsonify
from urllib.parse import urlsplit
import os
import secrets
import hmac
import uuid
import time
from emerald.telemetry import measurement
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from emerald.errors import Invalid, Denied, Unavailable
from emerald.runtime import get_backend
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
        request.max_content_length=2*MAX_FILE_BYTES+128*1024
    g.cookie=None; g.csrf_cookie=None; g.csrf=''; g.backend=None; g.available=False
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
            'idempotency_key':getattr(g,'idempotency',secrets.token_urlsafe(24))}

MAX_FILE_BYTES = 5 * 1024 * 1024
# Leave room for multipart form headers while separately enforcing the file limit.
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_BYTES + 64 * 1024
# Werkzeug reads multipart data in 64 KiB chunks and can retain boundary bytes
# between reads. Give that buffer headroom; this does not change the file limit.
app.config["MAX_FORM_MEMORY_SIZE"] = 128 * 1024
app.config["MAX_FORM_PARTS"] = 10


def validate_format(data, extension):
    if extension == ".pdf":
        if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-1024:]:
            return "This file does not look like a valid PDF. Export it as PDF and try again."
        return None

    try:
        with ZipFile(BytesIO(data)) as archive:
            entries = archive.infolist()
            names = [entry.filename for entry in entries]
            if len(entries) > 1000 or len(names) != len(set(names)):
                return "This DOCX has an unsupported archive structure."
            if any(entry.flag_bits & 1 for entry in entries):
                return "Encrypted DOCX files are not supported."
            if sum(entry.file_size for entry in entries) > 20 * 1024 * 1024:
                return "This DOCX expands beyond the safe validation limit."
            required = ("[Content_Types].xml", "word/document.xml")
            if any(name not in names for name in required):
                return "This file does not look like a valid DOCX. Save it as DOCX and try again."
            for name, expected in (
                (required[0], "{http://schemas.openxmlformats.org/package/2006/content-types}Types"),
                (required[1], "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}document"),
            ):
                xml = archive.read(name)
                if b"<!DOCTYPE" in xml.upper() or b"<!ENTITY" in xml.upper():
                    return "This DOCX contains unsupported XML declarations."
                root = ET.fromstring(xml)
                if root.tag != expected:
                    return "This DOCX contains an invalid document structure."
                if name == required[0] and not any(
                    item.attrib.get("PartName") == "/word/document.xml"
                    and item.attrib.get("ContentType")
                    == "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
                    for item in root
                ):
                    return "This file is not a standard DOCX document."
    except (BadZipFile, KeyError, ET.ParseError, RuntimeError, NotImplementedError, ValueError, OSError):
        return "This DOCX is damaged or unsupported. Save a new copy and try again."
    return None


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "GET":
        return render_template("index.html")
    upload = request.files.get("resume")
    if upload is None:
        return render_template("index.html", error="Choose a PDF or DOCX resume first."), 400
    try:
        if not upload.filename or not upload.filename.strip():
            return render_template("index.html", error="Choose a PDF or DOCX resume first."), 400
        extension = Path(upload.filename).suffix.lower()
        if extension not in {".pdf", ".docx"}:
            return render_template("index.html", error="Only PDF and DOCX files are supported."), 400
        data = upload.stream.read(MAX_FILE_BYTES + 1)
        if not data:
            return render_template("index.html", error="The selected file is empty. Choose a resume with content."), 400
        if len(data) > MAX_FILE_BYTES:
            return render_template("index.html", error="The file is too large. Choose a file of 5 MB or less."), 413
        error = validate_format(data, extension)
        upload_bytes=data
        del data
        if error:
            return render_template("index.html", error=error), 400
        try:
            enforce_csrf()
            if g.available:
                uid=g.backend.upload(request.cookies.get('__Host-emerald-session',''),request.form['csrf_token'],upload_bytes,upload.filename)
                return redirect(url_for('processing'),code=303)
            return render_template('index.html',error='Job matching is currently unavailable. Please try again later.'),503
        except Invalid as exc:
            return render_template('index.html',error=str(exc) if not isinstance(exc,Denied) else 'Your request could not be verified. Refresh the page and try again.'),400
        except Exception:
            return render_template('index.html',error='Your request could not be completed. Please try again later.'),503
    finally:
        upload.close()


@app.get("/how-it-works")
def how_it_works():
    return render_template("how.html", title="How it works")


@app.get("/about")
def about():
    return render_template("about.html", title="About Us")


@app.route("/contact",methods=['GET','POST'])
def contact():
    if request.method=='GET': return render_template('contact.html',title='Contact Us')
    files=[]; received=[]
    try:
        enforce_csrf()
        if not g.available: raise Unavailable('Unavailable')
        received=list(request.files.values())
        if len(request.files.getlist('attachments'))>2: raise Invalid('Choose at most two files.')
        for attachment in request.files.getlist('attachments'):
            if attachment.filename:
                files.append((attachment.stream.read(MAX_FILE_BYTES+1),attachment.filename))
        g.idempotency=request.form.get('idempotency_key','')[:100]
        rid=g.backend.contact(request.cookies.get('__Host-emerald-session',''),request.form['csrf_token'],request.form.get('idempotency_key',''),request.form,files)
        return render_template('contact.html',title='Contact Us',receipt={'confirmed':True,'reference':rid})
    except RequestEntityTooLarge:
        return render_template('contact.html',title='Contact Us',contact_error='Choose at most two files, 5 MB each.'),413
    except Invalid as exc:
        return render_template('contact.html',title='Contact Us',contact_error='Please check the request fields and file limits.'),400
    except Exception:
        return render_template('contact.html',title='Contact Us',contact_error='Your request could not be accepted. Please try again later.'),503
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


@app.get("/processing")
def processing():
    try:
        if not g.available: raise Unavailable('Unavailable')
        row=g.backend.status(request.cookies.get('__Host-emerald-session',''))
        if not row: raise Denied('Missing')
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
        if row['state']!='completed':
            return render_template('results.html',title='Job matches',state='loading' if row['state'] in {'waiting','queued','processing'} else 'failed',results_confirmed=True,matches=[])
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
        return jsonify(state=row['state'])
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
    response.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'self'"
    return response


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
