"""Scoped support lifecycle. No mail sender, queue receive, broad cleanup or resume mutation."""
import json,uuid,re,time
from datetime import datetime,timedelta,timezone
from .errors import Invalid,Denied,Unavailable,LeaseLost
from .repository import rows,payload
from .final_support import activation_utc
from .storage_paths import container_for,validate_name
LIMIT=10

class Scope:
    def __init__(self,settings):
        endpoint=settings.blob_endpoint.rstrip('/')
        if not re.fullmatch(r'https://[a-z0-9]{3,24}\.blob\.core\.windows\.net',endpoint):
            raise Invalid('Exact regional storage endpoint required')
        self.prefixes={role:endpoint+'/'+container_for(settings,'support',role)+'/' for role in ('quarantine','released')}
    def sql(self,a='u'):
        return (f"{a}.Kind='support' AND {a}.Extension COLLATE Latin1_General_100_BIN2 IN ('.pdf','.png','.jpg','.jpeg') AND "
                f"(({a}.IsReleaseCopy=0 AND {a}.SourceUploadId IS NULL AND {a}.ContainerRole='quarantine' AND {a}.BlobUri COLLATE Latin1_General_100_BIN2="
                f"('{self.prefixes['quarantine']}'+LOWER(CONVERT(varchar(36),{a}.UploadId))+{a}.Extension) COLLATE Latin1_General_100_BIN2) OR "
                f"({a}.IsReleaseCopy=1 AND {a}.SourceUploadId IS NOT NULL AND {a}.ContainerRole='released' AND {a}.BlobUri COLLATE Latin1_General_100_BIN2="
                f"('{self.prefixes['released']}'+LOWER(CONVERT(varchar(36),{a}.SourceUploadId))+{a}.Extension) COLLATE Latin1_General_100_BIN2 AND EXISTS(SELECT 1 FROM dbo.Uploads original WHERE original.UploadId={a}.SourceUploadId AND original.SupportId={a}.SupportId AND original.SessionHash={a}.SessionHash AND original.IsReleaseCopy=0)))")

def prepare(repo,cut,scope):
    # First closure is the anchor even after reopening; no clock is rewritten.
    # An uncertain create without BoardItemId is never assumed absent.
    with repo.transaction() as c:
        c.execute("SELECT TOP(10) s.RequestId,s.BoardItemId,s.SessionHash,s.ClosedAt,s.CreatedAt FROM dbo.SupportRequests s WITH(UPDLOCK,HOLDLOCK) WHERE s.RetentionHold=0 AND s.ReconciliationRequired=0 AND s.HistoryIssue=0 AND s.PrematureClosure=0 AND s.CreatedAt>=? AND "
          "((s.ClosedAt>=s.CreatedAt AND s.ClosedAt<=DATEADD(day,-27,SYSUTCDATETIME())) OR (s.BoardItemId IS NULL AND s.ClosedAt IS NULL AND s.CreatedAt<=DATEADD(day,-30,SYSUTCDATETIME()) AND s.GmailReplyConfirmedAt IS NULL AND s.HandlingCompletedAt IS NULL)) "
          "AND NOT EXISTS(SELECT 1 FROM dbo.Outbox o WHERE (o.AggregateId=s.RequestId OR o.AggregateId IN(SELECT UploadId FROM dbo.Uploads WHERE SupportId=s.RequestId)) AND (o.LeaseUntil>SYSUTCDATETIME() OR o.CreatedAt<?)) "
          "AND (s.BoardItemId IS NOT NULL OR NOT EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.AggregateId=s.RequestId AND o.BoardsCreateStartedAt IS NOT NULL)) "
          "AND NOT EXISTS(SELECT 1 FROM dbo.Uploads u WHERE u.SupportId=s.RequestId AND (u.CreatedAt<? OR NOT ("+scope.sql()+"))) "
          "AND NOT EXISTS(SELECT 1 FROM dbo.Outbox unusual WHERE (unusual.AggregateId=s.RequestId AND unusual.Kind NOT IN ('support','delete-board')) OR (unusual.AggregateId IN(SELECT UploadId FROM dbo.Uploads WHERE SupportId=s.RequestId) AND unusual.Kind<>'delete-blob')) "
          "AND (SELECT COUNT(*) FROM dbo.Uploads WHERE SupportId=s.RequestId)<=2 ORDER BY s.ClosedAt,s.CreatedAt,s.RequestId",(cut,cut,cut))
        cases=rows(c)
        for case in cases:
            rid=str(case['RequestId'])
            c.execute('UPDATE dbo.SupportRequests SET DeletionStartedAt=COALESCE(DeletionStartedAt,SYSUTCDATETIME()) WHERE RequestId=?',rid)
            c.execute("SELECT UploadId,BlobUri,ETag,ContainerRole FROM dbo.Uploads WHERE SupportId=?",rid)
            for file in rows(c):
                body=payload({'blob_uri':file['BlobUri'],'name':file['BlobUri'].rsplit('/',1)[-1],'etag':file['ETag'],'kind':'support','container_role':file['ContainerRole']})
                c.execute("IF NOT EXISTS(SELECT 1 FROM dbo.Outbox WITH(UPDLOCK,HOLDLOCK) WHERE Kind='delete-blob' AND AggregateId=?) INSERT dbo.Outbox(OutboxId,Kind,AggregateId,Payload) VALUES(?,'delete-blob',?,?)",(str(file['UploadId']),str(uuid.uuid4()),str(file['UploadId']),body))
            if case['BoardItemId'] is not None:
                c.execute("IF NOT EXISTS(SELECT 1 FROM dbo.Outbox WITH(UPDLOCK,HOLDLOCK) WHERE Kind='delete-board' AND AggregateId=?) INSERT dbo.Outbox(OutboxId,Kind,AggregateId,Payload) VALUES(?,'delete-board',?,?)",(rid,str(uuid.uuid4()),rid,payload({'board_id':case['BoardItemId']})))
        return cases

