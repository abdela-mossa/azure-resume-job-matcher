-- OPERATOR ONLY, NOT A MIGRATION. Abdela/Database Admin uses a private reviewed copy.
-- No fabricated expiry, closure, queue acknowledgment or external-deletion timestamp.
-- Run Prepare, then the scoped external-deletion script, then Finalize after actual checks.
SET NOCOUNT ON;
SET XACT_ABORT ON;
DECLARE @OperatorApprovedEarlyErasure bit=0,@WorkersQuiescedVerified bit=0;
DECLARE @Phase varchar(10)='Inspect',@Scope varchar(10)='proof';
DECLARE @UploadId uniqueidentifier=NULL,@RequestId uniqueidentifier=NULL;
DECLARE @SessionHash char(64)=NULL; -- exact private proof receipt; required for proof scope
IF ISNULL(@OperatorApprovedEarlyErasure,0)<>1 OR ISNULL(@WorkersQuiescedVerified,0)<>1
 THROW 50100,'Explicit scoped erasure and quiesced-worker verification required',1;
IF ISNULL(IS_ROLEMEMBER('db_owner'),0)<>1 AND USER_NAME()<>'dbo'
 THROW 50100,'Database administrator authority required; no website operation',1;
IF @Phase NOT IN ('Prepare','Finalize') OR @Scope NOT IN ('proof','support')
 THROW 50100,'Choose one reviewed scope and phase',1;
IF (@Scope='proof' AND (@SessionHash IS NULL OR @RequestId IS NOT NULL))
 OR (@Scope='support' AND (@RequestId IS NULL OR @UploadId IS NOT NULL OR @SessionHash IS NOT NULL))
 THROW 50100,'Exact proof session/upload or support request scope required',1;
BEGIN TRANSACTION;
DECLARE @items TABLE(UploadId uniqueidentifier PRIMARY KEY);
DECLARE @owner char(64),@board int,@closed datetime2,@found bit=0;
IF @Scope='proof'
BEGIN
 SELECT @found=1,@owner=SessionHash FROM dbo.Sessions WITH(UPDLOCK,HOLDLOCK) WHERE SessionHash=@SessionHash;
 IF @found=0 BEGIN ROLLBACK; THROW 50100,'Session absent; verify prior erasure evidence, do not infer external absence',1; END;
 IF @UploadId IS NULL
 BEGIN
  IF EXISTS(SELECT 1 FROM dbo.Uploads WHERE SessionHash=@owner)
  BEGIN ROLLBACK; THROW 50100,'Existing upload IDs must be reviewed explicitly before erasure',1; END;
 END
 ELSE
 BEGIN
  INSERT @items SELECT UploadId FROM dbo.Uploads WITH(UPDLOCK,HOLDLOCK)
   WHERE UploadId=@UploadId AND Kind='resume' AND SessionHash=@owner AND SupportId IS NULL;
  IF @@ROWCOUNT<>1 BEGIN ROLLBACK; THROW 50100,'Exact consented resume scope missing; investigate',1; END;
 END;
END
ELSE
BEGIN
 SELECT @found=1,@owner=SessionHash,@board=BoardItemId,@closed=ClosedAt
 FROM dbo.SupportRequests WITH(UPDLOCK,HOLDLOCK) WHERE RequestId=@RequestId;
 IF @found=0 OR @closed IS NULL OR @board IS NULL
 BEGIN ROLLBACK; THROW 50100,'First closure and reconciled real Boards identity required; no guessed closure',1; END;
 INSERT @items SELECT UploadId FROM dbo.Uploads WITH(UPDLOCK,HOLDLOCK) WHERE SupportId=@RequestId;
 IF (SELECT COUNT(*) FROM @items)>10 OR EXISTS(SELECT 1 FROM dbo.Uploads WHERE UploadId IN(SELECT UploadId FROM @items) AND (Kind<>'support' OR SessionHash<>@owner))
 BEGIN ROLLBACK; THROW 50100,'Unexpected attachment scope; preserve and investigate',1; END;
END;
IF EXISTS(SELECT 1 FROM dbo.Uploads child WHERE child.SourceUploadId IN(SELECT UploadId FROM @items)
 AND child.UploadId NOT IN(SELECT UploadId FROM @items))
BEGIN ROLLBACK; THROW 50100,'Released copy lies outside approved scope; preserve and reconcile',1; END;
IF EXISTS(SELECT 1 FROM dbo.Uploads u JOIN @items i ON i.UploadId=u.UploadId WHERE u.LeaseUntil>SYSUTCDATETIME())
 OR EXISTS(SELECT 1 FROM dbo.Outbox o WHERE (o.AggregateId IN(SELECT UploadId FROM @items) OR o.AggregateId=@RequestId)
 AND (o.LeaseUntil>SYSUTCDATETIME() OR (o.Kind NOT IN ('delete-blob','delete-board') AND o.CompletedAt IS NULL)))
