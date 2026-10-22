-- Owner-applied with gates closed after 001-009. No live execution claimed.
-- Legacy receipts lack trustworthy lifecycle: refuse to invent expiry or discard rows.
SET XACT_ABORT ON;
BEGIN TRANSACTION;
DECLARE @lock int;
EXEC @lock=sp_getapplock @Resource='emerald-schema-migrations',@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=0;
IF @lock<0 THROW 50000,'Another migration is in progress',1;
IF EXISTS(SELECT 1 FROM dbo.SchemaVersions WHERE Version=10) BEGIN COMMIT; RETURN; END;
IF (SELECT COUNT(*) FROM dbo.SchemaVersions WHERE Version BETWEEN 1 AND 9)<>9
 THROW 50040,'Apply and verify prerequisites through 009',1;
IF EXISTS(SELECT 1 FROM dbo.ScanInbox)
 THROW 50041,'Legacy receipts have unknown lifecycle: investigate under closed gates before migration',1;
ALTER TABLE dbo.ScanInbox ADD ExpiresAt datetime2 NOT NULL;
INSERT dbo.SchemaVersions(Version) VALUES(10);
COMMIT;
