-- REUSABLE SSMS ENTRY SCRIPT: no job rows are embedded here.
-- Query -> SQLCMD Mode, then execute the WHOLE script (F5).
-- Local Python reads XLSM; SQL executes through YOUR EXISTING SSMS connection.
-- Change these settings when needed. Keep ToolsDir with the supplied reader files.
:setvar PythonExe "C:\Projects\emerald-rsjm\.venv\Scripts\python.exe"
:setvar ToolsDir "C:\Projects\emerald-rsjm\database\import"
:setvar Workbook "C:\Projects\emerald-rsjm\samples\jobs.xlsx"
:setvar StartDate "2026-11-21"
:setvar EndDate "2026-12-04"
:setvar DatabaseName "emerald-rsjm"
:setvar ExpectedServer "your-primary-server"
:setvar ServingRegion "westcentralus"
:on error exit
SET NOCOUNT ON;
IF @@TRANCOUNT<>0 THROW 50904,'Use a clean SSMS session.',1;
IF DB_NAME()<>N'$(DatabaseName)' THROW 50904,'Select emerald-rsjm.',1;
DROP TABLE IF EXISTS #WorkbookRunNonce;
CREATE TABLE #WorkbookRunNonce(Nonce uniqueidentifier NOT NULL);
INSERT #WorkbookRunNonce VALUES(NEWID());
GO
-- Fresh per-execution nonce prevents stale generated data being used if the reader fails.
:out "$(ToolsDir)\SSMS_Workbook_Run_Nonce.txt"
SELECT CONVERT(varchar(36),Nonce) AS CurrentRunNonce FROM #WorkbookRunNonce;
GO
:out stdout
!! call "$(PythonExe)" -B "$(ToolsDir)\prepare_ssms_workbook.py" --workbook "$(Workbook)" --start-date "$(StartDate)" --end-date "$(EndDate)" --nonce-file "$(ToolsDir)\SSMS_Workbook_Run_Nonce.txt" --output "$(ToolsDir)\SSMS_Workbook_Data.generated.sql"
:r "$(ToolsDir)\SSMS_Workbook_Data.generated.sql"
IF @workbookRunNonce IS NULL OR @workbookRunNonce<>(SELECT Nonce FROM #WorkbookRunNonce)
 THROW 50904,'Workbook reader did not prepare data for this run. No import is allowed.',1;

-- Emerald RSJM job refresh; generated from the exact workbook, not a live DB export.
-- Data is freshly read from the workbook by an offline local reader.
-- Window supplied by the loader: inclusive Toronto calendar dates.
-- Workbook date-only/naive Excel dates are local calendar dates, NOT UTC instants.
-- @expectedRows workbook records; @expectedEligible qualify. Existing rows: Active ONLY.
-- All workbook rows missing from dbo.Jobs are inserted; all other jobs inactive.
-- Reusable transaction: run in SSMS SQLCMD Mode.
-- Azure SQL cannot read a client D: drive. This SQL file contains NO workbook rows.
IF @startDate>@endDate THROW 50904,'Invalid date window.',1;
SET NOCOUNT ON;
SET XACT_ABORT ON;
SET LOCK_TIMEOUT 15000;
IF @@TRANCOUNT<>0 THROW 50904,'Open a clean SSMS query session without an existing transaction.',1;
IF DB_NAME()<>N'$(DatabaseName)' THROW 50904,'Select emerald-rsjm before executing.',1;
IF CONVERT(nvarchar(128),SERVERPROPERTY('ServerName')) NOT IN (N'$(ExpectedServer)',N'$(ExpectedServer).database.windows.net')
 THROW 50904,'Connect to the authoritative WCUS SQL server; this script does not fail over SQL.',1;
IF DATABASEPROPERTYEX(DB_NAME(),'Updateability')<>N'READ_WRITE'
 THROW 50904,'The target must be READ_WRITE. Do not run on the secondary.',1;
IF OBJECT_ID(N'dbo.Jobs',N'U') IS NULL OR COL_LENGTH('dbo.Jobs','JobDetails') IS NULL
 OR COL_LENGTH('dbo.Jobs','AnalyticsCountry') IS NULL OR COL_LENGTH('dbo.Jobs','SalaryMin') IS NULL
 THROW 50904,'Existing approved Jobs schema is required; no migration will be applied.',1;

IF LOWER(CONVERT(varchar(64),HASHBYTES('SHA2_256',@source),2))<>@payloadHash
 THROW 50904,'Embedded workbook payload checksum failed; reopen the original script.',1;
DROP TABLE IF EXISTS #JobRefreshSource;
DROP TABLE IF EXISTS #JobRefreshExisting;
SELECT * INTO #JobRefreshSource FROM OPENJSON(@source) WITH(
 JobId nvarchar(120) '$.id', EmployerJobId nvarchar(200) '$.employer_id',
 Title nvarchar(300) '$.title',Company nvarchar(300) '$.company',Location nvarchar(300) '$.location',
 SourceUrl nvarchar(2000) '$.source_url',ApplicationUrl nvarchar(2000) '$.application_url',
 PostingDate date '$.posting_date',Eligible bit '$.eligible',SalaryMin decimal(19,4) '$.salary_min',SalaryMax decimal(19,4) '$.salary_max',SalaryPeriod varchar(6) '$.salary_period',SalaryCurrency varchar(3) '$.salary_currency',JobDetails nvarchar(max) '$.details' AS JSON);
