"""One consented upload through real app interfaces inside the deployed web SCM process.

No HTTP listener, public route, synthetic data, parser bypass or local backend.
Defaults to preparation only. Owner uploads this reviewed script separately to SCM.
"""
import argparse
from contextlib import contextmanager
from datetime import datetime,timezone
import hashlib
from html.parser import HTMLParser
from io import BytesIO
import os
from pathlib import Path
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.operator_common import checked_approval,write_private_report

class TokenParser(HTMLParser):
    token=None
    def handle_starttag(self,tag,attrs):
        fields=dict(attrs)
        if tag=='input' and fields.get('name')=='csrf_token': self.token=fields.get('value')

def proof_preconditions(record,app_root):
    if record.get('region')!='canadacentral' or os.environ.get('EMERALD_REGION')!='canadacentral':
        raise ValueError('Central only')
    if not os.environ.get('WEBSITE_SITE_NAME') or os.environ['WEBSITE_SITE_NAME']!=record.get('webAppName'):
        raise ValueError('Run inside the exact deployed web SCM environment')
    secret=os.environ.get('EMERALD_SECRET','')
    if len(secret)<32 or secret.startswith('@Microsoft.KeyVault('):
        raise ValueError('Actual resolved vault configuration required; no placeholder/fallback secret')
    for key in ('publicIngressDeniedVerified','operatorScmRestrictedVerified','normalWorkerScanPathVerified','consentedRealResume','earlyErasureApproved','budgetAndCreditVerified'):
        if record.get(key) is not True: raise ValueError('Actual proof prerequisites required')
    if any(os.environ.get(k)!='false' for k in ('EMERALD_SERVING_ENABLED','EMERALD_SUPPORT_ENABLED','EMERALD_WORKERS_ENABLED')):
        raise ValueError('Deployed web gates must remain closed')
    end=datetime.fromisoformat(record['proofEndsUtc'].replace('Z','+00:00'))
    start=datetime.fromisoformat(record['proofStartedUtc'].replace('Z','+00:00'))
    now=datetime.now(timezone.utc)
    if start.tzinfo is None or end.tzinfo is None or not start<=now<end or (end-start).total_seconds()>86400:
        raise ValueError('Proof window must be at most 24 hours')
    if end>datetime(2026,11,24,tzinfo=timezone.utc): raise ValueError('Proof exceeds conservative credit-expiry boundary')
    if hashlib.sha256((app_root/'app.py').read_bytes()).hexdigest()!=record.get('appSha256'):
        raise ValueError('App differs from reviewed artifact')

@contextmanager
def private_process_flags():
    # os.environ affects this one SCM process, never the site's Azure settings/ingress.
    flags={'EMERALD_BACKEND_ENABLED':'true','EMERALD_SERVING_ENABLED':'true','EMERALD_WORKERS_ENABLED':'false','EMERALD_SUPPORT_ENABLED':'false'}
    old={key:os.environ.get(key) for key in flags}
    os.environ.update(flags)
    try: yield
    finally:
        for key,value in old.items():
            if value is None: os.environ.pop(key,None)
            else: os.environ[key]=value

def exercise(record,app_root,resume,report,*,wait_seconds=600):
    proof_preconditions(record,app_root)
    if not 1<=wait_seconds<=600: raise ValueError('Bounded wait required')
    # Only one bounded, consented real file. Neither path nor bytes enter output.
    with Path(resume).open('rb') as stream: data=stream.read(5*1024*1024+1)
    if not data or len(data)>5*1024*1024 or hashlib.sha256(data).hexdigest()!=record.get('resumeSha256'):
        raise ValueError('Consented file mismatch or size limit')
    sys.path.insert(0,str(app_root))
    with private_process_flags():
        from app import app
        from emerald.runtime import get_backend
        # Real composition; do not replace get_backend, credentials or adapters.
        backend=get_backend()
        with app.test_client() as client:
            homepage=client.get('/',base_url='https://localhost')
            parser=TokenParser(); parser.feed(homepage.get_data(as_text=True))
            if homepage.status_code!=200 or not parser.token: raise ValueError('Normal session/form unavailable')
            session_cookie=client.get_cookie('__Host-emerald-session')
            if session_cookie is None: raise ValueError('Normal session ownership unavailable')
            _,session=backend.session(session_cookie.value)
            write_private_report(report,{'sessionHash':session['session_hash'],'requiresEarlyErasure':True,'externalInventoryStillRequired':True})
            posted=client.post('/',base_url='https://localhost',data={'csrf_token':parser.token,'resume':(BytesIO(data),Path(resume).name)},follow_redirects=False)
            del data
            if posted.status_code!=303: raise ValueError('Normal secured upload did not confirm')
            row=backend.status(session_cookie.value)
            if not row: raise ValueError('SQL upload receipt unavailable')
            # Persist only bounded opaque references immediately, so failure still has an erasure scope.
            write_private_report(str(report)+'.upload.json',{'uploadId':str(row['id']),'sessionHash':row['session_hash'],'stateAtReceipt':row['state'],'requiresEarlyErasure':True})
            deadline=min(time.monotonic()+wait_seconds,time.monotonic()+max(0,(datetime.fromisoformat(record['proofEndsUtc'].replace('Z','+00:00'))-datetime.now(timezone.utc)).total_seconds()))
            while time.monotonic()<deadline:
                response=client.get('/processing/status',base_url='https://localhost')
                state=(response.get_json(silent=True) or {}).get('state')
                if response.status_code!=200 or state in {'failed','timed-out','expired'}: raise ValueError('Proof did not complete; retain receipt for cleanup')
                if state=='completed':
                    saved,matches=backend.results(session_cookie.value)
                    if not saved or str(saved['id'])!=str(row['id']) or saved['state']!='completed': raise ValueError('Exact saved upload not confirmed')
                    result_state=saved.get('result_state')
                    if result_state not in {'ready','empty','no-jobs'} or len(matches)>5 or (result_state=='ready')!=bool(matches):
                        raise ValueError('Actual saved-result state is inconsistent')
                    from flask import template_rendered
                    observed=[]
                    def observe(sender,template,context,**extra):
                        observed.append((template.name,context.get('state'),context.get('results_confirmed')))
                    with template_rendered.connected_to(observe,app):
                        result=client.get('/results',base_url='https://localhost')
                    if result.status_code!=200 or not observed or observed[-1]!=('results.html',result_state,True):
                        raise ValueError('Normal result presentation did not confirm actual saved state')
                    outcome={'processing':'completed','resultsState':result_state,'matchCount':len(matches),'resultsPageHttpStatus':200}
                    write_private_report(str(report)+'.completed.json',outcome)
                    return outcome
                # This operator script is owner-run later, not an assistant waiting loop.
                time.sleep(5)
            raise ValueError('Bounded wait ended; inspect real state and clean recorded upload')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute',action='store_true'); parser.add_argument('--approval-file')
    parser.add_argument('--app-root',default='/home/site/wwwroot'); parser.add_argument('--resume'); parser.add_argument('--report')
    args=parser.parse_args()
    if not args.execute:
        print('PREPARATION ONLY: owner runs one real upload through private SCM process; no service contacted.'); return
    try:
        record=checked_approval(args.approval_file,'central-proof')
        outcome=exercise(record,Path(args.app_root),args.resume,args.report)
        print('Real processing and result-page checks completed. No accuracy, recovery or erasure claim. Clean the private receipt scope.')
    except Exception:
        raise SystemExit('Proof stopped. Preserve any private receipt and perform scoped cleanup; no fabricated success.') from None

if __name__=='__main__': main()
