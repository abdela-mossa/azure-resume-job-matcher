-- Prepared only. Apply after 001..004 with a Database Admin identity.
-- No live SQL engine has verified this migration.
SET XACT_ABORT ON;
BEGIN TRANSACTION;
DECLARE @lock int;
EXEC @lock=sp_getapplock @Resource='emerald-schema-migrations',@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=0;
IF @lock<0 THROW 50000,'Another migration is in progress',1;
IF EXISTS(SELECT 1 FROM dbo.SchemaVersions WHERE Version=5) BEGIN COMMIT; RETURN; END;
ALTER TABLE dbo.Outbox ADD LeaseToken uniqueidentifier NULL;
ALTER TABLE dbo.Uploads ADD QueuedAt datetime2 NULL,CompletedAt datetime2 NULL;
ALTER TABLE dbo.SupportRequests ADD BoardRevision int NOT NULL DEFAULT 0,BoardSyncAt datetime2 NULL,
 RetentionHold bit NOT NULL DEFAULT 0,DeletionStartedAt datetime2 NULL,
 MailDeletionConfirmedAt datetime2 NULL;
CREATE TABLE dbo.ScanInbox(
 EventId nvarchar(200) NOT NULL PRIMARY KEY,EventHash char(64) NOT NULL,
 BlobUri nvarchar(2000) COLLATE Latin1_General_100_BIN2 NOT NULL,
 ETag varchar(200) COLLATE Latin1_General_100_BIN2 NOT NULL,Clean bit NOT NULL,
 ReceivedAt datetime2 NOT NULL DEFAULT SYSUTCDATETIME());
CREATE INDEX IX_ScanInbox_Received ON dbo.ScanInbox(ReceivedAt);
CREATE TABLE dbo.WorkerFailures(
 Reference uniqueidentifier NOT NULL PRIMARY KEY,UploadId uniqueidentifier NULL,
 CreatedAt datetime2 NOT NULL DEFAULT SYSUTCDATETIME(),AcknowledgedAt datetime2 NULL);
-- Existing HTTP SDK ETags are normally quoted; canonicalize previously unquoted forms.
UPDATE dbo.Uploads SET ETag='"'+ETag+'"' WHERE LEFT(ETag,1)<>'"';
GRANT SELECT,INSERT,DELETE ON dbo.ScanInbox TO emerald_worker;
-- Only Functions may apply scan evidence. The web role cannot set Clean.
GRANT SELECT,INSERT,UPDATE ON dbo.WorkerFailures TO emerald_worker;
-- Preserve original-region provenance for cleanup rows prepared by the previous code.
UPDATE o SET Payload=JSON_MODIFY(o.Payload,'$.blob_uri',u.BlobUri)
 FROM dbo.Outbox o JOIN dbo.Uploads u ON u.UploadId=o.AggregateId
 WHERE o.Kind='delete-blob' AND JSON_VALUE(o.Payload,'$.blob_uri') IS NULL;
INSERT dbo.SchemaVersions(Version) VALUES(5);
COMMIT;
