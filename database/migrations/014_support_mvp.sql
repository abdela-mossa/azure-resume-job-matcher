-- REVIEW CANDIDATE ONLY. Not executed. Owner applies after 013 with gates off.
-- Web/worker processes must be quiesced; do not run alongside old support writers.
-- Legacy replay is not authorized: refuse all pending support cases; never guess/reset.
SET XACT_ABORT ON;
BEGIN TRY
BEGIN TRANSACTION;
DECLARE @lock int;
EXEC @lock=sp_getapplock @Resource='emerald-schema-migrations',@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=0;
IF @lock<0 THROW 50000,'Another migration is in progress',1;
IF EXISTS(SELECT 1 FROM dbo.SchemaVersions WHERE Version=14)
BEGIN
 IF COL_LENGTH('dbo.Outbox','BoardsCreateStartedAt')<>8
 OR COL_LENGTH('dbo.Outbox','BoardsCreateStartedAt') IS NULL
 OR OBJECT_ID('dbo.ReadSupportCase','P') IS NULL
 OR DATABASE_PRINCIPAL_ID('emerald_support_reader') IS NULL
 OR NOT EXISTS(SELECT 1 FROM sys.triggers WHERE object_id=OBJECT_ID('dbo.PreserveBoardsCreateStart','TR')
   AND parent_id=OBJECT_ID('dbo.Outbox') AND is_disabled=0)
  THROW 50062,'Support migration drift requires owner review',1;
 COMMIT; RETURN;
END;
IF NOT EXISTS(SELECT 1 FROM dbo.SchemaVersions WHERE Version=13)
 THROW 50062,'Apply prerequisite 013',1;
IF COL_LENGTH('dbo.Outbox','BoardsCreateStartedAt') IS NOT NULL
 OR OBJECT_ID('dbo.ReadSupportCase','P') IS NOT NULL
 OR OBJECT_ID('dbo.PreserveBoardsCreateStart','TR') IS NOT NULL
 OR DATABASE_PRINCIPAL_ID('emerald_support_reader') IS NOT NULL
 THROW 50062,'Unexpected support objects require owner review',1;
IF EXISTS(SELECT 1 FROM dbo.Outbox WITH(TABLOCKX,HOLDLOCK)
 WHERE Kind='support' AND CompletedAt IS NULL)
 THROW 50062,'Pending legacy support exists; separately approved handling required',1;
ALTER TABLE dbo.Outbox ADD BoardsCreateStartedAt datetime2 NULL;
-- Latch may only transition from NULL to a SQL timestamp. Retry/defer cannot erase it.
EXEC(N'CREATE OR ALTER TRIGGER dbo.PreserveBoardsCreateStart ON dbo.Outbox AFTER UPDATE AS
BEGIN
 SET NOCOUNT ON;
 IF EXISTS(SELECT 1 FROM inserted i JOIN deleted d ON i.OutboxId=d.OutboxId
 WHERE d.BoardsCreateStartedAt IS NOT NULL AND
 (i.BoardsCreateStartedAt IS NULL OR i.BoardsCreateStartedAt<>d.BoardsCreateStartedAt))
 THROW 50063,''Boards create latch cannot be reset'',1;
END;');
IF DATABASE_PRINCIPAL_ID('emerald_support_reader') IS NULL CREATE ROLE emerald_support_reader;
EXEC(N'CREATE OR ALTER PROCEDURE dbo.ReadSupportCase
 @RequestId uniqueidentifier,@AdditionalContext bit=0
AS
BEGIN
 SET NOCOUNT ON;
 IF NOT EXISTS(SELECT 1 FROM dbo.SchemaVersions WHERE Version=14)
  THROW 50062,''Support database capabilities unavailable'',1;
 SELECT RequestId,BoardItemId,Category,CreatedAt,Email,Subject,Message,
 CASE WHEN @AdditionalContext=1 THEN Name ELSE NULL END AS Name,
 CASE WHEN @AdditionalContext=1 THEN ErrorReference ELSE NULL END AS ErrorReference
 FROM dbo.SupportRequests
 WHERE RequestId=@RequestId AND BoardItemId IS NOT NULL AND DeletionStartedAt IS NULL
 AND (ClosedAt IS NULL OR ClosedAt>DATEADD(day,-30,SYSUTCDATETIME()))
 AND NOT EXISTS(SELECT 1 FROM dbo.Uploads WHERE SupportId=@RequestId);
END;');
GRANT EXECUTE ON dbo.ReadSupportCase TO emerald_support_reader;
DENY SELECT,INSERT,UPDATE,DELETE ON SCHEMA::dbo TO emerald_support_reader;
DENY EXECUTE ON dbo.ReadSupportCase TO emerald_web;
DENY EXECUTE ON dbo.ReadSupportCase TO emerald_worker;
-- No Entra users, identities or memberships are created here.
INSERT dbo.SchemaVersions(Version) VALUES(14);
COMMIT;
END TRY
BEGIN CATCH
 IF XACT_STATE()<>0 ROLLBACK TRANSACTION;
 THROW;
END CATCH;