def claim(repo,cut,rid,scope):
    # Only tasks belonging to this prepared, regional, post-cutoff case.
    return repo.query("DECLARE @tasks TABLE(id uniqueidentifier,lease_token uniqueidentifier,kind varchar(20),aggregate_id uniqueidentifier,payload nvarchar(max)); "
      ";WITH due AS(SELECT TOP(1) o.* FROM dbo.Outbox o WITH(UPDLOCK,READPAST,READCOMMITTEDLOCK) WHERE o.CreatedAt>=? AND o.CompletedAt IS NULL AND o.Attempts<3 AND o.AvailableAt<=SYSUTCDATETIME() AND (o.LeaseUntil IS NULL OR o.LeaseUntil<SYSUTCDATETIME()) "
      "AND EXISTS(SELECT 1 FROM dbo.SupportRequests s WHERE s.RetentionHold=0 AND s.ReconciliationRequired=0 AND s.HistoryIssue=0 AND s.PrematureClosure=0 AND s.RequestId=? AND s.CreatedAt>=? AND s.DeletionStartedAt IS NOT NULL AND ((o.Kind='delete-board' AND o.AggregateId=s.RequestId AND s.BoardItemId IS NOT NULL) OR (o.Kind='delete-blob' AND EXISTS(SELECT 1 FROM dbo.Uploads u WHERE u.UploadId=o.AggregateId AND u.SupportId=s.RequestId AND u.CreatedAt>=? AND "+scope.sql()+")))) ORDER BY o.CreatedAt,o.OutboxId) "
      "UPDATE due SET Attempts=Attempts+1,LeaseToken=NEWID(),LeaseUntil=DATEADD(minute,5,SYSUTCDATETIME()) OUTPUT inserted.OutboxId,inserted.LeaseToken,inserted.Kind,inserted.AggregateId,inserted.Payload INTO @tasks; SELECT * FROM @tasks",cut,rid,cut,cut)

def owned_case(c,cut,rid,task):
    c.execute('SELECT s.RequestId FROM dbo.SupportRequests s WITH(UPDLOCK,HOLDLOCK) JOIN dbo.Outbox o ON o.OutboxId=? WHERE s.RetentionHold=0 AND s.ReconciliationRequired=0 AND s.HistoryIssue=0 AND s.PrematureClosure=0 AND s.RequestId=? AND s.CreatedAt>=? AND s.DeletionStartedAt IS NOT NULL AND (s.ClosedAt<=DATEADD(day,-27,SYSUTCDATETIME()) OR (s.ClosedAt IS NULL AND s.BoardItemId IS NULL AND s.CreatedAt<=DATEADD(day,-30,SYSUTCDATETIME()))) AND o.LeaseToken=? AND o.LeaseUntil>SYSUTCDATETIME() AND o.CompletedAt IS NULL',(str(task['id']),rid,cut,str(task['lease_token'])))
    if not c.fetchone():raise LeaseLost('Support cleanup lease unavailable')

