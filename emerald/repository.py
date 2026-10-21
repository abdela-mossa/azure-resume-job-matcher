"""Parameterized Azure SQL repository. Every write commits or rolls back; no local storage."""
from contextlib import contextmanager
from datetime import timezone
import json
import uuid
from .errors import Denied, Unavailable, Invalid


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
            cursor.execute("SET XACT_ABORT ON; SET LOCK_TIMEOUT 10000; SET TRANSACTION ISOLATION LEVEL READ COMMITTED;")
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
                  (record['id'],record['session_hash'],support_id,record['kind'],record['uri'],record['name'],record['etag'],record['sha256'],record['size'],record['extension'],record.get('container_role','quarantine'),bool(record.get('released_copy')),record['kind']))
    def create_upload(self,record):
        with self.transaction() as c: self.add_upload(c,record)
    def request(self,request_id,owner):
        data=self.query("SELECT UploadId AS id,SessionHash AS session_hash,ExpiresAt AS expires_at,State AS state,ResultsState AS result_state,ErrorReference AS error_reference FROM dbo.Uploads WHERE UploadId=? AND SessionHash=?",request_id,owner)
        return data[0] if data else None
    def latest(self,owner):
        data=self.query("SELECT TOP(1) UploadId AS id,SessionHash AS session_hash,ExpiresAt AS expires_at,State AS state,ResultsState AS result_state,ErrorReference AS error_reference FROM dbo.Uploads WHERE SessionHash=? AND Kind='resume' ORDER BY CreatedAt DESC",owner)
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
        with self.transaction() as c:
            c.execute("SELECT UploadId,Kind,SupportId FROM dbo.Uploads WITH(UPDLOCK,HOLDLOCK) WHERE BlobUri=? AND ETag=? AND ScanState='Pending' AND State='waiting' AND ScanDeadline>SYSUTCDATETIME() AND (ExpiresAt IS NULL OR ExpiresAt>SYSUTCDATETIME())",(uri,etag))
            row=c.fetchone()
            if not row: return False
            uid,kind,support=row
            c.execute("IF EXISTS(SELECT 1 FROM dbo.ScanEvents WHERE EventId=?) SELECT 1",(event_id,))
            if c.description and c.fetchone(): return False
            c.execute("INSERT dbo.ScanEvents(EventId,UploadId) VALUES(?,?)",(event_id,uid))
            c.execute("UPDATE dbo.Uploads SET ScanState=?,State=? WHERE UploadId=?",('Clean' if clean else 'Blocked','queued' if clean and kind=='resume' else 'completed' if clean else 'failed',uid))
            if clean and kind=='resume':
                c.execute("INSERT dbo.Outbox(OutboxId,Kind,AggregateId,Payload) VALUES(?,'process',?,?)",(str(uuid.uuid4()),uid,payload({'id':str(uid)})))
            return True
    def claim_processing(self,uid,max_attempts=3):
        data=self.query("UPDATE dbo.Uploads WITH(ROWLOCK) SET State='processing',Attempts=Attempts+1,LeaseUntil=DATEADD(minute,5,SYSUTCDATETIME()),LeaseToken=NEWID() OUTPUT inserted.LeaseToken AS lease_token,inserted.UploadId AS id,inserted.BlobName AS name,inserted.ETag AS etag,inserted.ContentHash AS sha256,inserted.Extension AS extension WHERE UploadId=? AND Kind='resume' AND ScanState='Clean' AND ExpiresAt>SYSUTCDATETIME() AND Attempts<? AND (State='queued' OR (State='processing' AND LeaseUntil<SYSUTCDATETIME()))",uid,max_attempts)
        return data[0] if data else None
    def complete(self,uid,lease_token,profile,matches,*,no_jobs=False):
        with self.transaction() as c:
            c.execute("UPDATE dbo.Uploads SET State='completed',ResultsState=?,LeaseUntil=NULL OUTPUT inserted.UploadId WHERE UploadId=? AND State='processing' AND ScanState='Clean' AND ExpiresAt>SYSUTCDATETIME() AND LeaseUntil>SYSUTCDATETIME() AND LeaseToken=?",('no-jobs' if no_jobs else 'ready' if matches else 'empty',uid,lease_token))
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
        return self.query(";WITH pending AS(SELECT TOP(10) * FROM dbo.Outbox WITH(UPDLOCK,READPAST,ROWLOCK) WHERE CompletedAt IS NULL AND AvailableAt<=SYSUTCDATETIME() AND (LeaseUntil IS NULL OR LeaseUntil<SYSUTCDATETIME()) AND (Attempts<3 OR Kind IN ('delete-blob','delete-board')) ORDER BY CreatedAt) UPDATE pending SET LeaseUntil=DATEADD(minute,5,SYSUTCDATETIME()),Attempts=Attempts+1 OUTPUT inserted.OutboxId AS id,inserted.Kind AS kind,inserted.AggregateId AS aggregate_id,inserted.Payload AS payload,inserted.Attempts AS attempt")
    def ack_outbox(self,oid): self.query_write("UPDATE dbo.Outbox SET CompletedAt=SYSUTCDATETIME(),LeaseUntil=NULL WHERE OutboxId=?",oid)
    def retry_outbox(self,oid): self.query_write("UPDATE dbo.Outbox SET LeaseUntil=NULL,AvailableAt=DATEADD(minute,5,SYSUTCDATETIME()) WHERE OutboxId=?",oid)
    def support(self,rid):
        data=self.query("SELECT * FROM dbo.SupportRequests WHERE RequestId=? AND ClosedAt IS NULL",rid)
        return data[0] if data else None
    def released_attachments(self,rid):
        return self.query("SELECT UploadId,SessionHash,Extension,ContentBytes,IsReleaseCopy,BlobUri,BlobName,ETag,ReleasedUri,ReleasedETag FROM dbo.Uploads WHERE SupportId=? AND ScanState='Clean' AND State='completed' AND (ExpiresAt IS NULL OR ExpiresAt>SYSUTCDATETIME())",rid)
    def set_board_id(self,rid,bid): self.query_write("UPDATE dbo.SupportRequests SET BoardItemId=? WHERE RequestId=? AND BoardItemId IS NULL",bid,rid)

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
            c.execute("INSERT dbo.Outbox(OutboxId,Kind,AggregateId,Payload) SELECT NEWID(),'delete-blob',u.UploadId,(SELECT u.BlobName AS name,u.ETag AS etag,u.ContainerRole AS container_role FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) FROM dbo.Uploads u LEFT JOIN dbo.SupportRequests s ON s.RequestId=u.SupportId WHERE (u.State IN ('expired','failed','timed-out') OR (u.Kind='resume' AND u.State='completed') OR (s.ClosedAt<=DATEADD(day,-30,SYSUTCDATETIME()))) AND NOT EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.Kind='delete-blob' AND o.AggregateId=u.UploadId);")
            c.execute("INSERT dbo.Outbox(OutboxId,Kind,AggregateId,Payload) SELECT NEWID(),'delete-board',s.RequestId,(SELECT s.BoardItemId AS board_id FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) FROM dbo.SupportRequests s WHERE s.ClosedAt<=DATEADD(day,-30,SYSUTCDATETIME()) AND s.BoardItemId IS NOT NULL AND NOT EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.Kind='delete-board' AND o.AggregateId=s.RequestId);")
            c.execute("DELETE r FROM dbo.Results r JOIN dbo.Uploads u ON u.UploadId=r.UploadId WHERE u.State='expired'; DELETE p FROM dbo.Profiles p JOIN dbo.Uploads u ON u.UploadId=p.UploadId WHERE u.State='expired';")
            # Metadata/PII removed only after external cleanup acknowledgements. Failures retry next hour.
            c.execute("DELETE e FROM dbo.ScanEvents e JOIN dbo.Uploads u ON u.UploadId=e.UploadId WHERE EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.Kind='delete-blob' AND o.AggregateId=u.UploadId AND o.CompletedAt IS NOT NULL);")
            c.execute("DELETE u FROM dbo.Uploads u WHERE NOT EXISTS(SELECT 1 FROM dbo.Profiles p WHERE p.UploadId=u.UploadId) AND NOT EXISTS(SELECT 1 FROM dbo.Results r WHERE r.UploadId=u.UploadId) AND EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.Kind='delete-blob' AND o.AggregateId=u.UploadId AND o.CompletedAt IS NOT NULL);")
            c.execute("DELETE s FROM dbo.SupportRequests s WHERE s.ClosedAt<=DATEADD(day,-30,SYSUTCDATETIME()) AND NOT EXISTS(SELECT 1 FROM dbo.Uploads u WHERE u.SupportId=s.RequestId) AND (s.BoardItemId IS NULL OR EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.Kind='delete-board' AND o.AggregateId=s.RequestId AND o.CompletedAt IS NOT NULL));")
            c.execute("DELETE s FROM dbo.Sessions s WHERE s.ExpiresAt<=SYSUTCDATETIME() AND NOT EXISTS(SELECT 1 FROM dbo.Uploads u WHERE u.SessionHash=s.SessionHash) AND NOT EXISTS(SELECT 1 FROM dbo.SupportRequests r WHERE r.SessionHash=s.SessionHash);")
    def alertable_failures(self):
        return self.query("SELECT COUNT_BIG(*) AS count FROM dbo.Outbox WHERE CompletedAt IS NULL AND Attempts>=3")

    def mark_released(self,uid,uri,etag):
        self.query_write("UPDATE dbo.Uploads SET ReleasedUri=?,ReleasedETag=? WHERE UploadId=? AND ScanState='Clean'",uri,etag,uid)
    def defer_outbox(self,oid):
        self.query_write("UPDATE dbo.Outbox SET Attempts=Attempts-1,LeaseUntil=NULL,AvailableAt=DATEADD(minute,1,SYSUTCDATETIME()) WHERE OutboxId=? AND Attempts>0",oid)

    def add_release_copy(self,source,record):
        with self.transaction() as c:
            c.execute("SELECT ReleasedUri FROM dbo.Uploads WITH(UPDLOCK,HOLDLOCK) WHERE UploadId=? AND ScanState='Clean'",(str(source['UploadId']),))
            old=c.fetchone()
            if not old or old[0]: return
            c.execute("SELECT SupportId FROM dbo.Uploads WHERE UploadId=?",(str(source['UploadId']),))
            support=c.fetchone()[0]
            self.add_upload(c,record,str(support))
            c.execute("UPDATE dbo.Uploads SET ReleasedUri=?,ReleasedETag=? WHERE UploadId=?",(record['uri'],record['etag'],str(source['UploadId'])))

    def support_state(self,rid,state):
        if state not in {'New','In Progress','Waiting for User','Resolved','Closed'}: raise ValueError('Unsupported support state')
        self.query_write("UPDATE dbo.SupportRequests SET State=?,ClosedAt=CASE WHEN ?='Closed' THEN SYSUTCDATETIME() ELSE NULL END WHERE RequestId=?",state,state,rid)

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
