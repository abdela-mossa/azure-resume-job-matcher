-- Offline preparation. Owner applies after 001-010 with serving/worker gates closed.
-- Historical 001/003 intentionally retain Payload until this atomic upgrade.
SET XACT_ABORT ON;
BEGIN TRANSACTION;
DECLARE @lock int;
EXEC @lock=sp_getapplock @Resource='emerald-schema-migrations',@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=0;
IF @lock<0 THROW 50000,'Another migration is in progress',1;
IF EXISTS(SELECT 1 FROM dbo.SchemaVersions WHERE Version=11) BEGIN COMMIT; RETURN; END;
IF (SELECT COUNT(*) FROM dbo.SchemaVersions WHERE Version BETWEEN 1 AND 10)<>10
 THROW 50050,'Apply and verify prerequisites through 010',1;
IF COL_LENGTH('dbo.Jobs','Payload') IS NULL OR COL_LENGTH('dbo.Jobs','JobDetails') IS NOT NULL
 THROW 50050,'Unexpected Jobs JSON column state; preserve records and investigate',1;
IF COL_LENGTH('dbo.Jobs','SalaryMin') IS NOT NULL OR COL_LENGTH('dbo.Jobs','SalaryMax') IS NOT NULL
 OR COL_LENGTH('dbo.Jobs','SalaryPeriod') IS NOT NULL OR COL_LENGTH('dbo.Jobs','SalaryCurrency') IS NOT NULL
 THROW 50050,'Unexpected existing salary columns; preserve records and investigate',1;
-- Metadata-only rename: no JSON parsing, copying, rewriting, backfill or row activation.
-- Fresh installs retain the 001 JSON check; rename must account for its dependency.
DECLARE @jsonCheck sysname;
SELECT @jsonCheck=name FROM sys.check_constraints WHERE parent_object_id=OBJECT_ID('dbo.Jobs') AND definition LIKE '%isjson%Payload%';
IF @jsonCheck IS NOT NULL BEGIN
 DECLARE @dropJsonCheck nvarchar(max)=N'ALTER TABLE dbo.Jobs DROP CONSTRAINT '+QUOTENAME(@jsonCheck);
 EXEC sys.sp_executesql @dropJsonCheck;
END;
EXEC sys.sp_rename @objname=N'dbo.Jobs.Payload',@newname=N'JobDetails',@objtype=N'COLUMN';
EXEC(N'ALTER TABLE dbo.Jobs ADD CONSTRAINT CK_Jobs_JobDetailsJson CHECK(ISJSON(JobDetails)=1)');
ALTER TABLE dbo.Jobs ADD SalaryMin decimal(19,4) NULL,SalaryMax decimal(19,4) NULL,
 SalaryPeriod varchar(6) COLLATE Latin1_General_100_BIN2 NULL,
 SalaryCurrency varchar(3) COLLATE Latin1_General_100_BIN2 NULL;
