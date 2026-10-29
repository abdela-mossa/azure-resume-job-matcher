"""Operator-controlled recovery preparation. Default is offline plan only.

Execution requires explicit, current evidence and operator Azure CLI authentication.
No automatic failover, automatic failback, credential fallback or public endpoint.
"""
import argparse
from datetime import datetime,timezone,timedelta
import json
import subprocess
import sys
from pathlib import Path
from contextlib import contextmanager

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def validate_evidence(data,operation,*,now=None):
    now=now or datetime.now(timezone.utc)
    if data.get('operation')!=operation or data.get('approved') is not True:
        raise ValueError('Explicit approval for this operation is required')
    if data.get('operator') not in {'Abdela','Michael'}:
        raise ValueError('Final recovery approver/operator is required')
    checked=datetime.fromisoformat(data['verifiedUtc'].replace('Z','+00:00'))
    if checked.tzinfo is None or not now-timedelta(hours=1)<=checked<=now:
        raise ValueError('Fresh verification evidence is required')
    from decimal import Decimal,InvalidOperation
    try:
        budget=Decimal(str(data.get('totalBudget')))
        forecast=Decimal(str(data.get('predictedLifecycleCost')))
        trigger=Decimal(str(data.get('forecastTeardownCad')))
    except InvalidOperation: raise ValueError('Explicit CAD funding and forecast required') from None
    if data.get('currency')!='CAD' or budget!=Decimal('283.31') or data.get('maximumDeployedDays')!=30:
        raise ValueError('CA$283.31 is the working ceiling; contingency is not planned funding')
    if not all(data.get(k) is True for k in ('costControlsAgreed','creditExpiryVerified','billingCurrencyVerified','currentCreditValueVerified','forecastIncludesTaxAndCleanup','budgetedContinuationApproved')):
        raise ValueError('Owner-agreed cost controls and verified complete forecast are required')
    if not forecast.is_finite() or not trigger.is_finite() or trigger!=Decimal('240') or not 0<=forecast<trigger:
        raise ValueError('Notify owner and begin controlled closeout; no contingency assumption')
    started=datetime.fromisoformat(data['lifecycleStartedUtc'].replace('Z','+00:00'))
    stop=datetime.fromisoformat(data['creditStopUtc'].replace('Z','+00:00'))
    completion=datetime.fromisoformat(data['lifecycleCompletionUtc'].replace('Z','+00:00'))
    if any(t.tzinfo is None for t in (started,stop,completion)):
        raise ValueError('Explicit UTC/offset lifecycle instants required')
    if not started<=now<min(started+timedelta(days=30),stop) or not now<completion<=min(started+timedelta(days=30),stop):
        raise ValueError('Outside deployment or credit window')
    if stop>datetime(2026,11,24,tzinfo=timezone.utc): raise ValueError('Cutoff exceeds conservative credit-expiry boundary')
    checks=('identity','sameSigningSecret','storage','scanGate','extraction','sqlPermissions','application','unfinishedWorkReviewed')
    if not all(data.get('checks',{}).get(k) is True for k in checks):
        raise ValueError('All target dependency checks need actual Azure evidence')
    if operation=='failback' and data.get('forceSql'): raise ValueError('Failback must be planned, never forced')
    if operation=='failback' and data.get('databaseSynchronized') is not True:
        raise ValueError('Database synchronization must be verified before failback')
    if data.get('forceSql') and data.get('acceptUnreplicatedDataLoss') is not True:
        raise ValueError('Forced failover requires explicit data-loss acceptance')
    return data


def az(*args):
    # Arguments are never interpreted by a shell. Do not print secret-bearing output.
    completed=subprocess.run(['az',*args],check=True,capture_output=True,text=True)
    return json.loads(completed.stdout) if completed.stdout.strip() else None


def gates(group,web,worker,enabled):
    flag='true' if enabled else 'false'; disabled='false' if enabled else 'true'
    az('webapp','config','appsettings','set','-g',group,'-n',web,'--settings','EMERALD_SERVING_ENABLED='+flag,'--output','none')
    az('functionapp','config','appsettings','set','-g',group,'-n',worker,'--settings','EMERALD_WORKERS_ENABLED='+flag,'AzureWebJobs.resume_worker.Disabled='+disabled,'AzureWebJobs.poison_alert.Disabled='+disabled,'--output','none')


@contextmanager
def recovery_lease(credential,storage_name):
    import re
    from azure.storage.blob import BlobClient
    from azure.core.exceptions import ResourceExistsError
    if not re.fullmatch(r'[a-z0-9]{3,24}',storage_name): raise ValueError('Approved Canada East lock account required')
    blob=BlobClient('https://'+storage_name+'.blob.core.windows.net','ops-locks','recovery.lock',credential=credential,retry_total=2)
    try: blob.upload_blob(b'',overwrite=False)
    except ResourceExistsError: pass
    lease=blob.acquire_lease(lease_duration=-1)
    # One designated existing East-account blob fences both directions, even while SQL fails over.
    # A crashed operator requires an explicitly approved manual lease break; no auto-expiry.
    try: yield
    finally: lease.release()


