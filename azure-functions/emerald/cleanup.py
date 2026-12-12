"""Resume-only cleanup SQL. No business claim, support mutation or global sweep."""
import uuid
from .final_support import activation_utc
from .errors import Invalid
from .repository import rows, payload

LIMIT=10

def boundary(value):
    return activation_utc(value)

def retention_holds():
    import os,json
    raw=json.loads(os.environ.get('EMERALD_RETENTION_HOLD_UPLOAD_IDS','[]'))
    if not isinstance(raw,list) or len(raw)>10:raise Invalid('Bounded retention holds required')
    return tuple(sorted({str(uuid.UUID(x)) for x in raw}))

def eligible(repo,alias='u'):
    held=retention_holds()
    exclusion=(' AND '+alias+'.UploadId NOT IN ('+','.join("'"+x+"'" for x in held)+')') if held else ''
    return (f"{alias}.Kind='resume' AND {alias}.SupportId IS NULL AND {repo.resume_scope(alias)} AND {alias}.CreatedAt>=? "
            f"AND ({alias}.LeaseUntil IS NULL OR {alias}.LeaseUntil<=SYSUTCDATETIME()) "
            f"AND ({alias}.ExpiresAt<=SYSUTCDATETIME() OR {alias}.State IN ('completed','failed','timed-out') "
            f"OR ({alias}.ScanState='Pending' AND {alias}.ScanDeadline<=SYSUTCDATETIME()))"+exclusion)

def prepare(repo,value):
    cut=boundary(value)
    with repo.transaction() as c:
        c.execute("SELECT TOP(10) u.UploadId AS id,u.BlobUri AS blob_uri,u.ETag AS etag,u.ExpiresAt AS expires_at "
                  "FROM dbo.Uploads u WITH(UPDLOCK,HOLDLOCK) WHERE "+eligible(repo)+" AND NOT EXISTS(SELECT 1 FROM dbo.Outbox stopped WHERE stopped.AggregateId=u.UploadId AND stopped.Kind='delete-blob' AND stopped.CompletedAt IS NULL AND stopped.Attempts>=3) ORDER BY u.CreatedAt,u.UploadId",cut)
        selected=rows(c)
        for row in selected:
            uid=str(row['id'])
            c.execute("UPDATE dbo.Uploads SET State=CASE WHEN ExpiresAt<=SYSUTCDATETIME() THEN 'expired' "
                      "WHEN ScanState='Pending' AND ScanDeadline<=SYSUTCDATETIME() THEN 'timed-out' ELSE State END,"
                      "ScanState=CASE WHEN ScanState='Pending' AND ScanDeadline<=SYSUTCDATETIME() THEN 'TimedOut' ELSE ScanState END "
                      "WHERE UploadId=?",uid)
            c.execute("DELETE r FROM dbo.Results r JOIN dbo.Uploads u ON u.UploadId=r.UploadId WHERE u.UploadId=? AND u.ExpiresAt<=SYSUTCDATETIME(); "
                      "DELETE p FROM dbo.Profiles p JOIN dbo.Uploads u ON u.UploadId=p.UploadId WHERE u.UploadId=? AND u.ExpiresAt<=SYSUTCDATETIME()",uid,uid)
            body=payload({'name':row['blob_uri'].rsplit('/',1)[-1],'etag':row['etag'],'container_role':'quarantine','kind':'resume','blob_uri':row['blob_uri']})
            c.execute("IF NOT EXISTS(SELECT 1 FROM dbo.Outbox WITH(UPDLOCK,HOLDLOCK) WHERE Kind='delete-blob' AND AggregateId=?) "
                      "INSERT dbo.Outbox(OutboxId,Kind,AggregateId,Payload) VALUES(?,'delete-blob',?,?)",uid,str(uuid.uuid4()),uid,body)
        return selected