-- Compile checks after column creation, in the SAME transaction.
EXEC(N'ALTER TABLE dbo.Jobs ADD
 CONSTRAINT CK_Jobs_SalaryMin CHECK(SalaryMin IS NULL OR SalaryMin>=0),
 CONSTRAINT CK_Jobs_SalaryMax CHECK(SalaryMax IS NULL OR SalaryMax>=0),
 CONSTRAINT CK_Jobs_SalaryRange CHECK(SalaryMax IS NULL OR (SalaryMin IS NOT NULL AND SalaryMax>=SalaryMin)),
 CONSTRAINT CK_Jobs_SalaryPeriod CHECK(SalaryPeriod IS NULL OR (DATALENGTH(SalaryPeriod)=6 AND SalaryPeriod IN (''hourly'',''annual''))),
 CONSTRAINT CK_Jobs_SalaryCurrency CHECK(SalaryCurrency IS NULL OR (DATALENGTH(SalaryCurrency)=3 AND SalaryCurrency LIKE ''[A-Z][A-Z][A-Z]''));');
-- Dynamic batch allows CREATE OR ALTER to be first while retaining atomic schema/procedure upgrade.
EXEC(N'CREATE OR ALTER PROCEDURE dbo.SaveReviewedJob
 @RecordId nvarchar(max),@JobDetails nvarchar(max),@Active bit=NULL,
 @RequirementsReviewed bit=0,@AvailabilityVerified bit=0,
 @SalaryProvided bit=0,@SalaryMin nvarchar(max)=NULL,@SalaryMax nvarchar(max)=NULL,
 @SalaryPeriod nvarchar(max)=NULL,@SalaryCurrency nvarchar(max)=NULL
AS
BEGIN
 SET NOCOUNT ON; SET XACT_ABORT ON;
 DECLARE @whitespace nvarchar(40)=NCHAR(9)+NCHAR(10)+NCHAR(11)+NCHAR(12)+NCHAR(13)+NCHAR(28)+NCHAR(29)+NCHAR(30)+NCHAR(31)+NCHAR(32)+NCHAR(133)+NCHAR(160)+NCHAR(5760)+NCHAR(8192)+NCHAR(8193)+NCHAR(8194)+NCHAR(8195)+NCHAR(8196)+NCHAR(8197)+NCHAR(8198)+NCHAR(8199)+NCHAR(8200)+NCHAR(8201)+NCHAR(8202)+NCHAR(8232)+NCHAR(8233)+NCHAR(8239)+NCHAR(8287)+NCHAR(12288);
 DECLARE @identityForBlankCheck nvarchar(max)=TRANSLATE(@RecordId,@whitespace,REPLICATE(N'' '',DATALENGTH(@whitespace)/2));
 -- Reject NULL explicitly: SQL three-valued comparisons must not bypass validation.
 IF @RecordId IS NULL OR DATALENGTH(@RecordId)>240
    OR NULLIF(LTRIM(RTRIM(@identityForBlankCheck)),N'''') IS NULL
    OR DATALENGTH(@RecordId)<>DATALENGTH(LTRIM(RTRIM(@RecordId)))
    OR CHARINDEX(CHAR(9),@RecordId)>0 OR CHARINDEX(CHAR(10),@RecordId)>0 OR CHARINDEX(CHAR(13),@RecordId)>0
    OR @JobDetails IS NULL OR ISJSON(@JobDetails)<>1 OR LEFT(LTRIM(@JobDetails),1)<>''{''
  THROW 50001,''Explicit internal RecordId and JSON object required'',1;
 DECLARE @payloadId nvarchar(max),@idType int,@idCount int;
 SELECT @idCount=COUNT(*),@payloadId=MAX(value),@idType=MAX(type)
 FROM OPENJSON(@JobDetails) WHERE [key] COLLATE Latin1_General_100_BIN2=N''job_id'';
 IF @idCount<>1 OR @idType<>1 OR @payloadId IS NULL
    OR NULLIF(LTRIM(RTRIM(@payloadId)),N'''') IS NULL
    OR DATALENGTH(@payloadId)<>DATALENGTH(@RecordId)
    OR @payloadId COLLATE Latin1_General_100_BIN2<>@RecordId COLLATE Latin1_General_100_BIN2
  THROW 50001,''Exactly one matching nonblank string job_id required'',1;
 -- Reject duplicate property names rather than relying on JSON_VALUE first-value behavior.
 IF EXISTS(SELECT [key] COLLATE Latin1_General_100_BIN2 FROM OPENJSON(@JobDetails)
           GROUP BY [key] COLLATE Latin1_General_100_BIN2 HAVING COUNT(*)>1)
  THROW 50001,''Duplicate posting properties are invalid'',1;
 IF EXISTS(SELECT 1 FROM (VALUES(N''title'',300),(N''company'',300),(N''location'',300),(N''source_url'',2000),(N''url'',2000)) v(k,maximum)
   OUTER APPLY(SELECT value,type FROM OPENJSON(@JobDetails) WHERE [key] COLLATE Latin1_General_100_BIN2=v.k COLLATE Latin1_General_100_BIN2) j
   WHERE j.type IS NULL OR j.type<>1 OR NULLIF(LTRIM(RTRIM(j.value)),N'''') IS NULL OR DATALENGTH(j.value)>v.maximum*2)
  THROW 50002,''Reviewed posting metadata is required and must fit its columns'',1;
 IF (JSON_VALUE(@JobDetails,''$.source_url'') NOT LIKE ''https://%'' AND JSON_VALUE(@JobDetails,''$.source_url'') NOT LIKE ''http://%'')
    OR (JSON_VALUE(@JobDetails,''$.url'') NOT LIKE ''https://%'' AND JSON_VALUE(@JobDetails,''$.url'') NOT LIKE ''http://%'')
  THROW 50002,''Recorded HTTP(S) posting links required'',1;
 -- Employer Job ID is optional and may be NULL; it is never the internal identity.
 IF EXISTS(SELECT 1 FROM OPENJSON(@JobDetails) WHERE [key]=''employer_job_id'' AND (type NOT IN (0,1) OR DATALENGTH(value)>400))
  THROW 50002,''Optional employer ID must fit its column'',1;
 IF EXISTS(SELECT 1 FROM OPENJSON(@JobDetails) WHERE [key]=''posting_date'' AND
      (type NOT IN (0,1) OR (type=1 AND (NULLIF(LTRIM(RTRIM(value)),N'''') IS NULL OR TRY_CONVERT(date,value,23) IS NULL))))
  THROW 50002,''Recorded posting date must be a valid date or null'',1;
 IF EXISTS(SELECT 1 FROM OPENJSON(@JobDetails) WHERE [key]=''required_months'' AND
      (type NOT IN (0,2) OR (type=2 AND (TRY_CONVERT(int,value) IS NULL OR TRY_CONVERT(int,value)<0))))
  THROW 50003,''Explicit non-negative integer required months or null required'',1;
 IF EXISTS(SELECT 1 FROM OPENJSON(@JobDetails) WHERE [key] IN (''required_skills'',''preferred_skills'') AND type NOT IN (0,4))
  THROW 50004,''Skills must be recorded arrays or null'',1;
 IF EXISTS(SELECT 1 FROM OPENJSON(JSON_QUERY(@JobDetails,''$.required_skills'')) WHERE type<>1 OR DATALENGTH(value)>240 OR NULLIF(LTRIM(RTRIM(value)),N'''') IS NULL)
    OR EXISTS(SELECT 1 FROM OPENJSON(JSON_QUERY(@JobDetails,''$.preferred_skills'')) WHERE type<>1 OR DATALENGTH(value)>240 OR NULLIF(LTRIM(RTRIM(value)),N'''') IS NULL)
  THROW 50004,''Skills must be non-empty recorded strings'',1;
 IF EXISTS(SELECT 1 FROM OPENJSON(@JobDetails) WHERE [key]=''education_requirement'' AND type NOT IN (0,1,4))
  THROW 50004,''Recorded education must be a qualification, alternatives or null'',1;
 IF EXISTS(SELECT 1 FROM OPENJSON(JSON_QUERY(@JobDetails,''$.education_requirement'')) WHERE type<>1 OR NULLIF(LTRIM(RTRIM(value)),N'''') IS NULL)
    OR (JSON_VALUE(@JobDetails,''$.education_requirement'') IS NOT NULL AND NULLIF(LTRIM(RTRIM(JSON_VALUE(@JobDetails,''$.education_requirement''))),N'''') IS NULL)
  THROW 50004,''Empty or complex education alternatives require review'',1;
 -- Mirror the reviewed per-job rule structure; missing/draft rules remain unknown.
 IF EXISTS(SELECT 1 FROM OPENJSON(@JobDetails) WHERE [key]=''experience_rule'' AND type NOT IN (0,5))
  THROW 50004,''Experience rule must be an object or null'',1;
 IF JSON_VALUE(@JobDetails,''$.experience_rule.reviewed'')=''true''
 BEGIN
  IF NOT EXISTS(SELECT 1 FROM OPENJSON(@JobDetails,''$.experience_rule'') WHERE [key]=''reviewed'' AND type=3)
     OR JSON_VALUE(@JobDetails,''$.required_months'') IS NULL
     OR NOT EXISTS(SELECT 1 FROM OPENJSON(@JobDetails,''$.experience_rule'') WHERE [key]=''accepted_title_phrases'' AND type=4)
     OR NOT EXISTS(SELECT 1 FROM OPENJSON(@JobDetails,''$.experience_rule'') WHERE [key]=''duty_rules'' AND type=4)
   THROW 50004,''Reviewed experience needs explicit months, title array and duty array'',1;
  IF (SELECT COUNT(*) FROM OPENJSON(@JobDetails,''$.experience_rule.accepted_title_phrases''))>64
     OR (SELECT COUNT(*) FROM OPENJSON(@JobDetails,''$.experience_rule.duty_rules''))>64
     OR EXISTS(SELECT 1 FROM OPENJSON(@JobDetails,''$.experience_rule.accepted_title_phrases'') WHERE type<>1 OR DATALENGTH(value)>400 OR NULLIF(LTRIM(RTRIM(value)),N'''') IS NULL)
     OR EXISTS(SELECT 1 FROM OPENJSON(@JobDetails,''$.experience_rule.duty_rules'') WHERE type<>5)
   THROW 50004,''Invalid reviewed title or duty entries'',1;
  IF EXISTS(SELECT 1 FROM OPENJSON(@JobDetails,''$.experience_rule.duty_rules'') d
      WHERE NULLIF(LTRIM(RTRIM(JSON_VALUE(d.value,''$.phrase''))),N'''') IS NULL
       OR DATALENGTH(JSON_VALUE(d.value,''$.phrase''))>400
       OR NOT EXISTS(SELECT 1 FROM OPENJSON(d.value) WHERE [key]=''phrase'' AND type=1)
       OR NOT EXISTS(SELECT 1 FROM OPENJSON(d.value) WHERE [key]=''context_all'' AND type=4)
       OR (SELECT COUNT(*) FROM OPENJSON(d.value,''$.context_all''))>16)
     OR EXISTS(SELECT 1 FROM OPENJSON(@JobDetails,''$.experience_rule.duty_rules'') d
       CROSS APPLY OPENJSON(d.value,''$.context_all'') c
       WHERE c.type<>1 OR DATALENGTH(c.value)>400 OR NULLIF(LTRIM(RTRIM(c.value)),N'''') IS NULL)
   THROW 50004,''Each duty needs a phrase and explicit bounded context array'',1;
  IF TRY_CONVERT(int,JSON_VALUE(@JobDetails,''$.required_months''))>0
     AND NOT EXISTS(SELECT 1 FROM OPENJSON(@JobDetails,''$.experience_rule.accepted_title_phrases''))
     AND NOT EXISTS(SELECT 1 FROM OPENJSON(@JobDetails,''$.experience_rule.duty_rules''))
   THROW 50004,''Positive reviewed experience requires title or duty evidence'',1;
 END;
 -- Salary is optional presentation metadata, never an activation/scoring requirement.
 -- Wide text parameters prevent silent decimal/length rounding before validation.
 IF ISNULL(@SalaryProvided,0)=0 AND (@SalaryMin IS NOT NULL OR @SalaryMax IS NOT NULL OR @SalaryPeriod IS NOT NULL OR @SalaryCurrency IS NOT NULL)
  THROW 50051,''Explicit SalaryProvided required to change or clear salary'',1;
 SET @SalaryMin=NULLIF(LTRIM(RTRIM(@SalaryMin)),N'''');
 SET @SalaryMax=NULLIF(LTRIM(RTRIM(@SalaryMax)),N'''');
 SET @SalaryPeriod=NULLIF(LOWER(LTRIM(RTRIM(@SalaryPeriod))),N'''');
 SET @SalaryCurrency=NULLIF(UPPER(LTRIM(RTRIM(@SalaryCurrency))),N'''');
 IF EXISTS(SELECT 1 FROM (VALUES(@SalaryMin),(@SalaryMax)) v(amount) WHERE amount IS NOT NULL AND
   (DATALENGTH(amount)>128 OR amount COLLATE Latin1_General_100_BIN2 LIKE N''%[^0-9.]%''
    OR TRY_CONVERT(decimal(19,4),amount) IS NULL
    OR (CHARINDEX(N''.'',amount)>0 AND REPLACE(SUBSTRING(amount,CHARINDEX(N''.'',amount)+5,64),N''0'',N'''')<>N'''')))
  THROW 50052,''Non-negative salary must fit decimal(19,4) without rounding'',1;
 DECLARE @amountMin decimal(19,4)=TRY_CONVERT(decimal(19,4),@SalaryMin),@amountMax decimal(19,4)=TRY_CONVERT(decimal(19,4),@SalaryMax);
 IF @amountMax IS NOT NULL AND (@amountMin IS NULL OR @amountMax<@amountMin)
  THROW 50053,''A single amount belongs in SalaryMin; range maximum must be >= minimum'',1;
 IF @SalaryPeriod IS NOT NULL AND (DATALENGTH(@SalaryPeriod)<>12 OR @SalaryPeriod COLLATE Latin1_General_100_BIN2 NOT IN (N''hourly'',N''annual''))
  THROW 50054,''Salary period must be hourly, annual or null'',1;
 IF @SalaryCurrency IS NOT NULL AND (DATALENGTH(@SalaryCurrency)<>6 OR @SalaryCurrency COLLATE Latin1_General_100_BIN2 NOT LIKE N''[A-Z][A-Z][A-Z]'')
  THROW 50055,''Use only a recorded three-letter currency code or null'',1;
 BEGIN TRANSACTION;
 DECLARE @existing bit,@effective bit;
 SELECT @existing=Active FROM dbo.Jobs WITH(UPDLOCK,HOLDLOCK) WHERE JobId=@RecordId;
 -- A case-insensitive PK match must not silently change the stable internal spelling.
 IF EXISTS(SELECT 1 FROM dbo.Jobs WHERE JobId=@RecordId AND
     (JobId COLLATE Latin1_General_100_BIN2<>@RecordId COLLATE Latin1_General_100_BIN2 OR DATALENGTH(JobId)<>DATALENGTH(@RecordId)))
 BEGIN ROLLBACK; THROW 50001,''Existing internal identity differs in exact spelling'',1; END;
 SET @effective=COALESCE(@Active,@existing,0);
 IF @effective=1
 BEGIN
  IF ISNULL(@RequirementsReviewed,0)<>1 OR ISNULL(@AvailabilityVerified,0)<>1
  BEGIN ROLLBACK; THROW 50005,''Active posting requires explicit requirements and current-availability review'',1; END;
  -- Explicit NULL preserves unknown requirements. Never invent values or flatten complex ones.
  IF (SELECT COUNT(*) FROM OPENJSON(@JobDetails) WHERE [key] COLLATE Latin1_General_100_BIN2
      IN (N''required_skills'',N''preferred_skills'',N''required_months'',N''education_requirement''))<>4
  BEGIN ROLLBACK; THROW 50005,''Review all four requirement fields; use explicit null for unknown values'',1; END;
 END;
 UPDATE dbo.Jobs SET EmployerJobId=JSON_VALUE(@JobDetails,''$.employer_job_id''),Title=JSON_VALUE(@JobDetails,''$.title''),Company=JSON_VALUE(@JobDetails,''$.company''),Location=JSON_VALUE(@JobDetails,''$.location''),SourceUrl=JSON_VALUE(@JobDetails,''$.source_url''),ApplicationUrl=JSON_VALUE(@JobDetails,''$.url''),PostingDate=TRY_CONVERT(date,JSON_VALUE(@JobDetails,''$.posting_date''),23),Active=@effective,JobDetails=@JobDetails,
  SalaryMin=CASE WHEN @SalaryProvided=1 THEN @amountMin ELSE SalaryMin END,
  SalaryMax=CASE WHEN @SalaryProvided=1 THEN @amountMax ELSE SalaryMax END,
  SalaryPeriod=CASE WHEN @SalaryProvided=1 THEN CONVERT(varchar(6),@SalaryPeriod) ELSE SalaryPeriod END,
  SalaryCurrency=CASE WHEN @SalaryProvided=1 THEN CONVERT(varchar(3),@SalaryCurrency) ELSE SalaryCurrency END,UpdatedAt=SYSUTCDATETIME() WHERE JobId=@RecordId;
 IF @@ROWCOUNT=0 INSERT dbo.Jobs(JobId,EmployerJobId,Title,Company,Location,SourceUrl,ApplicationUrl,PostingDate,Active,JobDetails,SalaryMin,SalaryMax,SalaryPeriod,SalaryCurrency) VALUES(@RecordId,JSON_VALUE(@JobDetails,''$.employer_job_id''),JSON_VALUE(@JobDetails,''$.title''),JSON_VALUE(@JobDetails,''$.company''),JSON_VALUE(@JobDetails,''$.location''),JSON_VALUE(@JobDetails,''$.source_url''),JSON_VALUE(@JobDetails,''$.url''),TRY_CONVERT(date,JSON_VALUE(@JobDetails,''$.posting_date''),23),@effective,@JobDetails,@amountMin,@amountMax,CONVERT(varchar(6),@SalaryPeriod),CONVERT(varchar(3),@SalaryCurrency));
 DELETE dbo.JobSkills WHERE JobId=@RecordId;
 INSERT dbo.JobSkills(JobId,Skill) SELECT @RecordId,value FROM OPENJSON(JSON_QUERY(@JobDetails,''$.required_skills'')) GROUP BY value;
 COMMIT;
END;');
INSERT dbo.SchemaVersions(Version) VALUES(11);
COMMIT;
