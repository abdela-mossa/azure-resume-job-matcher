-- READ-ONLY OPERATOR CHECK, NOT A MIGRATION. Run only before the first proof/intake.
DECLARE @OwnerApprovedFreshCheck bit=0;
IF ISNULL(@OwnerApprovedFreshCheck,0)<>1 THROW 50110,'Owner review required before live database verification',1;
IF (SELECT COUNT(*) FROM dbo.SchemaVersions)<>13
 OR (SELECT COUNT(*) FROM dbo.SchemaVersions WHERE Version BETWEEN 1 AND 13)<>13
 THROW 50110,'Expected complete fresh migrations 001-013',1;
IF EXISTS(SELECT 1 FROM dbo.Jobs) OR EXISTS(SELECT 1 FROM dbo.AnalyticsCategories)
 OR EXISTS(SELECT 1 FROM dbo.Sessions) OR EXISTS(SELECT 1 FROM dbo.Uploads)
 OR EXISTS(SELECT 1 FROM dbo.Profiles) OR EXISTS(SELECT 1 FROM dbo.Results)
 OR EXISTS(SELECT 1 FROM dbo.SupportRequests) OR EXISTS(SELECT 1 FROM dbo.SupportStateEvents)
 OR EXISTS(SELECT 1 FROM dbo.ScanInbox) OR EXISTS(SELECT 1 FROM dbo.Outbox)
 OR EXISTS(SELECT 1 FROM dbo.WorkerFailures) OR EXISTS(SELECT 1 FROM dbo.UsageCounters)
 THROW 50110,'Fresh recreation refuses existing application/operational records; investigate, do not delete or restore automatically',1;
IF (SELECT COUNT(*) FROM dbo.RecoveryControl)<>1 OR NOT EXISTS(
 SELECT 1 FROM dbo.RecoveryControl WHERE Id=1 AND ServingEnabled=0 AND ServingRegion IS NULL AND Revision=0)
 THROW 50110,'Only disabled initial RecoveryControl state is allowed',1;
IF (SELECT COUNT(*) FROM sys.tables WHERE schema_id=SCHEMA_ID('dbo') AND is_ms_shipped=0)<>14
 THROW 50110,'Expected 14 final tables including SchemaVersions; inspect unexpected objects',1;
IF (SELECT COUNT(*) FROM sys.foreign_keys WHERE schema_id=SCHEMA_ID('dbo'))<>8
 THROW 50110,'Expected eight SQL foreign keys',1;
SELECT 'Fresh schema and required disabled initialization verified in this database' AS CheckResult;
-- Does not verify identities/firewalls/RCSI, app gates, SQL replication, Azure services,
-- restored external data, or future deployment success. No rows are changed here.
