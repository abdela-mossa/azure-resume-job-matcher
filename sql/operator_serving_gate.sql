-- Operator preparation only. NOT a schema migration; never included in startup.
-- Use SSMS as an authorized Database/Super Admin after actual dependency verification.
-- The default intentionally refuses execution. No personal records are changed.
DECLARE @ExplicitApproval bit=0;
DECLARE @Region varchar(30)='canadacentral';
DECLARE @Enable bit=0;
IF @ExplicitApproval<>1 THROW 50100,'Explicit operator verification/approval required',1;
IF @Region NOT IN ('canadacentral','canadaeast') THROW 50101,'Only Final regions are permitted',1;
IF DATABASEPROPERTYEX(DB_NAME(),'Updateability')<>'READ_WRITE' THROW 50102,'Writable listener required',1;
SET XACT_ABORT ON;
BEGIN TRANSACTION;
UPDATE dbo.RecoveryControl WITH(UPDLOCK,HOLDLOCK)
 SET ServingRegion=@Region,ServingEnabled=@Enable,Revision=Revision+1 WHERE Id=1;
IF @@ROWCOUNT<>1 THROW 50103,'Recovery control record missing',1;
COMMIT;
-- Opening this SQL gate alone does not open the web or worker environment gates.
-- During regional switching, hold the designated Blob recovery lease as well.
