"""Parameterized Azure SQL repository. Every write commits or rolls back; no local storage."""
from contextlib import contextmanager
from datetime import timezone
import json
import uuid
import hashlib
from .scan import canonical_etag
from .errors import Denied, Unavailable, Invalid, LeaseLost


def payload(value): return json.dumps(value,ensure_ascii=False,separators=(",",":"))

def rows(cursor):
    names=[c[0] for c in cursor.description]
    values=[]
    for record in cursor.fetchall():
        item=dict(zip(names,record))
        for k,v in item.items():
            if hasattr(v,'tzinfo') and v.tzinfo is None: item[k]=v.replace(tzinfo=timezone.utc)
        values.append(item)
    return values

class SqlRepository:
    def __init__(self,connect): self.connect=connect
    @contextmanager
    def transaction(self):
        connection=self.connect()
        try:
            cursor=connection.cursor()
            cursor.execute("SET NOCOUNT ON; SET XACT_ABORT ON; SET LOCK_TIMEOUT 10000; SET TRANSACTION ISOLATION LEVEL READ COMMITTED;")
            yield cursor
            connection.commit()
        except Exception:
            connection.rollback(); raise
        finally: connection.close()
    def query(self,sql,*params):
        with self.transaction() as c:
            c.execute(sql,params)
            return rows(c)
    def session(self,key):
        data=self.query("SELECT SessionHash AS session_hash,CsrfToken AS csrf,ExpiresAt AS expires_at FROM dbo.Sessions WHERE SessionHash=? AND ExpiresAt>SYSUTCDATETIME()",key)
        return data[0] if data else None
    def create_session(self,key,csrf):
        self.query_write("INSERT dbo.Sessions(SessionHash,CsrfToken,CreatedAt,ExpiresAt) VALUES(?,?,SYSUTCDATETIME(),DATEADD(hour,24,SYSUTCDATETIME()))",key,csrf)
    def query_write(self,sql,*params):
        with self.transaction() as c: c.execute(sql,params)
    def serving(self,region):
        return bool(self.query("SELECT Id FROM dbo.RecoveryControl WHERE Id=1 AND ServingEnabled=1 AND ServingRegion=? AND DATABASEPROPERTYEX(DB_NAME(),'Updateability')='READ_WRITE'",region))
    def reserve_quota(self,meter,maximum):
        # Quota is lifecycle-wide, not a resettable daily allowance.
        with self.transaction() as c:
            c.execute("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;")
            c.execute("SELECT Used FROM dbo.UsageCounters WITH(UPDLOCK,HOLDLOCK) WHERE CounterDate='20000101' AND Meter=?",meter)
            row=c.fetchone(); used=row[0] if row else 0
            if used>=maximum: raise Unavailable("Usage limit reached")
            if row: c.execute("UPDATE dbo.UsageCounters SET Used=Used+1 WHERE CounterDate='20000101' AND Meter=?",meter)
            else: c.execute("INSERT dbo.UsageCounters(CounterDate,Meter,Used) VALUES('20000101',?,1)",meter)
    def add_upload(self,c,record,support_id=None):
        c.execute("INSERT dbo.Uploads(UploadId,SessionHash,SupportId,Kind,BlobUri,BlobName,ETag,ContentHash,ContentBytes,Extension,ContainerRole,IsReleaseCopy,CreatedAt,ScanDeadline,ExpiresAt) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,SYSUTCDATETIME(),DATEADD(minute,10,SYSUTCDATETIME()),CASE WHEN ?='support' THEN NULL ELSE DATEADD(hour,24,SYSUTCDATETIME()) END)",
                  (record['id'],record['session_hash'],support_id,record['kind'],record['uri'],record['name'],canonical_etag(record['etag']),record['sha256'],record['size'],record['extension'],record.get('container_role','quarantine'),bool(record.get('released_copy')),record['kind']))
    def create_upload(self,record):
        with self.transaction() as c: self.add_upload(c,record)
    def request(self,request_id,owner):
        data=self.query("SELECT UploadId AS id,SessionHash AS session_hash,ExpiresAt AS expires_at,CASE WHEN ScanState='Pending' AND ScanDeadline<=SYSUTCDATETIME() THEN 'timed-out' ELSE State END AS state,ResultsState AS result_state,ErrorReference AS error_reference FROM dbo.Uploads WHERE UploadId=? AND SessionHash=?",request_id,owner)
        return data[0] if data else None
    def latest(self,owner):
        data=self.query("SELECT TOP(1) UploadId AS id,SessionHash AS session_hash,ExpiresAt AS expires_at,CASE WHEN ScanState='Pending' AND ScanDeadline<=SYSUTCDATETIME() THEN 'timed-out' ELSE State END AS state,ResultsState AS result_state,ErrorReference AS error_reference FROM dbo.Uploads WHERE SessionHash=? AND Kind='resume' ORDER BY CreatedAt DESC",owner)
        return data[0] if data else None
    def results(self,request_id,owner):
        return [json.loads(r['Payload']) for r in self.query("SELECT r.Payload FROM dbo.Results r JOIN dbo.Uploads u ON u.UploadId=r.UploadId WHERE u.UploadId=? AND u.SessionHash=? AND u.ExpiresAt>SYSUTCDATETIME() AND u.State='completed' ORDER BY r.Rank",request_id,owner)]
    def jobs(self):
        from .jobs import validate_job
        jobs=[]
        for row in self.query("SELECT JobId,Payload FROM dbo.Jobs WHERE Active=1 ORDER BY JobId"):
            job=validate_job(json.loads(row['Payload']))
            if job['job_id']!=row['JobId']: raise Unavailable('Reviewed job identity mismatch')
            job['active']=True
            jobs.append(job)
        return jobs
    def add_reviewed_jobs(self,jobs):
        with self.transaction() as c:
            from .jobs import validate_job
            for j in jobs:
                j=validate_job(j)
                c.execute("IF NOT EXISTS(SELECT 1 FROM dbo.Jobs WITH(UPDLOCK,HOLDLOCK) WHERE JobId=?) INSERT dbo.Jobs(JobId,EmployerJobId,Title,Company,Location,SourceUrl,ApplicationUrl,PostingDate,Payload) VALUES(?,?,?,?,?,?,?,?,?)",
                          (j['job_id'],j['job_id'],j.get('employer_job_id'),j['title'],j['company'],j['location'],j['source_url'],j['url'],j.get('posting_date'),payload(j)))
    def scan_result(self,event_id,uri,etag,clean):
        # Durable authenticated inbox has no FK to Uploads: early delivery is safe.
        etag=canonical_etag(etag)
        fingerprint=hashlib.sha256(payload([uri,etag,bool(clean)]).encode()).hexdigest()
        with self.transaction() as c:
            c.execute("SELECT EventHash FROM dbo.ScanInbox WITH(UPDLOCK,HOLDLOCK) WHERE EventId=?",(event_id,))
            old=c.fetchone()
            if old and old[0]!=fingerprint: raise Denied('Conflicting event identity')
            if not old:
                c.execute("INSERT dbo.ScanInbox(EventId,EventHash,BlobUri,ETag,Clean) VALUES(?,?,?,?,?)",(event_id,fingerprint,uri,etag,bool(clean)))
            c.execute("SELECT UploadId FROM dbo.Uploads WHERE BlobUri COLLATE Latin1_General_100_BIN2=? AND ETag COLLATE Latin1_General_100_BIN2=?",(uri,etag))
            row=c.fetchone()
            if row: self._apply_scan(c,str(row[0]))
        return True  # means durable event receipt, never means processing success
    def _apply_scan(self,c,uid):
        c.execute("SELECT u.UploadId,u.Kind FROM dbo.Uploads u WITH(UPDLOCK,HOLDLOCK) WHERE u.UploadId=? AND u.ScanState='Pending' AND u.State='waiting' AND u.ScanDeadline>SYSUTCDATETIME() AND (u.ExpiresAt IS NULL OR u.ExpiresAt>SYSUTCDATETIME())",(uid,))
        row=c.fetchone()
        if not row: return False
        c.execute("SELECT MIN(CAST(i.Clean AS int)) FROM dbo.ScanInbox i JOIN dbo.Uploads u ON i.BlobUri=u.BlobUri COLLATE Latin1_General_100_BIN2 AND i.ETag=u.ETag COLLATE Latin1_General_100_BIN2 WHERE u.UploadId=? AND i.ReceivedAt<u.ScanDeadline",(uid,))
        evidence=c.fetchone()
        if not evidence or evidence[0] is None: return False
        clean=bool(evidence[0]); kind=row[1]
        c.execute("UPDATE dbo.Uploads SET ScanState=?,State=?,QueuedAt=CASE WHEN ?=1 AND Kind='resume' THEN SYSUTCDATETIME() ELSE NULL END WHERE UploadId=?",('Clean' if clean else 'Blocked','queued' if clean and kind=='resume' else 'completed' if clean else 'failed',clean,uid))
        if clean and kind=='resume':
            c.execute("IF NOT EXISTS(SELECT 1 FROM dbo.Outbox WHERE Kind='process' AND AggregateId=?) INSERT dbo.Outbox(OutboxId,Kind,AggregateId,Payload) VALUES(?,'process',?,?)",(uid,str(uuid.uuid4()),uid,payload({'id':uid})))
        return True
    def reconcile_scans(self):
        with self.transaction() as c:
            c.execute("UPDATE dbo.Uploads SET State='timed-out',ScanState='TimedOut' WHERE ScanState='Pending' AND ScanDeadline<=SYSUTCDATETIME()")
            c.execute("SELECT TOP(100) UploadId FROM dbo.Uploads WHERE State='waiting' AND ScanState='Pending' ORDER BY CreatedAt")
            pending=[str(r[0]) for r in c.fetchall()]
            for uid in pending: self._apply_scan(c,uid)
    def claim_processing(self,uid,max_attempts=3):
        data=self.query("DECLARE @claimed TABLE(lease_token uniqueidentifier,id uniqueidentifier,name varchar(200),etag varchar(200),sha256 char(64),extension varchar(8),queued_at datetime2,blob_uri nvarchar(2000)); UPDATE dbo.Uploads WITH(ROWLOCK) SET State='processing',Attempts=Attempts+1,LeaseUntil=DATEADD(minute,5,SYSUTCDATETIME()),LeaseToken=NEWID() OUTPUT inserted.LeaseToken AS lease_token,inserted.UploadId AS id,inserted.BlobName AS name,inserted.ETag AS etag,inserted.ContentHash AS sha256,inserted.Extension,inserted.QueuedAt,inserted.BlobUri INTO @claimed WHERE UploadId=? AND Kind='resume' AND ScanState='Clean' AND ExpiresAt>SYSUTCDATETIME() AND Attempts<? AND (State='queued' OR (State='processing' AND LeaseUntil<SYSUTCDATETIME())); SELECT * FROM @claimed",uid,max_attempts)
        return data[0] if data else None
    def complete(self,uid,lease_token,profile,matches,*,no_jobs=False):
        with self.transaction() as c:
            c.execute("DECLARE @done TABLE(id uniqueidentifier); UPDATE dbo.Uploads SET State='completed',CompletedAt=SYSUTCDATETIME(),ResultsState=?,LeaseUntil=NULL OUTPUT inserted.UploadId INTO @done WHERE UploadId=? AND State='processing' AND ScanState='Clean' AND ExpiresAt>SYSUTCDATETIME() AND LeaseUntil>SYSUTCDATETIME() AND LeaseToken=?; SELECT id FROM @done",('no-jobs' if no_jobs else 'ready' if matches else 'empty',uid,lease_token))
            if not c.fetchone(): raise Denied("Processing lease or expiry invalid")
            c.execute("INSERT dbo.Profiles(UploadId,Payload) VALUES(?,?)",(uid,payload(profile)))
            for rank,match in enumerate(matches[:5],1):
                c.execute("INSERT dbo.Results(UploadId,JobId,Rank,Payload) VALUES(?,?,?,?)",(uid,match['job_id'],rank,payload(match)))
    def fail_processing(self,uid,lease_token,reference):
        self.query_write("UPDATE dbo.Uploads SET State=CASE WHEN Attempts>=3 THEN 'failed' ELSE 'queued' END,LeaseUntil=NULL,ErrorReference=? WHERE UploadId=? AND State='processing' AND LeaseToken=?",reference,uid,lease_token)
    def support_receipt(self,owner,key,fields,attachments):
        with self.transaction() as c:
            c.execute("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;")
            c.execute("SELECT RequestId,RequestHash FROM dbo.SupportRequests WITH(UPDLOCK,HOLDLOCK) WHERE SessionHash=? AND IdempotencyKey=?",(owner,key))
            existing=c.fetchone()
            if existing:
                if existing[1]!=fields['_request_hash']: raise Invalid('Request reference already used for different content')
                return str(existing[0])
            rid=str(uuid.uuid4())
            c.execute("INSERT dbo.SupportRequests(RequestId,SessionHash,IdempotencyKey,RequestHash,Category,Email,Subject,Message,Name,ErrorReference,CreatedAt) VALUES(?,?,?,?,?,?,?,?,?,?,SYSUTCDATETIME())",(rid,owner,key,fields['_request_hash'],fields['category'],fields['email'],fields['subject'],fields['message'],fields.get('name'),fields.get('error_reference')))
            for attachment in attachments: self.add_upload(c,attachment,rid)
            c.execute("INSERT dbo.Outbox(OutboxId,Kind,AggregateId,Payload) VALUES(?,'support',?,?)",(str(uuid.uuid4()),rid,payload({'id':rid})))
        return rid  # transaction committed before caller can confirm receipt
    def claim_outbox(self):
        # One item per claim avoids handing a batch leases that expire while waiting.
        # READCOMMITTEDLOCK permits READPAST under Azure SQL's default RCSI.
        return self.query(";WITH pending AS(SELECT TOP(1) * FROM dbo.Outbox WITH(UPDLOCK,READPAST,READCOMMITTEDLOCK) WHERE CompletedAt IS NULL AND AvailableAt<=SYSUTCDATETIME() AND (LeaseUntil IS NULL OR LeaseUntil<SYSUTCDATETIME()) AND (Attempts<3 OR Kind IN ('delete-blob','delete-board')) ORDER BY CreatedAt) UPDATE pending SET LeaseUntil=DATEADD(minute,5,SYSUTCDATETIME()),LeaseToken=NEWID(),Attempts=Attempts+1 OUTPUT inserted.OutboxId AS id,inserted.LeaseToken AS lease_token,inserted.Kind AS kind,inserted.AggregateId AS aggregate_id,inserted.Payload AS payload,inserted.Attempts AS attempt")
    def _lease_write(self,oid,token,assignment,params=()):
        with self.transaction() as c:
            c.execute("UPDATE dbo.Outbox SET "+assignment+" OUTPUT inserted.OutboxId WHERE OutboxId=? AND LeaseToken=? AND LeaseUntil>SYSUTCDATETIME() AND CompletedAt IS NULL",(*params,oid,token))
            if not c.fetchone(): raise LeaseLost('Outbox lease expired or superseded')
    def renew_outbox(self,oid,token):
        self._lease_write(oid,token,'LeaseUntil=DATEADD(minute,5,SYSUTCDATETIME())')
    def ack_outbox(self,oid,token):
        self._lease_write(oid,token,'CompletedAt=SYSUTCDATETIME(),LeaseUntil=NULL,LeaseToken=NULL')
    def retry_outbox(self,oid,token):
        self._lease_write(oid,token,'LeaseUntil=NULL,LeaseToken=NULL,AvailableAt=DATEADD(minute,5,SYSUTCDATETIME())')
    def support(self,rid):
        data=self.query("SELECT * FROM dbo.SupportRequests WHERE RequestId=? AND DeletionStartedAt IS NULL",rid)
        return data[0] if data else None
    def released_attachments(self,rid):
        return self.query("SELECT UploadId,SessionHash,Extension,ContentBytes,IsReleaseCopy,BlobUri,BlobName,ETag,ReleasedUri,ReleasedETag FROM dbo.Uploads WHERE SupportId=? AND ScanState='Clean' AND State='completed' AND (ExpiresAt IS NULL OR ExpiresAt>SYSUTCDATETIME())",rid)
    def set_board_id(self,rid,bid,oid,token):
        with self.transaction() as c:
            c.execute("SELECT OutboxId FROM dbo.Outbox WITH(UPDLOCK,HOLDLOCK) WHERE OutboxId=? AND AggregateId=? AND LeaseToken=? AND LeaseUntil>SYSUTCDATETIME() AND CompletedAt IS NULL",(oid,rid,token))
            if not c.fetchone(): raise LeaseLost('Outbox lease lost before receipt update')
            c.execute("UPDATE dbo.SupportRequests SET BoardItemId=? WHERE RequestId=? AND BoardItemId IS NULL",(bid,rid))

    def reserve_bytes(self,meter,amount,maximum):
        with self.transaction() as c:
            c.execute("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE;")
            c.execute("SELECT Used FROM dbo.UsageCounters WITH(UPDLOCK,HOLDLOCK) WHERE CounterDate='20000101' AND Meter=?",(meter,))
            row=c.fetchone(); used=row[0] if row else 0
            if amount<0 or used+amount>maximum: raise Unavailable("Usage limit reached")
            if row: c.execute("UPDATE dbo.UsageCounters SET Used=Used+? WHERE CounterDate='20000101' AND Meter=?",(amount,meter))
            else: c.execute("INSERT dbo.UsageCounters(CounterDate,Meter,Used) VALUES('20000101',?,?)",(meter,amount))
    def existing_receipt(self,owner,key,expected_hash):
        data=self.query("SELECT RequestId,RequestHash FROM dbo.SupportRequests WHERE SessionHash=? AND IdempotencyKey=?",owner,key)
        if data and data[0]['RequestHash']!=expected_hash: raise Invalid('Request reference already used for different content')
        return str(data[0]['RequestId']) if data else None
    def pending_attachments(self,rid):
        self.query_write("UPDATE dbo.Uploads SET ScanState='TimedOut',State='timed-out' WHERE SupportId=? AND ScanState='Pending' AND ScanDeadline<=SYSUTCDATETIME()",rid)
        return bool(self.query("SELECT UploadId FROM dbo.Uploads WHERE SupportId=? AND ScanState='Pending'",rid))
    def prepare_cleanup(self):
        with self.transaction() as c:
            c.execute("UPDATE dbo.Uploads SET State='timed-out',ScanState='TimedOut' WHERE ScanState='Pending' AND ScanDeadline<=SYSUTCDATETIME();")
            c.execute("UPDATE dbo.Uploads SET State='expired' WHERE Kind='resume' AND ExpiresAt<=SYSUTCDATETIME();")
            c.execute("INSERT dbo.Outbox(OutboxId,Kind,AggregateId,Payload) SELECT NEWID(),'delete-blob',u.UploadId,(SELECT u.BlobName AS name,u.ETag AS etag,u.ContainerRole AS container_role,u.BlobUri AS blob_uri FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) FROM dbo.Uploads u LEFT JOIN dbo.SupportRequests s ON s.RequestId=u.SupportId WHERE (u.State IN ('expired','failed','timed-out') OR (u.Kind='resume' AND u.State='completed') OR (s.ClosedAt<=DATEADD(day,-27,SYSUTCDATETIME()))) AND NOT EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.Kind='delete-blob' AND o.AggregateId=u.UploadId);")
            c.execute("INSERT dbo.Outbox(OutboxId,Kind,AggregateId,Payload) SELECT NEWID(),'delete-board',s.RequestId,(SELECT s.BoardItemId AS board_id FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) FROM dbo.SupportRequests s WHERE s.ClosedAt<=DATEADD(day,-27,SYSUTCDATETIME()) AND s.BoardItemId IS NOT NULL AND NOT EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.Kind='delete-board' AND o.AggregateId=s.RequestId);")
            c.execute("DELETE r FROM dbo.Results r JOIN dbo.Uploads u ON u.UploadId=r.UploadId WHERE u.State='expired'; DELETE p FROM dbo.Profiles p JOIN dbo.Uploads u ON u.UploadId=p.UploadId WHERE u.State='expired';")
            c.execute("UPDATE dbo.SupportRequests SET DeletionStartedAt=COALESCE(DeletionStartedAt,SYSUTCDATETIME()) WHERE ClosedAt<=DATEADD(day,-27,SYSUTCDATETIME())")
            c.execute("DELETE FROM dbo.ScanInbox WHERE ReceivedAt<DATEADD(day,-2,SYSUTCDATETIME())")
            # Metadata/PII removed only after external cleanup acknowledgements. Failures retry next hour.
            c.execute("DELETE e FROM dbo.ScanEvents e JOIN dbo.Uploads u ON u.UploadId=e.UploadId WHERE EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.Kind='delete-blob' AND o.AggregateId=u.UploadId AND o.CompletedAt IS NOT NULL);")
            c.execute("DELETE u FROM dbo.Uploads u WHERE NOT EXISTS(SELECT 1 FROM dbo.Profiles p WHERE p.UploadId=u.UploadId) AND NOT EXISTS(SELECT 1 FROM dbo.Results r WHERE r.UploadId=u.UploadId) AND EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.Kind='delete-blob' AND o.AggregateId=u.UploadId AND o.CompletedAt IS NOT NULL);")
            c.execute("DELETE s FROM dbo.SupportRequests s WHERE s.ClosedAt<=DATEADD(day,-27,SYSUTCDATETIME()) AND s.MailDeletionConfirmedAt IS NOT NULL AND NOT EXISTS(SELECT 1 FROM dbo.Uploads u WHERE u.SupportId=s.RequestId) AND (s.BoardItemId IS NULL OR EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.Kind='delete-board' AND o.AggregateId=s.RequestId AND o.CompletedAt IS NOT NULL));")
            c.execute("DELETE s FROM dbo.Sessions s WHERE s.ExpiresAt<=SYSUTCDATETIME() AND NOT EXISTS(SELECT 1 FROM dbo.Uploads u WHERE u.SessionHash=s.SessionHash) AND NOT EXISTS(SELECT 1 FROM dbo.SupportRequests r WHERE r.SessionHash=s.SessionHash);")
    def alertable_failures(self):
        return self.query("SELECT COUNT_BIG(*) AS count FROM dbo.Outbox WHERE CompletedAt IS NULL AND Attempts>=3")

    def mark_released(self,uid,uri,etag):
        self.query_write("UPDATE dbo.Uploads SET ReleasedUri=?,ReleasedETag=? WHERE UploadId=? AND ScanState='Clean'",uri,etag,uid)
    def defer_outbox(self,oid,token):
        self._lease_write(oid,token,'Attempts=CASE WHEN Attempts>0 THEN Attempts-1 ELSE 0 END,LeaseUntil=NULL,LeaseToken=NULL,AvailableAt=DATEADD(minute,1,SYSUTCDATETIME())')

    def add_release_copy(self,source,record,oid,token):
        with self.transaction() as c:
            c.execute("SELECT OutboxId FROM dbo.Outbox WITH(UPDLOCK,HOLDLOCK) WHERE OutboxId=? AND LeaseToken=? AND LeaseUntil>SYSUTCDATETIME() AND CompletedAt IS NULL",(oid,token))
            if not c.fetchone(): raise LeaseLost('Outbox lease lost before release registration')
            c.execute("SELECT ReleasedUri FROM dbo.Uploads WITH(UPDLOCK,HOLDLOCK) WHERE UploadId=? AND ScanState='Clean'",(str(source['UploadId']),))
            old=c.fetchone()
            if not old or old[0]: return
            c.execute("SELECT SupportId FROM dbo.Uploads WHERE UploadId=?",(str(source['UploadId']),))
            support=c.fetchone()[0]
            self.add_upload(c,record,str(support))
            c.execute("UPDATE dbo.Uploads SET ReleasedUri=?,ReleasedETag=? WHERE UploadId=?",(record['uri'],record['etag'],str(source['UploadId'])))

    def cases_to_sync(self):
        return self.query("SELECT TOP(10) RequestId,BoardItemId,BoardRevision FROM dbo.SupportRequests WHERE BoardItemId IS NOT NULL AND DeletionStartedAt IS NULL ORDER BY BoardSyncAt,CreatedAt")
    def support_state(self,rid,state,revision,changed_at):
        if state not in {'New','In Progress','Waiting for User','Resolved','Closed'}: raise Invalid('Unspecified Boards state mapping')
        with self.transaction() as c:
            c.execute("UPDATE dbo.SupportRequests SET RetentionHold=CASE WHEN ClosedAt IS NOT NULL AND ?<>'Closed' THEN 1 ELSE RetentionHold END,ClosedAt=CASE WHEN ?='Closed' THEN COALESCE(ClosedAt,?) ELSE ClosedAt END,State=?,BoardRevision=?,BoardSyncAt=SYSUTCDATETIME() WHERE RequestId=? AND BoardRevision<? AND DeletionStartedAt IS NULL",(state,state,changed_at,state,revision,rid,revision))
    def synced_revision(self,rid,revision):
        self.query_write("UPDATE dbo.SupportRequests SET BoardRevision=?,BoardSyncAt=SYSUTCDATETIME() WHERE RequestId=? AND BoardRevision<=? AND DeletionStartedAt IS NULL",revision,rid,revision)
    def note_sync_attempt(self,rid):
        self.query_write("UPDATE dbo.SupportRequests SET BoardSyncAt=SYSUTCDATETIME() WHERE RequestId=?",rid)
    def confirm_mail_cleanup(self,rid):
        # Operator CLI only; never reachable through a public route.
        self.query_write("UPDATE dbo.SupportRequests SET MailDeletionConfirmedAt=SYSUTCDATETIME() WHERE RequestId=? AND DeletionStartedAt IS NOT NULL",rid)
    def record_poison(self,reference,uid):
        with self.transaction() as c:
            c.execute("IF NOT EXISTS(SELECT 1 FROM dbo.WorkerFailures WITH(UPDLOCK,HOLDLOCK) WHERE Reference=?) INSERT dbo.WorkerFailures(Reference,UploadId) VALUES(?,?)",(reference,reference,uid))
            if uid:
                c.execute("UPDATE dbo.Uploads SET State='failed',ErrorReference=?,LeaseUntil=NULL WHERE UploadId=? AND State NOT IN ('completed','expired')",(reference,uid))
    def operational_counts(self):
        return self.query("SELECT (SELECT COUNT_BIG(*) FROM dbo.Uploads WHERE State IN ('waiting','queued','processing') AND CreatedAt<DATEADD(minute,-10,SYSUTCDATETIME())) AS waiting_count,(SELECT COUNT_BIG(*) FROM dbo.Outbox WHERE CompletedAt IS NULL AND Attempts>=3) AS outbox_failures,(SELECT COUNT_BIG(*) FROM dbo.SupportRequests WHERE ClosedAt<=DATEADD(day,-29,SYSUTCDATETIME())) AS retention_due,(SELECT COUNT_BIG(*) FROM dbo.SupportRequests WHERE RetentionHold=1) AS retention_holds,(SELECT COUNT_BIG(*) FROM dbo.WorkerFailures WHERE AcknowledgedAt IS NULL) AS poison_count")[0]

    @contextmanager
    def recovery_lock(self):
        # Only an operator recovery coordinator should use this, never public routes.
        with self.transaction() as c:
            c.execute("DECLARE @r int; EXEC @r=sp_getapplock @Resource='emerald-regional-recovery',@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=0; SELECT @r AS Result;")
            if c.fetchone()[0]<0: raise Unavailable('Recovery already in progress')
            yield c
    def set_serving_region(self,cursor,region,enabled):
        if region not in {'canadacentral','canadaeast'}: raise ValueError('Unsupported region')
        cursor.execute("UPDATE dbo.RecoveryControl SET ServingRegion=?,ServingEnabled=?,Revision=Revision+1 WHERE Id=1",(region,bool(enabled)))

    def has_blob(self,uri,etag):
        return bool(self.query("SELECT UploadId FROM dbo.Uploads WHERE BlobUri=? AND ETag=?",uri,etag))
