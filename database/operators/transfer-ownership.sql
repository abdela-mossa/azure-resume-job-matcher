-- Review each invocation under the recovery lease; never bypass drain/fencing.
:setvar DatabaseName "emerald-rsjm"
:setvar ExpectedRegion "westcentralus"
:setvar ExpectedEnabled "0"
:setvar ExpectedRevision "0"
:setvar NewRegion "westcentralus"
:setvar NewEnabled "1"
:on error exit
SET XACT_ABORT ON;
IF DB_NAME()<>N'$(DatabaseName)' OR DATABASEPROPERTYEX(DB_NAME(),'Updateability')<>N'READ_WRITE'
 THROW 51002,'Exact writable primary required',1;
IF '$(NewRegion)' NOT IN ('westcentralus','westus2') OR '$(ExpectedRegion)' NOT IN ('westcentralus','westus2')
 THROW 51002,'Approved regional pair required',1;
BEGIN TRANSACTION;
UPDATE dbo.RecoveryControl WITH(UPDLOCK,HOLDLOCK)
 SET ServingRegion='$(NewRegion)',ServingEnabled=CONVERT(bit,'$(NewEnabled)'),Revision=Revision+1
 WHERE Id=1 AND Revision=CONVERT(bigint,'$(ExpectedRevision)') AND ServingEnabled=CONVERT(bit,'$(ExpectedEnabled)')
 AND ISNULL(ServingRegion,'$(ExpectedRegion)')='$(ExpectedRegion)';
IF @@ROWCOUNT<>1 BEGIN ROLLBACK;THROW 51002,'Owner/revision changed; do not retry blindly',1;END;
COMMIT;
SELECT ServingRegion,ServingEnabled,Revision FROM dbo.RecoveryControl WHERE Id=1;
