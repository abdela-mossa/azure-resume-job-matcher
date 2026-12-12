"""Loopback-only, synthetic offline demonstration. Never part of production ZIPs."""
from pathlib import Path
from datetime import date
from io import BytesIO
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import json, secrets, sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'azure-functions'))
from emerald.documents import validate_document, bound_extracted_text
from emerald.parsing import parse_profile
from emerald.matching import Policy, match_jobs
from emerald.salary import salary_display
from flask import Flask, request, render_template, redirect, url_for, session, abort

def load_text(data,filename):
    validate_document(data,filename)
    if filename.lower().endswith('.docx'):
        with ZipFile(BytesIO(data)) as z:
            root=ET.fromstring(z.read('word/document.xml'))
        ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        text='\n'.join(''.join(p.itertext()) for p in root.findall('.//w:p',ns))
    elif filename.lower().endswith('.pdf'):
        from pypdf import PdfReader
        text='\n'.join(page.extract_text() or '' for page in PdfReader(BytesIO(data)).pages)
    else:raise ValueError('Choose a synthetic PDF or DOCX')
    return bound_extracted_text(text)

def calculate(data,filename):
    jobs=json.loads((ROOT/'samples/jobs.json').read_text(encoding='utf-8'))
    text=load_text(data,filename)
    profile=parse_profile(text,Policy(),{},date(2026,12,7),jobs=jobs)
    return match_jobs(profile,jobs,Policy())

def create_app():
    app=Flask(__name__,template_folder=str(ROOT/'web-app/templates'),static_folder=str(ROOT/'web-app/static'))
    app.secret_key=secrets.token_bytes(32);app.config['MAX_CONTENT_LENGTH']=5*1024*1024+65536
    saved={}
    @app.before_request
    def local_only():
        if request.remote_addr not in ('127.0.0.1','::1',None):abort(403)
        if 'csrf' not in session:session['csrf']=secrets.token_urlsafe(24)
        if request.method=='POST' and not secrets.compare_digest(request.form.get('csrf_token',''),session['csrf']):abort(403)
    @app.after_request
    def label(response):
        if response.mimetype=='text/html':
            response.set_data(response.get_data().replace(b'<body>',b'<body><p role="note">LOCAL SYNTHETIC DEMO: no Azure, Defender, SQL, Boards or identity calls. Documents stay in memory; results use this demo session.</p>'))
        response.headers['Cache-Control']='no-store';return response
    app.jinja_env.filters['salary_display']=salary_display
    from urllib.parse import urlsplit
    app.jinja_env.filters['job_link']=lambda v:v if isinstance(v,str) and urlsplit(v).scheme=='https' and not urlsplit(v).username else None
    @app.context_processor
    def context():return {'csrf_token':session['csrf'],'service_available':True,'resume_available':True,'idempotency_key':'local-only'}
    @app.route('/',methods=['GET','POST'])
    def index():
        if request.method=='POST':
            f=request.files.get('resume')
            if not f:return render_template('index.html',error='Choose samples/resume.pdf or samples/resume.docx'),400
            try:matches=calculate(f.read(5*1024*1024+1),f.filename or '')
            except Exception:return render_template('index.html',error='This demo accepts valid synthetic PDF/DOCX examples only.'),400
            sid=session.get('sid') or secrets.token_urlsafe(24);session['sid']=sid;saved[sid]=matches
            return redirect(url_for('results'))
        return render_template('index.html')
    @app.get('/results')
    def results():
        result=saved.get(session.get('sid'))
        return render_template('results.html',results_confirmed=result is not None,state='ready' if result else 'empty' if result==[] else 'unavailable',matches=result or [])
    @app.get('/analytics')
    def analytics():
        from collections import Counter
        jobs=json.loads((ROOT/'samples/jobs.json').read_text(encoding='utf-8'))
        report={'state':'ready','analytics_confirmed':True,'stored_total':len(jobs),'active_total':sum(j['active'] for j in jobs),'inactive_total':sum(not j['active'] for j in jobs),'last_updated':'2026-12-07T00:00:00Z'}
        for label,subset in [('',[j for j in jobs if j['active']]),('inactive_',[j for j in jobs if not j['active']]),('all_',jobs)]:
            for dimension in ('category','country'):
                counts=Counter(j['title'] if dimension=='category' else j['location'].split(', ')[-1] for j in subset)
                report[label+dimension+'_counts']=[{'label':k,'count':v} for k,v in counts.items()]
        return render_template('analytics.html',**report)
    @app.get('/contact')
    def contact():return '<h1>Contact</h1><p>Contact requests are temporarily unavailable in this offline demo. Nothing is saved or sent.</p><a href="/">Home</a>'
    @app.get('/how-it-works')
    def how_it_works():return '<h1>Local demo</h1><p>Real validation, parsing and matching; local PDF/XML text extraction substitutes for Azure Read. No malware scanning is simulated as Clean.</p><a href="/">Home</a>'
    @app.get('/about')
    def about():return '<h1>Emerald Resume Scanner &amp; Job Matcher</h1><a href="/">Home</a>'
    @app.get('/privacy')
    def privacy():return '<h1>Privacy</h1><p>Use synthetic files only. In-memory demo data disappears when the process stops.</p><a href="/">Home</a>'
    @app.get('/faq')
    def faq():return redirect(url_for('how_it_works'))
    @app.get('/health/live')
    def live():return {'mode':'local-synthetic','azure_calls':0}
    return app

if __name__=='__main__':
    print('Open http://127.0.0.1:5051 — SYNTHETIC OFFLINE DEMO; no Azure calls')
    create_app().run(host='127.0.0.1',port=5051,debug=False)