BEGIN ROLLBACK; THROW 50100,'Drain real work/leases first; never mark unfinished tasks completed',1; END;
IF @Phase='Prepare'
BEGIN
 IF @Scope='support'
  UPDATE dbo.SupportRequests SET DeletionStartedAt=COALESCE(DeletionStartedAt,SYSUTCDATETIME()) WHERE RequestId=@RequestId;
 INSERT dbo.Outbox(OutboxId,Kind,AggregateId,Payload)
 SELECT NEWID(),'delete-blob',u.UploadId,
  (SELECT RIGHT(u.BlobUri,CHARINDEX('/',REVERSE(u.BlobUri))-1) AS name,u.ETag AS etag,u.ContainerRole AS container_role,u.BlobUri AS blob_uri FOR JSON PATH,WITHOUT_ARRAY_WRAPPER)
 FROM dbo.Uploads u JOIN @items i ON i.UploadId=u.UploadId
 WHERE NOT EXISTS(SELECT 1 FROM dbo.Outbox o WITH(UPDLOCK,HOLDLOCK) WHERE o.Kind='delete-blob' AND o.AggregateId=u.UploadId);
 IF @Scope='support'
  INSERT dbo.Outbox(OutboxId,Kind,AggregateId,Payload)
  SELECT NEWID(),'delete-board',@RequestId,(SELECT @board AS board_id FOR JSON PATH,WITHOUT_ARRAY_WRAPPER)
  WHERE NOT EXISTS(SELECT 1 FROM dbo.Outbox WITH(UPDLOCK,HOLDLOCK) WHERE Kind='delete-board' AND AggregateId=@RequestId);
END
ELSE
BEGIN
 IF EXISTS(SELECT 1 FROM @items i WHERE NOT EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.Kind='delete-blob' AND o.AggregateId=i.UploadId AND o.CompletedAt IS NOT NULL))
  OR (@Scope='support' AND (NOT EXISTS(SELECT 1 FROM dbo.Outbox WHERE Kind='delete-board' AND AggregateId=@RequestId AND CompletedAt IS NOT NULL)
   OR NOT EXISTS(SELECT 1 FROM dbo.SupportRequests WHERE RequestId=@RequestId AND MailDeletionConfirmedAt IS NOT NULL)))
 BEGIN ROLLBACK; THROW 50100,'Real blob/Boards/Gmail confirmations required; no SQL-only deletion success',1; END;
 IF @Scope='support' AND (EXISTS(SELECT 1 FROM dbo.Profiles WHERE UploadId IN(SELECT UploadId FROM @items)) OR EXISTS(SELECT 1 FROM dbo.Results WHERE UploadId IN(SELECT UploadId FROM @items)))
 BEGIN ROLLBACK; THROW 50100,'Unexpected resume data in support scope; investigate',1; END;
 -- Authorized earlier erasure; no expiry or first/valid closure is rewritten.
 DELETE FROM dbo.Profiles WHERE UploadId IN(SELECT UploadId FROM @items);
 DELETE FROM dbo.Results WHERE UploadId IN(SELECT UploadId FROM @items);
 DELETE i FROM dbo.ScanInbox i JOIN dbo.Uploads u ON i.BlobUri=u.BlobUri COLLATE Latin1_General_100_BIN2 AND i.ETag=u.ETag COLLATE Latin1_General_100_BIN2
  WHERE u.UploadId IN(SELECT UploadId FROM @items);
 UPDATE dbo.WorkerFailures SET UploadId=NULL WHERE UploadId IN(SELECT UploadId FROM @items);
 DELETE FROM dbo.Uploads WHERE UploadId IN(SELECT UploadId FROM @items);
 IF @Scope='support' DELETE FROM dbo.SupportRequests WHERE RequestId=@RequestId; -- state receipts cascade normally
 DELETE o FROM dbo.Outbox o WHERE (o.AggregateId IN(SELECT UploadId FROM @items) OR o.AggregateId=@RequestId)
  AND o.CompletedAt IS NOT NULL AND o.LeaseUntil IS NULL
  AND NOT EXISTS(SELECT 1 FROM dbo.Outbox pending WHERE pending.AggregateId=o.AggregateId AND pending.CompletedAt IS NULL);
 DELETE FROM dbo.Sessions WHERE SessionHash=@owner
  AND NOT EXISTS(SELECT 1 FROM dbo.Uploads WHERE SessionHash=@owner)
  AND NOT EXISTS(SELECT 1 FROM dbo.SupportRequests WHERE SessionHash=@owner);
END;
COMMIT;
SELECT @Phase AS CompletedSQLPhase,(SELECT COUNT(*) FROM @items) AS ScopedUploadCount;
-- This confirms the SQL phase only. Independently inspect storage/orphans, Boards,
-- Gmail/Trash, provider backups/soft delete, and record genuine external evidence.