def claim(repo,value,upload_ids):
    cut=boundary(value)
    ids=[str(uuid.UUID(str(x))) for x in upload_ids]
    if not ids:return []
    if len(ids)>LIMIT:raise Invalid('Cleanup batch limit exceeded')
    marks=','.join('?' for _ in ids)
    sql=("DECLARE @claimed TABLE(id uniqueidentifier,lease_token uniqueidentifier,kind varchar(20),aggregate_id uniqueidentifier,payload nvarchar(max),attempt int); "
         ";WITH pending AS(SELECT TOP(1) o.* FROM dbo.Outbox o WITH(UPDLOCK,READPAST,READCOMMITTEDLOCK) "
         "WHERE o.Kind='delete-blob' AND o.CompletedAt IS NULL AND o.AvailableAt<=SYSUTCDATETIME() "
         "AND (o.LeaseUntil IS NULL OR o.LeaseUntil<SYSUTCDATETIME()) AND o.Attempts<3 "
         "AND o.AggregateId IN ("+marks+") AND EXISTS(SELECT 1 FROM dbo.Uploads u WHERE u.UploadId=o.AggregateId AND "+eligible(repo)+") "
         "ORDER BY o.CreatedAt,o.OutboxId) UPDATE pending SET LeaseUntil=DATEADD(minute,5,SYSUTCDATETIME()),LeaseToken=NEWID(),Attempts=Attempts+1 "
         "OUTPUT inserted.OutboxId,inserted.LeaseToken,inserted.Kind,inserted.AggregateId,inserted.Payload,inserted.Attempts INTO @claimed; SELECT * FROM @claimed")
    return repo.query(sql,*ids,cut)

def target(repo,value,oid,token):
    cut=boundary(value)
    data=repo.query("SELECT u.UploadId AS id,u.BlobUri AS blob_uri,u.ETag AS etag FROM dbo.Uploads u JOIN dbo.Outbox o ON o.AggregateId=u.UploadId "
                    "WHERE o.OutboxId=? AND o.LeaseToken=? AND o.Kind='delete-blob' AND o.CompletedAt IS NULL "
                    "AND o.LeaseUntil>SYSUTCDATETIME() AND "+eligible(repo),oid,token,cut)
    return data[0] if data else None

def finish(repo,value,upload_ids):
    cut=boundary(value)
    for value_id in upload_ids:
        uid=str(uuid.UUID(str(value_id)))
        with repo.transaction() as c:
            c.execute("SELECT u.SessionHash,u.BlobUri,u.ETag FROM dbo.Uploads u WITH(UPDLOCK,HOLDLOCK) WHERE u.UploadId=? AND "+eligible(repo)+
                      " AND u.ExpiresAt<=SYSUTCDATETIME() AND EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.AggregateId=u.UploadId AND o.Kind='delete-blob' "
                      "AND o.CompletedAt IS NOT NULL AND o.LeaseUntil IS NULL) "
                      "AND NOT EXISTS(SELECT 1 FROM dbo.Profiles p WHERE p.UploadId=u.UploadId) AND NOT EXISTS(SELECT 1 FROM dbo.Results r WHERE r.UploadId=u.UploadId)",uid,cut)
            row=c.fetchone()
            if not row:continue
            owner,uri,etag=row
            c.execute("DELETE FROM dbo.ScanInbox WHERE BlobUri=? COLLATE Latin1_General_100_BIN2 AND ETag=? COLLATE Latin1_General_100_BIN2",uri,etag)
            c.execute("UPDATE dbo.WorkerFailures SET UploadId=NULL WHERE UploadId=?",uid)
            c.execute("DELETE FROM dbo.Uploads WHERE UploadId=?",uid)
            # Contact sessions and sessions containing any retained upload are never swept.
            c.execute("UPDATE dbo.Sessions SET CsrfToken='' WHERE SessionHash=? AND CreatedAt>=? AND ExpiresAt<=SYSUTCDATETIME() "
                      "AND NOT EXISTS(SELECT 1 FROM dbo.Uploads u WHERE u.SessionHash=?) "
                      "AND NOT EXISTS(SELECT 1 FROM dbo.SupportRequests s WHERE s.SessionHash=?)",owner,cut,owner,owner)
            c.execute("DELETE FROM dbo.Sessions WHERE SessionHash=? AND CreatedAt>=? AND ExpiresAt<=SYSUTCDATETIME() "
                      "AND NOT EXISTS(SELECT 1 FROM dbo.Uploads u WHERE u.SessionHash=?) "
                      "AND NOT EXISTS(SELECT 1 FROM dbo.SupportRequests s WHERE s.SessionHash=?)",owner,cut,owner,owner)

def exhausted(repo,value):
    cut=boundary(value)
    return bool(repo.query("SELECT TOP(1) u.UploadId FROM dbo.Uploads u WHERE "+eligible(repo)+
                           " AND EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.Kind='delete-blob' AND o.AggregateId=u.UploadId AND o.CompletedAt IS NULL AND o.Attempts>=3)",cut))
