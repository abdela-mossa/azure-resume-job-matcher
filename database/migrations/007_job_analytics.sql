-- Owner-applied preparation only. No data is seeded or activated.
-- Requires 001/002. Independent of pending support migration 006.
SET XACT_ABORT ON;
BEGIN TRANSACTION;
DECLARE @lock int;
EXEC @lock=sp_getapplock @Resource='emerald-schema-migrations',@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=0;
IF @lock<0 THROW 50000,'Another migration is in progress',1;
IF EXISTS(SELECT 1 FROM dbo.SchemaVersions WHERE Version=7) BEGIN COMMIT; RETURN; END;
IF NOT EXISTS(SELECT 1 FROM sys.databases WHERE database_id=DB_ID() AND is_read_committed_snapshot_on=1)
 THROW 50020,'READ_COMMITTED_SNAPSHOT must be verified before analytics activation',1;
CREATE TABLE dbo.AnalyticsCategories(
 CategoryId int IDENTITY(1,1) NOT NULL PRIMARY KEY,
 Label nvarchar(120) COLLATE Latin1_General_100_BIN2 NOT NULL UNIQUE,
 CONSTRAINT CK_AnalyticsCategories_Label CHECK(
   LEN(LTRIM(RTRIM(Label)))>0 AND DATALENGTH(Label)=DATALENGTH(LTRIM(RTRIM(Label)))
   AND Label COLLATE Latin1_General_100_CI_AS<>N'Unknown'));
ALTER TABLE dbo.Jobs ADD AnalyticsCategoryId int NULL,
 AnalyticsCountry varchar(24) COLLATE Latin1_General_100_BIN2 NULL;
EXEC(N'ALTER TABLE dbo.Jobs ADD CONSTRAINT FK_Jobs_AnalyticsCategory
 FOREIGN KEY(AnalyticsCategoryId) REFERENCES dbo.AnalyticsCategories(CategoryId);
ALTER TABLE dbo.Jobs ADD CONSTRAINT CK_Jobs_AnalyticsCountry CHECK(
 AnalyticsCountry IS NULL OR (AnalyticsCountry IN (''Canada'',''United States'',''Canada & United States'')
 AND DATALENGTH(AnalyticsCountry)=DATALENGTH(LTRIM(RTRIM(AnalyticsCountry)))));
CREATE INDEX IX_Jobs_ActiveAnalytics ON dbo.Jobs(AnalyticsCategoryId,AnalyticsCountry) WHERE Active=1;
');
GRANT SELECT ON dbo.AnalyticsCategories TO emerald_web;
-- Database Admins approve/maintain this separate controlled list and job metadata.
-- Existing NULL metadata displays Unknown; no category/country is inferred.
-- No DELETE CASCADE, duplicate merging, data import or posting activation.
INSERT dbo.SchemaVersions(Version) VALUES(7);
COMMIT;