IF (SELECT COUNT(*) FROM #JobRefreshSource)<>@expectedRows
 OR (SELECT COUNT(*) FROM #JobRefreshSource WHERE Eligible=1)<>@expectedEligible
 OR EXISTS(SELECT JobId COLLATE DATABASE_DEFAULT FROM #JobRefreshSource GROUP BY JobId COLLATE DATABASE_DEFAULT HAVING COUNT(*)>1)
 OR EXISTS(SELECT 1 FROM #JobRefreshSource WHERE JobId IS NULL OR Eligible IS NULL OR ISJSON(JobDetails)<>1
 OR (Eligible=1 AND (PostingDate IS NULL OR PostingDate<@startDate OR PostingDate>@endDate)))
 THROW 50904,'Embedded source validation failed; nothing changed.',1;
IF EXISTS(SELECT 1 FROM #JobRefreshSource WHERE COALESCE(JSON_VALUE(JobDetails,'$.import_review.requirement_mapping_version'),N'')<>N'source-requirements-2026-12-07-v5')
 THROW 50904,'Wrong or old workbook reader. Point ToolsDir to the complete current package; no changes applied.',1;
DECLARE @inserted TABLE(JobId nvarchar(120) COLLATE DATABASE_DEFAULT PRIMARY KEY);
DECLARE @changed TABLE(JobId nvarchar(120) COLLATE DATABASE_DEFAULT PRIMARY KEY,OldActive bit,NewActive bit);
DECLARE @before varbinary(32),@after varbinary(32),@lock int,@columns nvarchar(max),@hashSql nvarchar(max);
-- Every physical existing column except Active participates in the preservation hash,
-- including JobDetails, salary/Analytics fields and UpdatedAt. Existing history untouched.
SELECT @columns=STRING_AGG(CAST(N'j.'+QUOTENAME(name) AS nvarchar(max)),N',') WITHIN GROUP(ORDER BY column_id)
FROM sys.columns WHERE object_id=OBJECT_ID(N'dbo.Jobs') AND name<>N'Active';
SET @hashSql=N'SELECT @h=HASHBYTES(''SHA2_256'',(SELECT '+@columns+N'
 FROM dbo.Jobs j JOIN #JobRefreshExisting e ON e.JobId=j.JobId ORDER BY j.JobId FOR JSON PATH,INCLUDE_NULL_VALUES));';
BEGIN TRY
 BEGIN TRANSACTION;
 EXEC @lock=sys.sp_getapplock @Resource=N'emerald-job-workbook-refresh',@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=0;
 IF @lock<0 THROW 50904,'Another job refresh is running; no changes committed.',1;
 IF NOT EXISTS(SELECT 1 FROM dbo.RecoveryControl WITH(UPDLOCK,HOLDLOCK)
               WHERE Id=1 AND ServingRegion='$(ServingRegion)' AND ServingEnabled=1)
  THROW 50904,'Expected region must remain the enabled serving owner.',1;
 SELECT JobId,Active INTO #JobRefreshExisting FROM dbo.Jobs WITH(TABLOCKX,HOLDLOCK);
 IF EXISTS(SELECT 1 FROM #JobRefreshSource s JOIN dbo.Jobs j ON j.JobId=s.JobId COLLATE DATABASE_DEFAULT
           WHERE CONVERT(varbinary(240),j.JobId)<>CONVERT(varbinary(240),s.JobId))
  THROW 50904,'Record ID differs only by case/collation/spacing; preserve it and review before importing.',1;
 EXEC sys.sp_executesql @hashSql,N'@h varbinary(32) OUTPUT',@h=@before OUTPUT;
 -- Evaluate the fields that will actually remain: routine imports cannot repair existing IDs.
 DROP TABLE IF EXISTS #UnscorableActivation;
 SELECT s.JobId,CASE WHEN j.JobId IS NULL THEN N'New workbook record has no usable scoring requirements; correct its source.' ELSE N'Existing record has no usable scoring requirements; use a separately reviewed missing-field repair.' END AS Reason
 INTO #UnscorableActivation
 FROM #JobRefreshSource s LEFT JOIN dbo.Jobs j ON j.JobId=s.JobId COLLATE DATABASE_DEFAULT
 CROSS APPLY(SELECT CASE WHEN j.JobId IS NULL THEN s.JobDetails ELSE j.JobDetails END AS Details) x
 WHERE s.Eligible=1 AND NOT (
  EXISTS(SELECT 1 FROM OPENJSON(x.Details,'$.required_skills') WHERE type=1 AND LEN(LTRIM(RTRIM(value)))>0)
  OR COALESCE(JSON_VALUE(x.Details,'$.required_months'),N'')=N'0'
  OR (COALESCE(TRY_CONVERT(int,JSON_VALUE(x.Details,'$.required_months')),-1)>0 AND COALESCE(JSON_VALUE(x.Details,'$.experience_rule.reviewed'),N'false')=N'true')
  OR COALESCE(JSON_VALUE(x.Details,'$.experience_requirements.reviewed'),N'false')=N'true'
  OR EXISTS(SELECT 1 FROM OPENJSON(x.Details,'$.education_rule.levels') WHERE type=1 AND LEN(value)>0)
  OR (JSON_QUERY(x.Details,'$.education_requirement') IS NOT NULL AND EXISTS(SELECT 1 FROM OPENJSON(x.Details,'$.education_requirement') WHERE type=1 AND LEN(value)>0))
  OR (JSON_VALUE(x.Details,'$.education_requirement') IS NOT NULL AND LEN(LTRIM(RTRIM(JSON_VALUE(x.Details,'$.education_requirement'))))>0));
 IF EXISTS(SELECT 1 FROM #UnscorableActivation)
 BEGIN
  SELECT JobId,Reason FROM #UnscorableActivation ORDER BY JobId;
  THROW 50904,'Import refused: selected activation records have no usable scoring requirements. Entire transaction rolled back.',1;
 END;

 INSERT dbo.Jobs(JobId,EmployerJobId,Title,Company,Location,SourceUrl,ApplicationUrl,PostingDate,Active,JobDetails,
                 SalaryMin,SalaryMax,SalaryPeriod,SalaryCurrency,AnalyticsCategoryId,AnalyticsCountry)
 OUTPUT inserted.JobId INTO @inserted
 SELECT s.JobId,s.EmployerJobId,s.Title,s.Company,s.Location,s.SourceUrl,s.ApplicationUrl,s.PostingDate,s.Eligible,s.JobDetails,
        s.SalaryMin,s.SalaryMax,s.SalaryPeriod,s.SalaryCurrency,NULL,NULL
 FROM #JobRefreshSource s
 WHERE NOT EXISTS(SELECT 1 FROM dbo.Jobs j WHERE j.JobId=s.JobId COLLATE DATABASE_DEFAULT);
 -- No other column is in this UPDATE. In particular UpdatedAt is preserved.
 UPDATE j SET Active=COALESCE(s.Eligible,CONVERT(bit,0))
 OUTPUT inserted.JobId,deleted.Active,inserted.Active INTO @changed
 FROM dbo.Jobs j LEFT JOIN #JobRefreshSource s ON s.JobId COLLATE DATABASE_DEFAULT=j.JobId
 WHERE j.Active<>COALESCE(s.Eligible,CONVERT(bit,0));
 EXEC sys.sp_executesql @hashSql,N'@h varbinary(32) OUTPUT',@h=@after OUTPUT;
 IF ISNULL(@before,0x)<>ISNULL(@after,0x)
  THROW 50904,'An existing field other than Active changed (possibly by a trigger); rolling back everything.',1;
 IF (SELECT COUNT(*) FROM dbo.Jobs)<>(SELECT COUNT(*) FROM #JobRefreshExisting)+(SELECT COUNT(*) FROM @inserted)
  OR EXISTS(SELECT 1 FROM #JobRefreshExisting e WHERE NOT EXISTS(SELECT 1 FROM dbo.Jobs j WHERE j.JobId=e.JobId))
  OR EXISTS(SELECT 1 FROM dbo.Jobs j LEFT JOIN #JobRefreshSource s ON s.JobId COLLATE DATABASE_DEFAULT=j.JobId
            WHERE j.Active<>COALESCE(s.Eligible,CONVERT(bit,0)))
  THROW 50904,'Row preservation or final active-set validation failed; rolling back everything.',1;
 COMMIT TRANSACTION;
 SELECT N'COMMITTED' AS Status,(SELECT COUNT(*) FROM #JobRefreshSource) AS WorkbookRecords,
        (SELECT COUNT(*) FROM @inserted) AS InsertedRecords,(SELECT COUNT(*) FROM @changed) AS ExistingStatusChanges,
        (SELECT COUNT(*) FROM dbo.Jobs) AS StoredRecords,
        (SELECT COUNT(*) FROM dbo.Jobs WHERE Active=1) AS ActiveRecords,
        (SELECT COUNT(*) FROM dbo.Jobs WHERE Active=0) AS InactiveRecords;
END TRY
BEGIN CATCH
 IF XACT_STATE()<>0 ROLLBACK TRANSACTION;
 THROW;
END CATCH;
