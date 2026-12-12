-- NEW installation only. Substitute your own recorded values, then review/run once.
:setvar DatabaseName "emerald-rsjm"
:setvar WcusBlob "https://yourwcusapp.blob.core.windows.net"
:setvar Wus2Blob "https://yourwus2app.blob.core.windows.net"
:setvar SupportFromUtc "2026-12-01T00:00:00Z"
:on error exit
SET XACT_ABORT ON;
IF DB_NAME()<>N'$(DatabaseName)' OR DATABASEPROPERTYEX(DB_NAME(),'Updateability')<>N'READ_WRITE'
 THROW 51001,'Exact writable new installation required',1;
IF EXISTS(SELECT 1 FROM dbo.InstallationControl) OR EXISTS(SELECT 1 FROM dbo.RegionalStorageOrigins)
 THROW 51001,'Existing profile must not be overwritten',1;
IF N'$(WcusBlob)'=N'$(Wus2Blob)' OR N'$(WcusBlob)' LIKE N'%your%' OR N'$(Wus2Blob)' LIKE N'%your%'
 THROW 51001,'Distinct real storage endpoints required',1;
BEGIN TRANSACTION;
INSERT dbo.InstallationControl(Id,SupportFromUtc) VALUES(1,CONVERT(datetime2,REPLACE('$(SupportFromUtc)','Z',''),126));
INSERT dbo.RegionalStorageOrigins VALUES('westcentralus',N'$(WcusBlob)'),('westus2',N'$(Wus2Blob)');
COMMIT;
PRINT 'INSTALLATION_PROFILE_SAVED; no ownership or application activation';
