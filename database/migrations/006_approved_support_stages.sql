-- Apply manually after 001-005 with serving/worker gates closed. Not executed offline.
SET XACT_ABORT ON;
BEGIN TRANSACTION;
DECLARE @lock int;
EXEC @lock=sp_getapplock @Resource='emerald-schema-migrations',@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=0;
IF @lock<0 THROW 50000,'Another migration is in progress',1;
IF EXISTS(SELECT 1 FROM dbo.SchemaVersions WHERE Version=6) BEGIN COMMIT; RETURN; END;
-- Approved amendment: Resolved remains In progress, never proof of closure.
DECLARE @constraint sysname;
SELECT @constraint=name FROM sys.check_constraints WHERE parent_object_id=OBJECT_ID('dbo.SupportRequests') AND definition LIKE '%Resolved%';
IF @constraint IS NOT NULL BEGIN
 DECLARE @dropConstraint nvarchar(max)=N'ALTER TABLE dbo.SupportRequests DROP CONSTRAINT '+QUOTENAME(@constraint);
 EXEC sys.sp_executesql @dropConstraint;
END;
UPDATE dbo.SupportRequests SET State=CASE State WHEN 'Resolved' THEN 'In progress' WHEN 'In Progress' THEN 'In progress' WHEN 'Waiting for User' THEN 'Waiting for requester' ELSE State END;
ALTER TABLE dbo.SupportRequests ADD CONSTRAINT CK_SupportRequests_ApprovedStage
 CHECK(State COLLATE Latin1_General_100_BIN2 IN ('New','In progress','Waiting for requester','Closed'));
ALTER TABLE dbo.SupportRequests ADD GmailReplyConfirmedAt datetime2 NULL,HandlingCompletedAt datetime2 NULL;
-- Never fabricate reply evidence for old Closed cases; preserve original ClosedAt.
-- SQL administrators record evidence through the separate operator reference only.
DENY UPDATE ON OBJECT::dbo.SupportRequests(GmailReplyConfirmedAt,HandlingCompletedAt) TO emerald_web;
DENY UPDATE ON OBJECT::dbo.SupportRequests(GmailReplyConfirmedAt,HandlingCompletedAt) TO emerald_worker;
INSERT dbo.SchemaVersions(Version) VALUES(6);
COMMIT;