def execute(backend,cut,rid,task,scope,deadline=None):
    repo=backend.repo;oid=str(task['id']);body=json.loads(task['payload'])
    # Lock case against finalization/foreign scope changes through the exact provider action.
    with repo.transaction() as c:
        owned_case(c,cut,rid,task)
        if task['kind']=='delete-blob':
            c.execute('SELECT u.BlobUri,u.ETag,u.ContainerRole FROM dbo.Uploads u WHERE u.UploadId=? AND u.SupportId=? AND u.CreatedAt>=? AND '+scope.sql(),(str(task['aggregate_id']),rid,cut))
            file=c.fetchone()
            if not file:raise Denied('Support cleanup provenance unavailable')
            uri,etag,role=file
            expected={'blob_uri':uri,'name':uri.rsplit('/',1)[-1],'etag':etag,'kind':'support','container_role':role}
            if body!=expected:raise Denied('Support cleanup payload changed')
            if role=='released':
                from azure.core.exceptions import ResourceNotFoundError
                try:backend.blobs.revoke_support(uri,etag)
                except ResourceNotFoundError:pass  # Exact deletion check below still decides acknowledgement.
            backend.blobs.delete_support_exact(uri,etag,deadline=deadline)
        elif task['kind']=='delete-board':
            c.execute('SELECT BoardItemId FROM dbo.SupportRequests WHERE RequestId=?',rid);bid=c.fetchone()[0]
            if body!={'board_id':bid} or str(task['aggregate_id']).lower()!=rid.lower():raise Denied('Support Boards identity changed')
            with backend.boards.cleanup_budget(deadline-time.monotonic() if deadline else 60):
                backend.boards.delete_case(bid,rid)  # Actual marker/project/permanent-absence verification.
        else:raise Denied('Unexpected cleanup kind')
        # A provider error/uncertainty cannot become a completion receipt.
        c.execute('DECLARE @ack TABLE(id uniqueidentifier); UPDATE dbo.Outbox SET CompletedAt=SYSUTCDATETIME(),LeaseUntil=NULL,LeaseToken=NULL OUTPUT inserted.OutboxId INTO @ack WHERE OutboxId=? AND LeaseToken=? AND LeaseUntil>SYSUTCDATETIME() AND CompletedAt IS NULL; SELECT id FROM @ack',(oid,str(task['lease_token'])))
        if not c.fetchone():raise LeaseLost('Support cleanup lease lost before acknowledgement')

def retry(repo,task):
    # At most three provider task attempts; never touches a business create latch.
    repo.query_write('UPDATE dbo.Outbox SET LeaseUntil=NULL,LeaseToken=NULL,AvailableAt=DATEADD(minute,5,SYSUTCDATETIME()) WHERE OutboxId=? AND LeaseToken=? AND LeaseUntil>SYSUTCDATETIME() AND CompletedAt IS NULL',str(task['id']),str(task['lease_token']))

