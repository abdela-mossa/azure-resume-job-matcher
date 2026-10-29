"""Offline plan by default; explicit operator cleanup against actual Azure only."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('operation',choices=['confirm-mail-deletion','cleanup-original-region','cleanup-extraction-endpoint'])
    p.add_argument('--request-id'); p.add_argument('--approval-file'); p.add_argument('--execute',action='store_true')
    args=p.parse_args()
    if not args.execute:
        print('PREPARATION ONLY: operator must verify Gmail deletion or original-region storage before a bounded cleanup. No Azure calls.'); return
    try:
        import uuid
        from azure.identity import AzureCliCredential
        from emerald.config import Settings
        from emerald.repository import SqlRepository
        from emerald.azure_adapters import ManagedSql,BlobAdapter,ReadAdapter
        from scripts.recovery import az
        approval=json.loads(Path(args.approval_file).read_text())
        if approval.get('operation')!=args.operation or approval.get('approved') is not True: raise ValueError()
        if datetime.fromisoformat(approval['expiresUtc'].replace('Z','+00:00'))<=datetime.now(timezone.utc): raise ValueError()
        az('account','set','--subscription',approval['subscriptionId'])
        if az('ad','signed-in-user','show','--query','id','--output','json')!=approval['operatorObjectId']: raise ValueError()
        settings=Settings.load(); credential=AzureCliCredential()
        repo=SqlRepository(ManagedSql(settings,credential))
        if args.operation=='confirm-mail-deletion':
            rid=str(uuid.UUID(args.request_id))
            if approval.get('requestId')!=rid or approval.get('gmailAndTrashVerified') is not True: raise ValueError()
            repo.confirm_mail_cleanup(rid)
        elif args.operation=='cleanup-extraction-endpoint':
            settings.validate('resume')
            if approval.get('readEndpoint')!=settings.read_endpoint or approval.get('originalBlobEndpoint')!=settings.blob_endpoint: raise ValueError()
            ReadAdapter(settings,credential).cleanup()
        else:
            settings.validate('scan')
            if approval.get('originalBlobEndpoint')!=settings.blob_endpoint or approval.get('originalRegionVerified') is not True: raise ValueError()
            blobs=BlobAdapter(settings,credential); repo.prepare_cleanup()
            # Only original-account blob deletion. No scan release, queue work or Boards creation.
            pending=repo.query("SELECT TOP(100) OutboxId AS id FROM dbo.Outbox WHERE Kind='delete-blob' AND CompletedAt IS NULL AND JSON_VALUE(Payload,'$.blob_uri') LIKE ?",settings.blob_endpoint.rstrip('/')+'/%')
            for candidate in pending:
                oid=str(candidate['id'])
                claimed=repo.query("UPDATE dbo.Outbox WITH(ROWLOCK) SET LeaseToken=NEWID(),LeaseUntil=DATEADD(minute,5,SYSUTCDATETIME()),Attempts=Attempts+1 OUTPUT inserted.LeaseToken AS token,inserted.Payload AS payload WHERE OutboxId=? AND CompletedAt IS NULL AND (LeaseUntil IS NULL OR LeaseUntil<SYSUTCDATETIME())",oid)
                if not claimed: continue
                token=str(claimed[0]['token']); body=json.loads(claimed[0]['payload'])
                blobs.require_local(body['blob_uri'],body['name'],body['container_role'])
                repo.renew_outbox(oid,token)
                if body['container_role']=='released': blobs.delete_released(body['name'],body['etag'])
                else: blobs.delete(body['name'],body['etag'])
                repo.ack_outbox(oid,token)
        print('Requested operation finished. Verify the resulting record/deletion evidence privately.')
    except Exception:
        raise SystemExit('Maintenance stopped; investigate privately. No successful deletion is claimed.') from None


if __name__=='__main__': main()
