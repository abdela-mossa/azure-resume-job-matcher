-- Fresh installation profile; managed identities may only SELECT it.
IF OBJECT_ID('dbo.RegionalStorageOrigins') IS NULL CREATE TABLE dbo.RegionalStorageOrigins(Region varchar(30) NOT NULL PRIMARY KEY CHECK(Region IN ('westcentralus','westus2')),BlobEndpoint nvarchar(200) NOT NULL UNIQUE);
IF OBJECT_ID('dbo.InstallationControl') IS NULL CREATE TABLE dbo.InstallationControl(Id int NOT NULL PRIMARY KEY CHECK(Id=1),SupportFromUtc datetime2 NOT NULL);
GRANT SELECT ON dbo.RegionalStorageOrigins TO emerald_web;
GRANT SELECT ON dbo.RegionalStorageOrigins TO emerald_worker;
GRANT SELECT ON dbo.InstallationControl TO emerald_worker;
GO
-- NEW NARROW OWNERSHIP-CHAIN HELPER. No broad DELETE grant on dbo.Outbox.
CREATE OR ALTER PROCEDURE dbo.DeleteSupportRetentionIntents
 @RequestId uniqueidentifier,@SupportFromUtc datetime2,
 @BlobEndpoint nvarchar(200),@Quarantine nvarchar(63),@Released nvarchar(63),
 @SourceCustodyRegion varchar(30)=NULL
AS
BEGIN
 SET NOCOUNT ON; SET XACT_ABORT ON;
 IF @RequestId IS NULL OR @BlobEndpoint IS NULL OR @Quarantine IS NULL OR @Released IS NULL OR @SupportFromUtc<(SELECT SupportFromUtc FROM dbo.InstallationControl WHERE Id=1) OR @SupportFromUtc IS NULL
 OR @Quarantine<>N'support-quarantine' OR @Released<>N'support-released'
 THROW 50143,'Exact accepted regional retention scope required',1;
 BEGIN TRANSACTION;
 -- Hold the serving-owner row until provider receipts are checked and intents removed.
 -- Exact owner/origin pairs only; never reinterpret source-region Blob custody.
 DECLARE @ActiveRegion varchar(30);
 SELECT @ActiveRegion=ServingRegion FROM dbo.RecoveryControl WITH(UPDLOCK,HOLDLOCK)
 WHERE Id=1 AND ServingEnabled=1 AND ServingRegion IN ('westcentralus','westus2');
 IF @ActiveRegion IS NULL THROW 50143,'Enabled approved serving owner required',1;
 DECLARE @CustodyRegion varchar(30)=COALESCE(@SourceCustodyRegion,@ActiveRegion);
 IF @SourceCustodyRegion IS NOT NULL AND
 (IS_ROLEMEMBER('db_owner')<>1 OR IS_ROLEMEMBER('db_owner') IS NULL OR @SourceCustodyRegion=@ActiveRegion
 OR @SourceCustodyRegion NOT IN ('westcentralus','westus2')
 OR NOT EXISTS(SELECT 1 FROM dbo.Uploads WHERE SupportId=@RequestId))
 THROW 50143,'Existing database owner and exact retained source-attachment case required',1;
 IF NOT EXISTS(SELECT 1 FROM dbo.RegionalStorageOrigins WHERE Region=@CustodyRegion AND BlobEndpoint COLLATE Latin1_General_100_BIN2=@BlobEndpoint COLLATE Latin1_General_100_BIN2)
 THROW 50143,'Exact configured custody origin required',1;
 DECLARE @hold bit,@reconcile bit,@history bit,@premature bit,@bid int,@reply datetime2,@handling datetime2,@mail datetime2,@found bit=0;
 SELECT @found=1,@bid=BoardItemId,@reply=GmailReplyConfirmedAt,@handling=HandlingCompletedAt,@mail=MailDeletionConfirmedAt,@hold=RetentionHold,@reconcile=ReconciliationRequired,@history=HistoryIssue,@premature=PrematureClosure
 FROM dbo.SupportRequests WITH(UPDLOCK,HOLDLOCK) WHERE RequestId=@RequestId AND CreatedAt>=@SupportFromUtc
 AND DeletionStartedAt IS NOT NULL AND
 (ClosedAt<=DATEADD(day,-27,SYSUTCDATETIME()) OR (ClosedAt IS NULL AND BoardItemId IS NULL AND CreatedAt<=DATEADD(day,-30,SYSUTCDATETIME())));
 IF @found=0 OR @hold=1 OR @reconcile=1 OR @history=1 OR @premature=1 OR ((@bid IS NOT NULL OR @reply IS NOT NULL OR @handling IS NOT NULL) AND @mail IS NULL)
 THROW 50144,'Prepared due case and actual mail evidence required',1;
 IF EXISTS(SELECT 1 FROM dbo.Uploads u WHERE SupportId=@RequestId AND
 (CreatedAt<@SupportFromUtc OR Kind<>'support' OR (IsReleaseCopy=1 AND SourceUploadId IS NULL) OR (IsReleaseCopy=0 AND SourceUploadId IS NOT NULL) OR ContainerRole<>CASE WHEN IsReleaseCopy=1 THEN 'released' ELSE 'quarantine' END OR BlobUri COLLATE Latin1_General_100_BIN2<>
 (@BlobEndpoint+'/'+CASE WHEN IsReleaseCopy=1 THEN @Released ELSE @Quarantine END+'/'
 +LOWER(CONVERT(varchar(36),CASE WHEN IsReleaseCopy=1 THEN SourceUploadId ELSE UploadId END))+Extension) COLLATE Latin1_General_100_BIN2
 OR NOT EXISTS(SELECT 1 FROM dbo.Outbox o WHERE o.AggregateId=u.UploadId AND o.Kind='delete-blob' AND o.CompletedAt IS NOT NULL AND o.LeaseUntil IS NULL)))
 OR (@bid IS NOT NULL AND NOT EXISTS(SELECT 1 FROM dbo.Outbox WHERE AggregateId=@RequestId AND Kind='delete-board' AND CompletedAt IS NOT NULL AND LeaseUntil IS NULL))
 OR EXISTS(SELECT 1 FROM dbo.Outbox o WHERE (o.AggregateId=@RequestId OR o.AggregateId IN(SELECT UploadId FROM dbo.Uploads WHERE SupportId=@RequestId))
 AND (o.LeaseUntil>SYSUTCDATETIME() OR (o.Kind IN ('delete-blob','delete-board') AND o.CompletedAt IS NULL)))
 THROW 50145,'Provider deletion receipts or lease readiness missing',1;
 IF EXISTS(SELECT 1 FROM dbo.Outbox o WHERE (o.AggregateId=@RequestId AND o.Kind NOT IN ('support','delete-board')) OR (o.AggregateId IN(SELECT UploadId FROM dbo.Uploads WHERE SupportId=@RequestId) AND o.Kind<>'delete-blob'))
 THROW 50146,'Unknown work cannot be removed by support retention',1;
 DELETE dbo.Outbox WHERE AggregateId=@RequestId OR AggregateId IN(SELECT UploadId FROM dbo.Uploads WHERE SupportId=@RequestId);
 COMMIT;
END;
GO
GRANT EXECUTE ON dbo.DeleteSupportRetentionIntents TO emerald_worker;
DENY EXECUTE ON dbo.DeleteSupportRetentionIntents TO emerald_web;
GO


IF NOT EXISTS(SELECT 1 FROM dbo.SchemaVersions WHERE Version=17) INSERT dbo.SchemaVersions(Version) VALUES(17);
GO
