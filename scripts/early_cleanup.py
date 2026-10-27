"""Owner-only bounded deletion executor between SSMS Prepare and Finalize phases.

No serving API, scan release, work cancellation or fabricated acknowledgment.
No signing secret is needed. Uses Abdela's explicit Azure CLI identity, never app fallback.
"""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace
from urllib.parse import urlsplit
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.operator_common import checked_approval,operator_identity,write_private_report

def operator_settings(record):
    if not re.fullmatch(r'[a-z0-9-]+\.database\.windows\.net',record.get('sqlServer','')) or record.get('sqlDatabase')!='emerald':
        raise ValueError('Explicit project SQL target required')
    endpoints=record.get('originalBlobEndpoints',[])
    if not 1<=len(endpoints)<=2 or len(set(endpoints))!=len(endpoints): raise ValueError('One or two reviewed original regional endpoints required')
    for endpoint in endpoints:
        parsed=urlsplit(endpoint)
        if parsed.scheme!='https' or not parsed.hostname or not parsed.hostname.endswith('.blob.core.windows.net') or parsed.path or parsed.query or parsed.fragment or parsed.username or parsed.port:
            raise ValueError('Exact original Azure storage endpoint required')
    return SimpleNamespace(sql_server=record['sqlServer'],sql_database='emerald',quarantine='quarantine',released_container='released',
                           boards_org=record.get('boardsOrg',''),boards_project=record.get('boardsProject',''),boards_marker=record.get('boardsMarker',''))

def scope_ids(repo,record):
    # One session/upload or case only, never an arbitrary SQL/URI passed by a website.
    kind=record.get('scope')
    if kind=='proof':
        uid=str(uuid.UUID(record['uploadId']))
        rows=repo.query("SELECT UploadId FROM dbo.Uploads WHERE UploadId=? AND Kind='resume' AND SessionHash=? AND SupportId IS NULL",uid,record['sessionHash'])
        if len(rows)!=1: raise ValueError('Exact consented proof scope missing; verify prior evidence')
        return [uid],None
    if kind=='support':
        rid=str(uuid.UUID(record['requestId']))
        rows=repo.query('SELECT RequestId FROM dbo.SupportRequests WHERE RequestId=? AND ClosedAt IS NOT NULL AND BoardItemId IS NOT NULL AND DeletionStartedAt IS NOT NULL',rid)
        if len(rows)!=1: raise ValueError('SSMS-prepared, closed support scope required')
        files=repo.query('SELECT UploadId FROM dbo.Uploads WHERE SupportId=?',rid)
        if len(files)>10: raise ValueError('Scope exceeds bound')
        return [str(r['UploadId']) for r in files],rid
    raise ValueError('Unknown cleanup scope')

def run_deletions(repo,record,blobs,boards):
    if not all(record.get(key) is True for key in ('earlyErasureApproved','workersQuiescedVerified','orphanInventoryReviewed')):
        raise ValueError('Scoped erasure, quiescence and original-storage review required')
    uploads,rid=scope_ids(repo,record)
    parents=uploads+([rid] if rid else [])
    # Enumerate only prepared deletion tasks; do not create/cancel any work here.
    tasks=[]
    for parent in parents:
        tasks+=repo.query("SELECT OutboxId,Kind,AggregateId FROM dbo.Outbox WHERE AggregateId=? AND Kind IN ('delete-blob','delete-board')",parent)
    if len(tasks)!=len(uploads)+(1 if rid else 0): raise ValueError('Prepare exact deletion tasks in SSMS first')
    completed=0
    for task in tasks:
        oid=str(task['OutboxId'])
        claimed=repo.query("UPDATE dbo.Outbox WITH(ROWLOCK) SET LeaseToken=NEWID(),LeaseUntil=DATEADD(minute,5,SYSUTCDATETIME()),Attempts=Attempts+1 OUTPUT inserted.LeaseToken AS token,inserted.Payload AS payload WHERE OutboxId=? AND CompletedAt IS NULL AND (LeaseUntil IS NULL OR LeaseUntil<SYSUTCDATETIME())",oid)
        if not claimed:
            done=repo.query('SELECT OutboxId FROM dbo.Outbox WHERE OutboxId=? AND CompletedAt IS NOT NULL',oid)
            if not done: raise ValueError('Deletion lease busy; no completion inferred')
            continue
        token=str(claimed[0]['token']); body=json.loads(claimed[0]['payload'])
        try:
            repo.renew_outbox(oid,token)
            if task['Kind']=='delete-board':
                if not rid: raise ValueError('Boards scope mismatch')
                boards.delete_case(body['board_id'],rid)  # Existing active/Recycle Bin/permission verification.
            else:
                uri=body['blob_uri']; endpoint=next((e for e in record['originalBlobEndpoints'] if uri.startswith(e+'/')),None)
                if endpoint is None: raise ValueError('Unapproved original account; no release/deletion')
                adapter=blobs[endpoint]
                adapter.require_local(uri,body['name'],body['container_role'])
                if body['container_role']=='released': adapter.delete_released(body['name'],body['etag'])
                elif body['container_role']=='quarantine': adapter.delete(body['name'],body['etag'])
                else: raise ValueError('Unknown container role')
            # Only supported actual deletion/verified absence allows the ordinary lease acknowledgment.
            repo.ack_outbox(oid,token); completed+=1
        except Exception:
            from emerald.errors import LeaseLost
            try: repo.retry_outbox(oid,token)
            except LeaseLost: pass
            raise
    if rid:
        if record.get('gmailAndTrashVerified') is not True or not re.fullmatch(r'[A-Za-z0-9_-]{8,100}',record.get('mailEvidenceReference','')):
            raise ValueError('Staff must actually verify delegated Gmail and Trash deletion; retain SQL until then')
        repo.confirm_mail_cleanup(rid)  # Actual recording time, not supplied/backdated evidence.
    return {'scope':record['scope'],'acknowledgedThisRun':completed,'sqlFinalizeStillRequired':True}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute',action='store_true'); parser.add_argument('--approval-file'); parser.add_argument('--report')
    args=parser.parse_args()
    if not args.execute:
        print('PREPARATION ONLY: SSMS Prepare -> genuine scoped external deletion -> SSMS Finalize. No service contacted.'); return
    try:
        record=checked_approval(args.approval_file,'early-cleanup')
        settings=operator_settings(record); operator_identity(record)
        from azure.identity import AzureCliCredential
        from emerald.azure_adapters import ManagedSql,BlobAdapter,BoardsAdapter
        from emerald.repository import SqlRepository
        credential=AzureCliCredential()
        adapters={}
        for endpoint in record['originalBlobEndpoints']:
            adapters[endpoint]=BlobAdapter(SimpleNamespace(**vars(settings),blob_endpoint=endpoint),credential)
        boards=None
        if record.get('scope')=='support':
            if not settings.boards_org or not settings.boards_project or not re.fullmatch(r'Custom\.[A-Za-z0-9]+',settings.boards_marker): raise ValueError('Actual support project/marker required')
            boards=BoardsAdapter(settings,credential)
        outcome=run_deletions(SqlRepository(ManagedSql(settings,credential)),record,adapters,boards)
        write_private_report(args.report,{**outcome,'recordedUtc':datetime.now(timezone.utc).isoformat()})
        print('Scoped external deletion phase finished. Verify real records and execute reviewed SSMS Finalize; no infrastructure deleted.')
    except Exception:
        raise SystemExit('Cleanup stopped. Preserve SQL/Outbox and retry genuine failures; no successful erasure claimed.') from None

if __name__=='__main__': main()