def update_monitoring(data,target):
    """Re-target global metric alert; target is now serving, source is inactive."""
    import copy
    alert=data['activeOriginAlertId']
    if '/providers/Microsoft.Insights/metricAlerts/' not in alert: raise ValueError('Reviewed origin alert ID required')
    current=az('rest','--method','get','--url',alert+'?api-version=2018-03-01')
    props=copy.deepcopy(current['properties'])
    criteria=props['criteria']['allOf']
    if len(criteria)!=1 or criteria[0]['metricName']!='OriginHealthPercentage': raise ValueError('Unexpected origin alert')
    dimensions=criteria[0]['dimensions']
    if len(dimensions)!=1 or dimensions[0]['name']!='Origin': raise ValueError('Unexpected origin dimensions')
    dimensions[0]['values']=[data['apps'][target]['originUrl']]
    props['enabled']=True
    az('rest','--method','put','--url',alert+'?api-version=2018-03-01','--body',json.dumps({'location':'global','properties':props}),'--output','none')
    # Both workspaces keep operational alerts. Standby observation on the serving
    # target would falsely report inactivity; re-enable source only after its return.
    for region in ('canadacentral','canadaeast'):
        rule=data['apps'][region]['standbyAlertId']
        if '/providers/Microsoft.Insights/scheduledQueryRules/' not in rule: raise ValueError('Reviewed standby alert ID required')
        az('rest','--method','patch','--url',rule+'?api-version=2023-12-01','--body',json.dumps({'properties':{'enabled':False}}),'--output','none')


def execute(data,operation):
    from azure.identity import AzureCliCredential
    from emerald.config import Settings
    from emerald.azure_adapters import ManagedSql
    from emerald.repository import SqlRepository
    credential=AzureCliCredential()  # explicit operator identity, not runtime fallback
    repo=SqlRepository(ManagedSql(Settings.load(),credential))
    az('account','set','--subscription',data['subscriptionId'])
    target='canadacentral' if operation=='failback' else 'canadaeast'
    source='canadaeast' if operation=='failback' else 'canadacentral'
    def origin(region,state):
        az('afd','origin','update','-g','rg-emerald-rsjm-global','--profile-name',data['profile'],'--origin-group-name','origins','--origin-name','central' if region=='canadacentral' else 'east','--enabled-state',state,'--output','none')
    identity=az('ad','signed-in-user','show','--query','id','--output','json')
    if identity!=data.get('operatorObjectId'): raise ValueError('Authenticated operator differs from approval')
    with recovery_lease(credential,data['storage']['canadaeast']):
        # Separate transactions make the SQL gate visible while retaining the operation lock.
        origin(source,'Disabled'); origin(target,'Disabled')
        for region in (source,target):
            apps=data['apps'][region]
            try: gates('rg-emerald-rsjm-'+region,apps['web'],apps['worker'],False)
            except subprocess.CalledProcessError:
                if region==target: raise
                # An unreachable source remains fenced by origin + shared SQL serving region.
        if data.get('switchSql'):
            args=['sql','failover-group','set-primary','-g','rg-emerald-rsjm-'+target,'--server',data['apps'][target]['sql'],'--name',data['failoverGroup']]
            if data.get('forceSql'): args+=['--allow-data-loss']
            role=az('sql','failover-group','show','-g','rg-emerald-rsjm-'+target,'--server',data['apps'][target]['sql'],'--name',data['failoverGroup'],'--query','replicationRole','--output','json')
            if role!='Primary': az(*args,'--output','none')
        # The listener can be unreachable until an approved SQL promotion completes.
        # Both public origins and target worker bindings are already closed.
        with repo.transaction() as c: repo.set_serving_region(c,target,False)
        # Verify target resource state through management calls without paid per-probe work.
        apps=data['apps'][target]; group='rg-emerald-rsjm-'+target
        for app,kind in [(apps['web'],'webapp'),(apps['worker'],'functionapp')]:
            if az(kind,'show','-g',group,'-n',app,'--query','state','--output','json')!='Running': raise RuntimeError('Target app is not running')
        if not repo.query("SELECT 1 AS ready WHERE DATABASEPROPERTYEX(DB_NAME(),'Updateability')='READ_WRITE'"):
            raise RuntimeError('Listener does not reach writable SQL')
        # The fresh evidence must already include real target scan/extraction/application probes.
        update_monitoring(data,target)
        with repo.transaction() as c: repo.set_serving_region(c,target,True)
        gates(group,apps['web'],apps['worker'],True)
        origin(target,'Enabled')
        # Front Door performs HEAD readiness sampling; source stays disabled after success.
        print('Target enabled for readiness probes. Verify public health and data before declaring recovery complete.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation',choices=['recover','failback'])
    parser.add_argument('--execute',action='store_true'); parser.add_argument('--evidence-file')
    args=parser.parse_args()
    if not args.execute:
        print('PREPARATION ONLY: lock, fence both regions, validate dependencies, switch SQL only if needed, open target gate, retain disabled source. No Azure calls.'); return
    try:
        data=validate_evidence(json.loads(Path(args.evidence_file).read_text()),args.operation)
        execute(data,args.operation)
    except Exception:
        # Never print CLI responses, tokens, resource settings or raw SQL exception details.
        raise SystemExit('Recovery stopped. Origins/gates may be closed. Investigate using the protected operator runbook; do not automatically reopen the source.') from None


if __name__=='__main__': main()
