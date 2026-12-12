"""Parameterized Azure SQL repository. Every write commits or rolls back; no local storage."""
from contextlib import contextmanager
from datetime import datetime,timezone
import json
import uuid
import hashlib
from .scan import canonical_etag
from .upload_diagnostics import upload_stage
from .schema_compat import require_support_schema
from .errors import Denied, Unavailable, Invalid, LeaseLost, PolicyRequired
from .support_states import STATES,reconcile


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
    def __init__(self,connect,*,resume_origin=None): self.connect=connect; self.resume_origin=resume_origin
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
    def create_session(self,key,csrf,region):
        # char(64) matches Sessions.SessionHash (001, unchanged through 014).
        # HOLDLOCK retains the gate-row lock until this short transaction ends.
        # Captured rows alone do not authorize a cookie: commit must also succeed.
        with self.transaction() as c:
            c.execute("DECLARE @created TABLE(SessionHash char(64)); INSERT dbo.Sessions(SessionHash,CsrfToken,CreatedAt,ExpiresAt) OUTPUT inserted.SessionHash INTO @created SELECT ?,?,SYSUTCDATETIME(),DATEADD(hour,24,SYSUTCDATETIME()) FROM dbo.RecoveryControl WITH(HOLDLOCK) WHERE Id=1 AND ServingEnabled=1 AND ServingRegion=? AND DATABASEPROPERTYEX(DB_NAME(),'Updateability')='READ_WRITE'; SELECT SessionHash FROM @created",(key,csrf,region))
            row=c.fetchone()
            if not row or row[0]!=key:
                raise Unavailable('Session creation unavailable')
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
        if record.get('kind')=='resume':
            from .origin import required
            required(self.resume_origin).require(record.get('uri'),record.get('id'))
        created=record.get('created_at'); deadline=record.get('scan_deadline'); expiry=record.get('expires_at')
        if not isinstance(created,datetime) or not isinstance(deadline,datetime) or created.tzinfo is None or deadline.tzinfo is None:
            raise Invalid('Original signed file lifecycle required')
        if not created<deadline or deadline<=datetime.now(timezone.utc): raise Denied('Original scan window expired')
        if record['kind']=='resume' and (not isinstance(expiry,datetime) or expiry.tzinfo is None or deadline>expiry):
            raise Invalid('Original session expiry required')
        if record['kind']=='support' and expiry is not None: raise Invalid('Support retention is case-bound')
        if record['uri'].rsplit('/',1)[-1]!=record['name']: raise Invalid('File URI/name identity mismatch')
        c.execute("INSERT dbo.Uploads(UploadId,SessionHash,SupportId,Kind,BlobUri,ETag,ContentHash,ContentBytes,Extension,ContainerRole,IsReleaseCopy,CreatedAt,ScanDeadline,ExpiresAt,SourceUploadId) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  (record['id'],record['session_hash'],support_id,record['kind'],record['uri'],canonical_etag(record['etag']),record['sha256'],record['size'],record['extension'],record.get('container_role','quarantine'),bool(record.get('released_copy')),created,deadline,expiry,record.get('source_upload_id')))
    def create_upload(self,record):
        upload_stage('S01')
        with self.transaction() as c:
            upload_stage('S02')
            self.add_upload(c,record)
            upload_stage('S03')  # transaction commits on context exit
    def request(self,request_id,owner):
        data=self.query("SELECT UploadId AS id,SessionHash AS session_hash,ExpiresAt AS expires_at,CASE WHEN ScanState='Pending' AND ScanDeadline<=SYSUTCDATETIME() THEN 'timed-out' ELSE State END AS state,ResultsState AS result_state,ErrorReference AS error_reference FROM dbo.Uploads WHERE UploadId=? AND SessionHash=?",request_id,owner)
        return data[0] if data else None
    def latest(self,owner):
        data=self.query("SELECT TOP(1) UploadId AS id,BlobUri AS blob_uri,SessionHash AS session_hash,ExpiresAt AS expires_at,CASE WHEN ScanState='Pending' AND ScanDeadline<=SYSUTCDATETIME() THEN 'timed-out' ELSE State END AS state,ResultsState AS result_state,ErrorReference AS error_reference FROM dbo.Uploads WHERE SessionHash=? AND Kind='resume' ORDER BY CreatedAt DESC",owner)
        return data[0] if data else None
    def results(self,request_id,owner):
        return [json.loads(r['Payload']) for r in self.query("SELECT r.Payload FROM dbo.Results r JOIN dbo.Uploads u ON u.UploadId=r.UploadId WHERE u.UploadId=? AND u.SessionHash=? AND u.ExpiresAt>SYSUTCDATETIME() AND u.State='completed' ORDER BY r.Rank",request_id,owner)]
    def jobs(self):
        from .jobs import validate_job
        jobs=[]
        for row in self.query("SELECT JobId,JobDetails,SalaryMin,SalaryMax,SalaryPeriod,SalaryCurrency,EmployerJobId,Title,Company,Location,SourceUrl,ApplicationUrl,PostingDate FROM dbo.Jobs WHERE Active=1 ORDER BY JobId"):
            details=json.loads(row['JobDetails'])
            # Current posting facts live in columns; Results.Payload remains a historical snapshot.
            details.update(job_id=row['JobId'],employer_job_id=row['EmployerJobId'],title=row['Title'],company=row['Company'],location=row['Location'],source_url=row['SourceUrl'],url=row['ApplicationUrl'],posting_date=row['PostingDate'].isoformat() if row['PostingDate'] is not None else None)
            # Relational reviewed columns are authoritative; never backfill old JSON hints.
            details.update(salary_min=row['SalaryMin'],salary_max=row['SalaryMax'],salary_period=row['SalaryPeriod'],salary_currency=row['SalaryCurrency'])
            job=validate_job(details)
            job['active']=True
            jobs.append(job)
        return jobs
    def job_analytics(self):
        from .analytics import JOB_COUNTS_SQL,job_count_report
        aggregates=self.query(JOB_COUNTS_SQL)
        return job_count_report(aggregates,datetime.now(timezone.utc))
    def add_reviewed_jobs(self,jobs,*,active=None,requirements_reviewed=False,availability_verified=False):
        from .jobs import validate_maintenance
        checked=[validate_maintenance(j,active,requirements_reviewed,availability_verified) for j in jobs]
        with self.transaction() as c:
            for j in checked:
                from .salary import SALARY_FIELDS,salary_values
                provided=any(key in j for key in SALARY_FIELDS)
                salary=salary_values(j)
                c.execute('EXEC dbo.SaveReviewedJob @RecordId=?,@JobDetails=?,@Active=?,@RequirementsReviewed=?,@AvailabilityVerified=?,@SalaryProvided=?,@SalaryMin=?,@SalaryMax=?,@SalaryPeriod=?,@SalaryCurrency=?',
                          (j['job_id'],payload({key:value for key,value in j.items() if key not in (*SALARY_FIELDS,'active')}),active,requirements_reviewed,availability_verified,provided,*(salary[key] for key in SALARY_FIELDS)))
    def scan_result(self,event_id,uri,etag,clean,expires_at):
        # Caller verified signed, exact-file lifecycle; no receipt-time fallback.
        if not isinstance(expires_at,datetime) or expires_at.tzinfo is None: raise Invalid('Trusted scan expiry required')
        if expires_at<=datetime.now(timezone.utc): return False
        etag=canonical_etag(etag)
        fingerprint=hashlib.sha256(payload([uri,etag,bool(clean),expires_at.astimezone(timezone.utc).isoformat()]).encode()).hexdigest()
        with self.transaction() as c:
            c.execute("SELECT EventHash FROM dbo.ScanInbox WITH(UPDLOCK,HOLDLOCK) WHERE EventId=?",(event_id,))
            old=c.fetchone()
            if old and old[0]!=fingerprint: raise Denied('Conflicting event identity')
            if not old:
                c.execute("DECLARE @accepted TABLE(EventId nvarchar(200)); INSERT dbo.ScanInbox(EventId,EventHash,BlobUri,ETag,Clean,ExpiresAt) OUTPUT inserted.EventId INTO @accepted SELECT ?,?,?,?,?,? WHERE ?>SYSUTCDATETIME(); SELECT EventId FROM @accepted",(event_id,fingerprint,uri,etag,bool(clean),expires_at,expires_at))
                if c.fetchone() is None: return False
            c.execute("SELECT UploadId FROM dbo.Uploads WHERE BlobUri COLLATE Latin1_General_100_BIN2=? AND ETag COLLATE Latin1_General_100_BIN2=?",(uri,etag))
            row=c.fetchone()
            if row: self._apply_scan(c,str(row[0]))
        return True  # means durable event receipt, never means processing success
    def _apply_scan(self,c,uid):
        c.execute("SELECT u.UploadId,u.Kind FROM dbo.Uploads u WITH(UPDLOCK,HOLDLOCK) WHERE u.UploadId=? AND u.ScanState='Pending' AND u.State='waiting' AND u.ScanDeadline>SYSUTCDATETIME() AND (u.ExpiresAt IS NULL OR u.ExpiresAt>SYSUTCDATETIME())",(uid,))
        row=c.fetchone()
        if not row: return False
        c.execute("SELECT MIN(CAST(i.Clean AS int)) FROM dbo.ScanInbox i JOIN dbo.Uploads u ON i.BlobUri=u.BlobUri COLLATE Latin1_General_100_BIN2 AND i.ETag=u.ETag COLLATE Latin1_General_100_BIN2 WHERE u.UploadId=? AND i.ReceivedAt<u.ScanDeadline AND i.ExpiresAt=u.ScanDeadline AND i.ExpiresAt>SYSUTCDATETIME()",(uid,))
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
        data=self.query("DECLARE @claimed TABLE(lease_token uniqueidentifier,id uniqueidentifier,name varchar(200),etag varchar(200),sha256 char(64),extension varchar(8),queued_at datetime2,blob_uri nvarchar(2000),expires_at datetime2); UPDATE dbo.Uploads WITH(ROWLOCK) SET State='processing',Attempts=Attempts+1,LeaseUntil=DATEADD(minute,5,SYSUTCDATETIME()),LeaseToken=NEWID() OUTPUT inserted.LeaseToken AS lease_token,inserted.UploadId AS id,RIGHT(inserted.BlobUri,CHARINDEX('/',REVERSE(inserted.BlobUri))-1) AS name,inserted.ETag AS etag,inserted.ContentHash AS sha256,inserted.Extension,inserted.QueuedAt,inserted.BlobUri,inserted.ExpiresAt INTO @claimed WHERE UploadId=? AND Kind='resume' AND ScanState='Clean' AND ExpiresAt>SYSUTCDATETIME() AND Attempts<? AND (State='queued' OR (State='processing' AND LeaseUntil<SYSUTCDATETIME())); SELECT * FROM @claimed",uid,max_attempts)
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
        if len(attachments)>1: raise Invalid('Choose at most one attachment.')
        if any(a.get('kind')!='support' or a.get('released_copy') or a.get('container_role','quarantine')!='quarantine' for a in attachments):
            raise Invalid('Invalid original support attachment')
        require_support_schema(self.support_schema_ready)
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
    def support_schema_ready(self):
        data=self.query("SELECT CAST(CASE WHEN COL_LENGTH('dbo.Outbox','BoardsCreateStartedAt')=8 AND EXISTS(SELECT 1 FROM sys.triggers WHERE object_id=OBJECT_ID('dbo.PreserveBoardsCreateStart','TR') AND parent_id=OBJECT_ID('dbo.Outbox') AND is_disabled=0) THEN 1 ELSE 0 END AS int) AS ready")
        return len(data)==1 and data[0].get('ready')==1
    def begin_board_create(self,oid,token,rid):
        # No SQL fallback can replace the deferred irreversible create boundary.
        require_support_schema()

    def staff_case(self,rid,context=False):
        # Never substitute broad table access for the deferred EXECUTE-only API.
        require_support_schema()

    def claim_outbox(self,include_support=False):
        # Compatibility argument cannot enable support on the 013 release.
        # Cleanup and resume work remain claimable without consuming support attempts.
        # READCOMMITTEDLOCK permits READPAST under RCSI.
        return self.query("DECLARE @claimed TABLE(id uniqueidentifier,lease_token uniqueidentifier,kind varchar(20),aggregate_id uniqueidentifier,payload nvarchar(max),attempt int); ;WITH pending AS(SELECT TOP(1) * FROM dbo.Outbox WITH(UPDLOCK,READPAST,READCOMMITTEDLOCK) WHERE Kind<>'support' AND CompletedAt IS NULL AND AvailableAt<=SYSUTCDATETIME() AND (LeaseUntil IS NULL OR LeaseUntil<SYSUTCDATETIME()) AND (Attempts<3 OR Kind IN ('delete-blob','delete-board')) ORDER BY CreatedAt) UPDATE pending SET LeaseUntil=DATEADD(minute,5,SYSUTCDATETIME()),LeaseToken=NEWID(),Attempts=Attempts+1 OUTPUT inserted.OutboxId AS id,inserted.LeaseToken AS lease_token,inserted.Kind AS kind,inserted.AggregateId AS aggregate_id,inserted.Payload AS payload,inserted.Attempts AS attempt INTO @claimed; SELECT * FROM @claimed")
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
        return self.query("SELECT u.UploadId,u.SessionHash,u.Extension,u.ContentBytes,u.IsReleaseCopy,u.BlobUri,RIGHT(u.BlobUri,CHARINDEX('/',REVERSE(u.BlobUri))-1) AS BlobName,u.ETag,CAST(CASE WHEN EXISTS(SELECT 1 FROM dbo.Uploads r WHERE r.SourceUploadId=u.UploadId) THEN 1 ELSE 0 END AS bit) AS HasReleaseCopy FROM dbo.Uploads u WHERE u.SupportId=? AND u.ScanState='Clean' AND u.State='completed' AND (u.ExpiresAt IS NULL OR u.ExpiresAt>SYSUTCDATETIME())",rid)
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
            c.execute("INSERT dbo.Outbox(OutboxId,Kind,AggregateId,Payload) SELECT NEWID(),'delete-blob',u.UploadId,(SELECT RIGHT(u.BlobUri,CHARINDEX('/',REVERSE(u.BlobUri))-1) AS name,u.ETag AS etag,u.ContainerRole AS container_role,u.BlobUri AS blob_uri FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) FROM dbo.Uploads u LEFT JOIN dbo.SupportRequests s ON s.RequestId=u.SupportId WHERE (u.State IN ('expired','failed','timed-out') OR (u.Kind='resume' AND u.State='completed') OR (s.ClosedAt<=DATEADD(day,-27,SYSUTCDATETIME()))) AND NOT EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.Kind='delete-blob' AND o.AggregateId=u.UploadId);")
            c.execute("INSERT dbo.Outbox(OutboxId,Kind,AggregateId,Payload) SELECT NEWID(),'delete-board',s.RequestId,(SELECT s.BoardItemId AS board_id FOR JSON PATH,WITHOUT_ARRAY_WRAPPER) FROM dbo.SupportRequests s WHERE s.ClosedAt<=DATEADD(day,-27,SYSUTCDATETIME()) AND s.BoardItemId IS NOT NULL AND NOT EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.Kind='delete-board' AND o.AggregateId=s.RequestId);")
            c.execute("DELETE r FROM dbo.Results r JOIN dbo.Uploads u ON u.UploadId=r.UploadId WHERE u.State='expired'; DELETE p FROM dbo.Profiles p JOIN dbo.Uploads u ON u.UploadId=p.UploadId WHERE u.State='expired';")
            c.execute("UPDATE dbo.SupportRequests SET DeletionStartedAt=COALESCE(DeletionStartedAt,SYSUTCDATETIME()) WHERE ClosedAt<=DATEADD(day,-27,SYSUTCDATETIME())")
            # Immutable original scan bound, never a new period measured from receipt.
            c.execute("DELETE i FROM dbo.ScanInbox i LEFT JOIN dbo.Uploads u ON i.BlobUri=u.BlobUri COLLATE Latin1_General_100_BIN2 AND i.ETag=u.ETag COLLATE Latin1_General_100_BIN2 WHERE i.ExpiresAt<=SYSUTCDATETIME() OR (u.Kind='resume' AND u.ExpiresAt<=SYSUTCDATETIME()) OR EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.Kind='delete-blob' AND o.AggregateId=u.UploadId AND o.CompletedAt IS NOT NULL)")
            # Metadata/PII removed only after external cleanup acknowledgements. Failures retry next hour.
            c.execute("DELETE u FROM dbo.Uploads u WHERE (u.SourceUploadId IS NULL OR NOT EXISTS(SELECT 1 FROM dbo.Uploads source WHERE source.UploadId=u.SourceUploadId)) AND NOT EXISTS(SELECT 1 FROM dbo.Profiles p WHERE p.UploadId=u.UploadId) AND NOT EXISTS(SELECT 1 FROM dbo.Results r WHERE r.UploadId=u.UploadId) AND EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.Kind='delete-blob' AND o.AggregateId=u.UploadId AND o.CompletedAt IS NOT NULL);")
            c.execute("DELETE s FROM dbo.SupportRequests s WHERE s.ClosedAt<=DATEADD(day,-27,SYSUTCDATETIME()) AND s.MailDeletionConfirmedAt IS NOT NULL AND NOT EXISTS(SELECT 1 FROM dbo.Uploads u WHERE u.SupportId=s.RequestId) AND (s.BoardItemId IS NULL OR EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.Kind='delete-board' AND o.AggregateId=s.RequestId AND o.CompletedAt IS NOT NULL));")
            # Detach incident identifiers at expiry/deletion even if external cleanup needs retries.
            c.execute("UPDATE f SET UploadId=NULL FROM dbo.WorkerFailures f LEFT JOIN dbo.Uploads u ON u.UploadId=f.UploadId LEFT JOIN dbo.SupportRequests s ON s.RequestId=u.SupportId WHERE f.UploadId IS NOT NULL AND (u.UploadId IS NULL OR (u.Kind='resume' AND u.ExpiresAt<=SYSUTCDATETIME()) OR s.ClosedAt<=DATEADD(day,-30,SYSUTCDATETIME()))")
            c.execute("DELETE FROM dbo.WorkerFailures WHERE AcknowledgedAt IS NOT NULL AND AcknowledgedAt<=DATEADD(day,-7,SYSUTCDATETIME())")
            # Parent deletion consumed required acknowledgments above. Never erase live work,
            # or completed evidence still needed alongside unfinished work for the same parent.
            c.execute("DELETE o FROM dbo.Outbox o WHERE o.CompletedAt IS NOT NULL AND o.LeaseUntil IS NULL AND NOT EXISTS(SELECT 1 FROM dbo.Uploads u WHERE u.UploadId=o.AggregateId) AND NOT EXISTS(SELECT 1 FROM dbo.SupportRequests s WHERE s.RequestId=o.AggregateId) AND NOT EXISTS(SELECT 1 FROM dbo.Outbox pending WITH(UPDLOCK,HOLDLOCK) WHERE pending.AggregateId=o.AggregateId AND pending.CompletedAt IS NULL)")
            c.execute("UPDATE dbo.Sessions SET CsrfToken='' WHERE ExpiresAt<=SYSUTCDATETIME() AND CsrfToken<>''")
            c.execute("DELETE s FROM dbo.Sessions s WHERE s.ExpiresAt<=SYSUTCDATETIME() AND NOT EXISTS(SELECT 1 FROM dbo.Uploads u WHERE u.SessionHash=s.SessionHash) AND NOT EXISTS(SELECT 1 FROM dbo.SupportRequests r WHERE r.SessionHash=s.SessionHash);")
    def alertable_failures(self):
        return self.query("SELECT COUNT_BIG(*) AS count FROM dbo.Outbox WHERE CompletedAt IS NULL AND Attempts>=3")

    def defer_outbox(self,oid,token):
        self._lease_write(oid,token,'Attempts=CASE WHEN Attempts>0 THEN Attempts-1 ELSE 0 END,LeaseUntil=NULL,LeaseToken=NULL,AvailableAt=DATEADD(minute,1,SYSUTCDATETIME())')

    def add_release_copy(self,source,record,oid,token):
        with self.transaction() as c:
            c.execute("SELECT OutboxId FROM dbo.Outbox WITH(UPDLOCK,HOLDLOCK) WHERE OutboxId=? AND LeaseToken=? AND LeaseUntil>SYSUTCDATETIME() AND CompletedAt IS NULL AND Kind='support' AND AggregateId=(SELECT SupportId FROM dbo.Uploads WHERE UploadId=?)",(oid,token,str(source['UploadId'])))
            if not c.fetchone(): raise LeaseLost('Outbox lease lost before release registration')
            c.execute("SELECT SupportId,SessionHash,ContentHash,ContentBytes,Extension,BlobUri,ETag FROM dbo.Uploads WITH(UPDLOCK,HOLDLOCK) WHERE UploadId=? AND ScanState='Clean' AND State='completed' AND Kind='support' AND IsReleaseCopy=0 AND EXISTS(SELECT 1 FROM dbo.SupportRequests s WHERE s.RequestId=SupportId AND s.DeletionStartedAt IS NULL)",(str(source['UploadId']),))
            original=c.fetchone()
            if not original: raise Denied('Clean source attachment no longer available')
            support,owner,sha,size,extension,uri,etag=original
            if source['BlobUri']!=uri or canonical_etag(source['ETag'])!=etag:
                raise Denied('Source file changed before release registration')
            c.execute("SELECT BlobUri,ETag FROM dbo.Uploads WITH(UPDLOCK,HOLDLOCK) WHERE SourceUploadId=?",(str(source['UploadId']),))
            old=c.fetchone()
            if old:
                if old[0]!=record['uri'] or old[1]!=canonical_etag(record['etag']): raise Denied('Released file identity conflict')
                return
            if (record['session_hash'],record['sha256'],record['size'],record['extension'])!=(owner,sha,size,extension):
                raise Denied('Released copy does not match source')
            if record.get('container_role')!='released' or not record.get('released_copy') or record['kind']!='support':
                raise Denied('Invalid released copy role')
            record={**record,'source_upload_id':str(source['UploadId'])}
            self.add_upload(c,record,str(support))

    def cases_to_sync(self):
        return self.query("SELECT TOP(10) RequestId,BoardItemId,BoardHistoryRevision AS BoardRevision FROM dbo.SupportRequests WHERE BoardItemId IS NOT NULL AND DeletionStartedAt IS NULL ORDER BY BoardSyncAt,CreatedAt")
    def support_state(self,rid,state,revision,changed_at,source_state=None):
        if state not in STATES or type(revision) is not int or revision<1:
            raise Invalid('Unspecified Boards state mapping or revision')
        if changed_at.tzinfo is None or changed_at>datetime.now(timezone.utc):
            raise Invalid('Invalid state transition time')
        source_state=source_state or state
        if not isinstance(source_state,str) or len(source_state)>128 or (source_state=='Resolved' and state!='In progress'):
            raise Invalid('Invalid source state')
        changed_at=changed_at.astimezone(timezone.utc)
        digest=hashlib.sha256(payload([state,source_state,changed_at.isoformat()]).encode()).hexdigest()
        columns=('State','BoardRevision','ClosedAt','ValidClosedAt','BoardStateChangedAt',
                 'GmailReplyConfirmedAt','HandlingCompletedAt','ReplyEvidenceRecordedAt',
                 'ReconciliationRequired','PrematureClosure','HistoryIssue','RetentionHold','DeletionStartedAt')
        with self.transaction() as c:
            # Serializes event receipts, evidence recording and cleanup for this case.
            c.execute('SELECT '+','.join(columns)+' FROM dbo.SupportRequests WITH(UPDLOCK,HOLDLOCK) WHERE RequestId=?',(rid,))
            record=c.fetchone()
            if record is None: return 'missing'
            current=dict(zip(columns,record))
            for name,value in current.items():
                if isinstance(value,datetime) and value.tzinfo is None:
                    current[name]=value.replace(tzinfo=timezone.utc)
            c.execute('SELECT EventHash FROM dbo.SupportStateEvents WHERE RequestId=? AND BoardRevision=?',(rid,revision))
            hashes=[row[0] for row in c.fetchall()]
            if digest in hashes: return 'duplicate'  # Never reevaluate old evidence.
            updated,eligible=reconcile(current,state,revision,changed_at,conflict=bool(hashes))
            c.execute('INSERT dbo.SupportStateEvents(RequestId,BoardRevision,EventHash,ObservedState,SourceState,ChangedAt,ClosureEligible) VALUES(?,?,?,?,?,?,?)',
                      (rid,revision,digest,state,source_state,changed_at,eligible))
            fields=('State','BoardRevision','ClosedAt','ValidClosedAt','BoardStateChangedAt',
                    'ReconciliationRequired','PrematureClosure','HistoryIssue','RetentionHold')
            c.execute('UPDATE dbo.SupportRequests SET '+','.join(name+'=?' for name in fields)+',BoardSyncAt=SYSUTCDATETIME() WHERE RequestId=?',
                      tuple(updated[name] for name in fields)+(rid,))
            return 'reconciliation' if updated['ReconciliationRequired'] else 'applied'
    def flag_support_reconciliation(self,rid):
        self.query_write('UPDATE dbo.SupportRequests SET ReconciliationRequired=1,HistoryIssue=1,BoardSyncAt=SYSUTCDATETIME() WHERE RequestId=?',rid)
    def synced_revision(self,rid,revision):
        self.query_write("UPDATE dbo.SupportRequests SET BoardHistoryRevision=?,BoardSyncAt=SYSUTCDATETIME() WHERE RequestId=? AND BoardHistoryRevision<=? AND DeletionStartedAt IS NULL",revision,rid,revision)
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
        return self.query("SELECT (SELECT COUNT_BIG(*) FROM dbo.Uploads WHERE State IN ('waiting','queued','processing') AND CreatedAt<DATEADD(minute,-10,SYSUTCDATETIME())) AS waiting_count,(SELECT COUNT_BIG(*) FROM dbo.Outbox WHERE CompletedAt IS NULL AND (Attempts>=3 OR EXISTS(SELECT 1 FROM dbo.Uploads u WHERE u.UploadId=dbo.Outbox.AggregateId AND u.Kind='resume' AND u.ExpiresAt<=SYSUTCDATETIME()) OR (CreatedAt<DATEADD(hour,-24,SYSUTCDATETIME()) AND NOT EXISTS(SELECT 1 FROM dbo.Uploads u WHERE u.UploadId=dbo.Outbox.AggregateId) AND NOT EXISTS(SELECT 1 FROM dbo.SupportRequests s WHERE s.RequestId=dbo.Outbox.AggregateId)))) AS outbox_failures,(SELECT COUNT_BIG(*) FROM dbo.SupportRequests WHERE ClosedAt<=DATEADD(day,-29,SYSUTCDATETIME())) AS retention_due,(SELECT COUNT_BIG(*) FROM dbo.SupportRequests WHERE RetentionHold=1 OR ReconciliationRequired=1) AS retention_holds,(SELECT COUNT_BIG(*) FROM dbo.WorkerFailures WHERE AcknowledgedAt IS NULL) AS poison_count")[0]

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
