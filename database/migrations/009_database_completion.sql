-- Owner-applied only, after reviewed reapplication of 002/003/004 and versions 001-008.
-- No application data is populated or activated. Requires serving/worker gates closed.
SET XACT_ABORT ON;
BEGIN TRANSACTION;
DECLARE @lock int;
EXEC @lock=sp_getapplock @Resource='emerald-schema-migrations',@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=0;
IF @lock<0 THROW 50000,'Another migration is in progress',1;
IF EXISTS(SELECT 1 FROM dbo.SchemaVersions WHERE Version=9) BEGIN COMMIT; RETURN; END;
IF (SELECT COUNT(*) FROM dbo.SchemaVersions WHERE Version BETWEEN 1 AND 8)<>8
 THROW 50030,'Apply and verify every prerequisite through 008; reapply updated 002/003/004 where needed',1;
IF OBJECT_DEFINITION(OBJECT_ID('dbo.SaveReviewedJob')) IS NULL
 OR OBJECT_DEFINITION(OBJECT_ID('dbo.SaveReviewedJob')) NOT LIKE '%@RequirementsReviewed%'
 OR OBJECT_DEFINITION(OBJECT_ID('dbo.SaveReviewedJob')) NOT LIKE '%@AvailabilityVerified%'
 THROW 50030,'Updated reviewed-job procedure must be installed before 009',1;
DECLARE @default sysname;
SELECT @default=d.name FROM sys.default_constraints d JOIN sys.columns c
 ON c.object_id=d.parent_object_id AND c.column_id=d.parent_column_id
 WHERE d.parent_object_id=OBJECT_ID('dbo.Jobs') AND c.name='Active';
IF @default IS NOT NULL BEGIN
 DECLARE @dropDefault nvarchar(max)=N'ALTER TABLE dbo.Jobs DROP CONSTRAINT '+QUOTENAME(@default);
 EXEC sys.sp_executesql @dropDefault;
END;
ALTER TABLE dbo.Jobs ADD CONSTRAINT DF_Jobs_Active_Inactive DEFAULT(0) FOR Active;
-- Preserve ALL existing Active values. Never UPDATE Jobs here.
IF OBJECT_ID('dbo.ScanEvents','U') IS NOT NULL
BEGIN
 IF EXISTS(SELECT 1 FROM dbo.ScanEvents)
  THROW 50031,'Unexpected legacy scan records: investigate and preserve them; no automatic discard',1;
 IF EXISTS(SELECT 1 FROM sys.sql_expression_dependencies WHERE referenced_id=OBJECT_ID('dbo.ScanEvents'))
    OR EXISTS(SELECT 1 FROM sys.foreign_keys WHERE referenced_object_id=OBJECT_ID('dbo.ScanEvents'))
  THROW 50032,'Unexpected database dependency on legacy scan table; investigate before removal',1;
 DROP TABLE dbo.ScanEvents;
END;
INSERT dbo.SchemaVersions(Version) VALUES(9);
COMMIT;