def finish(repo,cut,rid,scope):
    with repo.transaction() as c:
        c.execute('SELECT SessionHash,BoardItemId,GmailReplyConfirmedAt,HandlingCompletedAt,MailDeletionConfirmedAt,RetentionHold,ReconciliationRequired,HistoryIssue,PrematureClosure FROM dbo.SupportRequests WITH(UPDLOCK,HOLDLOCK) WHERE RequestId=? AND CreatedAt>=? AND DeletionStartedAt IS NOT NULL AND (ClosedAt<=DATEADD(day,-27,SYSUTCDATETIME()) OR (ClosedAt IS NULL AND BoardItemId IS NULL AND CreatedAt<=DATEADD(day,-30,SYSUTCDATETIME())))',(rid,cut));case=c.fetchone()
        if not case:return False
        owner,bid,reply,handling,mail=case[:5]
        if any(case[5:]):return False  # Preserve unresolved history; no false erasure completion.
        if (bid is not None or reply is not None or handling is not None) and mail is None:return False
        c.execute("SELECT u.UploadId FROM dbo.Uploads u WHERE u.SupportId=? AND (u.CreatedAt<? OR NOT ("+scope.sql()+") OR NOT EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.Kind='delete-blob' AND o.AggregateId=u.UploadId AND o.CompletedAt IS NOT NULL AND o.LeaseUntil IS NULL))",(rid,cut))
        if c.fetchone():return False
        if bid is not None:
            c.execute("SELECT OutboxId FROM dbo.Outbox WHERE AggregateId=? AND Kind='delete-board' AND CompletedAt IS NOT NULL AND LeaseUntil IS NULL",rid)
            if not c.fetchone():return False
        c.execute("SELECT OutboxId FROM dbo.Outbox WHERE (AggregateId=? OR AggregateId IN(SELECT UploadId FROM dbo.Uploads WHERE SupportId=?)) AND (LeaseUntil>SYSUTCDATETIME() OR (Kind IN ('delete-blob','delete-board') AND CompletedAt IS NULL))",(rid,rid))
        if c.fetchone():return False
        # Preserve unexpected resume/provider data instead of cascading it away.
        c.execute('SELECT p.UploadId FROM dbo.Profiles p JOIN dbo.Uploads u ON u.UploadId=p.UploadId WHERE u.SupportId=? UNION ALL SELECT r.UploadId FROM dbo.Results r JOIN dbo.Uploads u ON u.UploadId=r.UploadId WHERE u.SupportId=?',(rid,rid))
        if c.fetchone():return False
        c.execute('DELETE i FROM dbo.ScanInbox i JOIN dbo.Uploads u ON u.BlobUri=i.BlobUri COLLATE Latin1_General_100_BIN2 WHERE u.SupportId=?',rid)
        c.execute('UPDATE dbo.WorkerFailures SET UploadId=NULL WHERE UploadId IN(SELECT UploadId FROM dbo.Uploads WHERE SupportId=?)',rid)
        endpoint=scope.prefixes['quarantine'].rsplit('/',2)[0]
        quarantine=scope.prefixes['quarantine'].rstrip('/').rsplit('/',1)[-1]
        released=scope.prefixes['released'].rstrip('/').rsplit('/',1)[-1]
        custody=getattr(repo,'custody_region',None)
        if custody is None:
            c.execute('EXEC dbo.DeleteSupportRetentionIntents @RequestId=?,@SupportFromUtc=?,@BlobEndpoint=?,@Quarantine=?,@Released=?',(rid,cut,endpoint,quarantine,released))
        else:
            c.execute('EXEC dbo.DeleteRegionalSupportRetentionIntents @RequestId=?,@SupportFromUtc=?,@BlobEndpoint=?,@Quarantine=?,@Released=?,@WorkerRegion=?,@SourceCustodyRegion=?',(rid,cut,endpoint,quarantine,released,repo.active_region,custody))
        c.execute('DELETE dbo.Uploads WHERE SupportId=?',rid)
        c.execute('DELETE dbo.SupportRequests WHERE RequestId=?',rid)  # State events cascade, after real external evidence.
        c.execute('DELETE dbo.Sessions WHERE SessionHash=? AND ExpiresAt<=SYSUTCDATETIME() AND NOT EXISTS(SELECT 1 FROM dbo.Uploads WHERE SessionHash=?) AND NOT EXISTS(SELECT 1 FROM dbo.SupportRequests WHERE SessionHash=?)',(owner,owner,owner))
        return True

def orphans(backend,cut,now,deadline=None):
    removed=0
    for file in backend.blobs.support_orphans(cut.replace(tzinfo=timezone.utc),now-timedelta(hours=24),limit=LIMIT,deadline=deadline):
        if deadline is not None and time.monotonic()>=deadline:break
        # URI range lock prevents an uncertain registered upload from becoming an orphan by assumption.
        with backend.repo.transaction() as c:
            c.execute('SELECT UploadId FROM dbo.Uploads WITH(UPDLOCK,HOLDLOCK) WHERE BlobUri=? COLLATE Latin1_General_100_BIN2',file['uri'])
            if c.fetchone():continue
            backend.blobs.delete_support_exact(file['uri'],file['etag'],deadline=deadline);removed+=1
    return removed

def run(backend,value,*,now=None,deadline=None):
    import os
    from .support_sync import sync_boundary
    if value!=os.environ.get('EMERALD_SUPPORT_ACCEPT_FROM_UTC'):raise Invalid('Support cleanup must preserve the accepted support boundary')
    cut=sync_boundary(value);scope=Scope(backend.settings);failures=0
    deadline=deadline or time.monotonic()+60
    now=now or datetime.now(timezone.utc)
    try:orphans(backend,cut,now,deadline)
    except Exception:failures+=1
    for case in prepare(backend.repo,cut,scope):
        if time.monotonic()>=deadline:break
        rid=str(uuid.UUID(str(case['RequestId'])))
        for _ in range(3):  # One original, one released copy, one Boards item at most.
            if time.monotonic()>=deadline:break
            tasks=claim(backend.repo,cut,rid,scope)
            if not tasks:break
            task=tasks[0]
            try:execute(backend,cut,rid,task,scope,deadline)
            except Exception:
                retry(backend.repo,task);failures+=1;break
        if not finish(backend.repo,cut,rid,scope):
            import logging
            logging.getLogger('emerald.cleanup').warning('support_retention_pending reference=%s',str(uuid.uuid4()))
        # Exhausted provider tasks must remain visible rather than silently appear complete.
        if backend.repo.query("SELECT OutboxId FROM dbo.Outbox WHERE CompletedAt IS NULL AND Attempts>=3 AND (AggregateId=? OR AggregateId IN(SELECT UploadId FROM dbo.Uploads WHERE SupportId=?))",rid,rid):failures+=1
    if failures:raise Unavailable('Support cleanup needs reconciliation')
