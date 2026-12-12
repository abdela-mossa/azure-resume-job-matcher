-- SSMS procedure preparation, also reapply before migration 009 on an existing database.
-- No records are supplied. This procedure never infers requirements or availability.
CREATE OR ALTER PROCEDURE dbo.SaveReviewedJob
 @RecordId nvarchar(max),@Payload nvarchar(max),@Active bit=NULL,
 @RequirementsReviewed bit=0,@AvailabilityVerified bit=0
AS
BEGIN
 SET NOCOUNT ON; SET XACT_ABORT ON;
 DECLARE @whitespace nvarchar(40)=NCHAR(9)+NCHAR(10)+NCHAR(11)+NCHAR(12)+NCHAR(13)+NCHAR(28)+NCHAR(29)+NCHAR(30)+NCHAR(31)+NCHAR(32)+NCHAR(133)+NCHAR(160)+NCHAR(5760)+NCHAR(8192)+NCHAR(8193)+NCHAR(8194)+NCHAR(8195)+NCHAR(8196)+NCHAR(8197)+NCHAR(8198)+NCHAR(8199)+NCHAR(8200)+NCHAR(8201)+NCHAR(8202)+NCHAR(8232)+NCHAR(8233)+NCHAR(8239)+NCHAR(8287)+NCHAR(12288);
 DECLARE @identityForBlankCheck nvarchar(max)=TRANSLATE(@RecordId,@whitespace,REPLICATE(N' ',DATALENGTH(@whitespace)/2));
 -- Reject NULL explicitly: SQL three-valued comparisons must not bypass validation.
 IF @RecordId IS NULL OR DATALENGTH(@RecordId)>240
    OR NULLIF(LTRIM(RTRIM(@identityForBlankCheck)),N'') IS NULL
    OR DATALENGTH(@RecordId)<>DATALENGTH(LTRIM(RTRIM(@RecordId)))
    OR CHARINDEX(CHAR(9),@RecordId)>0 OR CHARINDEX(CHAR(10),@RecordId)>0 OR CHARINDEX(CHAR(13),@RecordId)>0
    OR @Payload IS NULL OR ISJSON(@Payload)<>1 OR LEFT(LTRIM(@Payload),1)<>'{'
  THROW 50001,'Explicit internal RecordId and JSON object required',1;
 DECLARE @payloadId nvarchar(max),@idType int,@idCount int;
 SELECT @idCount=COUNT(*),@payloadId=MAX(value),@idType=MAX(type)
 FROM OPENJSON(@Payload) WHERE [key] COLLATE Latin1_General_100_BIN2=N'job_id';
 IF @idCount<>1 OR @idType<>1 OR @payloadId IS NULL
    OR NULLIF(LTRIM(RTRIM(@payloadId)),N'') IS NULL
    OR DATALENGTH(@payloadId)<>DATALENGTH(@RecordId)
    OR @payloadId COLLATE Latin1_General_100_BIN2<>@RecordId COLLATE Latin1_General_100_BIN2
  THROW 50001,'Exactly one matching nonblank string job_id required',1;
 -- Reject duplicate property names rather than relying on JSON_VALUE first-value behavior.
 IF EXISTS(SELECT [key] COLLATE Latin1_General_100_BIN2 FROM OPENJSON(@Payload)
           GROUP BY [key] COLLATE Latin1_General_100_BIN2 HAVING COUNT(*)>1)
  THROW 50001,'Duplicate posting properties are invalid',1;
 IF EXISTS(SELECT 1 FROM (VALUES(N'title',300),(N'company',300),(N'location',300),(N'source_url',2000),(N'url',2000)) v(k,maximum)
   OUTER APPLY(SELECT value,type FROM OPENJSON(@Payload) WHERE [key] COLLATE Latin1_General_100_BIN2=v.k COLLATE Latin1_General_100_BIN2) j
   WHERE j.type IS NULL OR j.type<>1 OR NULLIF(LTRIM(RTRIM(j.value)),N'') IS NULL OR DATALENGTH(j.value)>v.maximum*2)
  THROW 50002,'Reviewed posting metadata is required and must fit its columns',1;
 IF (JSON_VALUE(@Payload,'$.source_url') NOT LIKE 'https://%' AND JSON_VALUE(@Payload,'$.source_url') NOT LIKE 'http://%')
    OR (JSON_VALUE(@Payload,'$.url') NOT LIKE 'https://%' AND JSON_VALUE(@Payload,'$.url') NOT LIKE 'http://%')
  THROW 50002,'Recorded HTTP(S) posting links required',1;
 -- Employer Job ID is optional and may be NULL; it is never the internal identity.
 IF EXISTS(SELECT 1 FROM OPENJSON(@Payload) WHERE [key]='employer_job_id' AND (type NOT IN (0,1) OR DATALENGTH(value)>400))
  THROW 50002,'Optional employer ID must fit its column',1;
 IF EXISTS(SELECT 1 FROM OPENJSON(@Payload) WHERE [key]='posting_date' AND
      (type NOT IN (0,1) OR (type=1 AND (NULLIF(LTRIM(RTRIM(value)),N'') IS NULL OR TRY_CONVERT(date,value,23) IS NULL))))
  THROW 50002,'Recorded posting date must be a valid date or null',1;
 IF EXISTS(SELECT 1 FROM OPENJSON(@Payload) WHERE [key]='required_months' AND
      (type NOT IN (0,2) OR (type=2 AND (TRY_CONVERT(int,value) IS NULL OR TRY_CONVERT(int,value)<0))))
  THROW 50003,'Explicit non-negative integer required months or null required',1;
 IF EXISTS(SELECT 1 FROM OPENJSON(@Payload) WHERE [key] IN ('required_skills','preferred_skills') AND type NOT IN (0,4))
  THROW 50004,'Skills must be recorded arrays or null',1;
 IF EXISTS(SELECT 1 FROM OPENJSON(JSON_QUERY(@Payload,'$.required_skills')) WHERE type<>1 OR DATALENGTH(value)>240 OR NULLIF(LTRIM(RTRIM(value)),N'') IS NULL)
    OR EXISTS(SELECT 1 FROM OPENJSON(JSON_QUERY(@Payload,'$.preferred_skills')) WHERE type<>1 OR DATALENGTH(value)>240 OR NULLIF(LTRIM(RTRIM(value)),N'') IS NULL)
  THROW 50004,'Skills must be non-empty recorded strings',1;
 IF EXISTS(SELECT 1 FROM OPENJSON(@Payload) WHERE [key]='education_requirement' AND type NOT IN (0,1,4))
  THROW 50004,'Recorded education must be a qualification, alternatives or null',1;
 IF EXISTS(SELECT 1 FROM OPENJSON(JSON_QUERY(@Payload,'$.education_requirement')) WHERE type<>1 OR NULLIF(LTRIM(RTRIM(value)),N'') IS NULL)
    OR (JSON_VALUE(@Payload,'$.education_requirement') IS NOT NULL AND NULLIF(LTRIM(RTRIM(JSON_VALUE(@Payload,'$.education_requirement'))),N'') IS NULL)
  THROW 50004,'Empty or complex education alternatives require review',1;
 -- Mirror the reviewed per-job rule structure; missing/draft rules remain unknown.
 IF EXISTS(SELECT 1 FROM OPENJSON(@Payload) WHERE [key]='experience_rule' AND type NOT IN (0,5))
  THROW 50004,'Experience rule must be an object or null',1;
 IF JSON_VALUE(@Payload,'$.experience_rule.reviewed')='true'
 BEGIN
  IF NOT EXISTS(SELECT 1 FROM OPENJSON(@Payload,'$.experience_rule') WHERE [key]='reviewed' AND type=3)
     OR JSON_VALUE(@Payload,'$.required_months') IS NULL
     OR NOT EXISTS(SELECT 1 FROM OPENJSON(@Payload,'$.experience_rule') WHERE [key]='accepted_title_phrases' AND type=4)
     OR NOT EXISTS(SELECT 1 FROM OPENJSON(@Payload,'$.experience_rule') WHERE [key]='duty_rules' AND type=4)
   THROW 50004,'Reviewed experience needs explicit months, title array and duty array',1;
  IF (SELECT COUNT(*) FROM OPENJSON(@Payload,'$.experience_rule.accepted_title_phrases'))>64
     OR (SELECT COUNT(*) FROM OPENJSON(@Payload,'$.experience_rule.duty_rules'))>64
     OR EXISTS(SELECT 1 FROM OPENJSON(@Payload,'$.experience_rule.accepted_title_phrases') WHERE type<>1 OR DATALENGTH(value)>400 OR NULLIF(LTRIM(RTRIM(value)),N'') IS NULL)
     OR EXISTS(SELECT 1 FROM OPENJSON(@Payload,'$.experience_rule.duty_rules') WHERE type<>5)
   THROW 50004,'Invalid reviewed title or duty entries',1;
  IF EXISTS(SELECT 1 FROM OPENJSON(@Payload,'$.experience_rule.duty_rules') d
      WHERE NULLIF(LTRIM(RTRIM(JSON_VALUE(d.value,'$.phrase'))),N'') IS NULL
       OR DATALENGTH(JSON_VALUE(d.value,'$.phrase'))>400
       OR NOT EXISTS(SELECT 1 FROM OPENJSON(d.value) WHERE [key]='phrase' AND type=1)
       OR NOT EXISTS(SELECT 1 FROM OPENJSON(d.value) WHERE [key]='context_all' AND type=4)
       OR (SELECT COUNT(*) FROM OPENJSON(d.value,'$.context_all'))>16)
     OR EXISTS(SELECT 1 FROM OPENJSON(@Payload,'$.experience_rule.duty_rules') d
       CROSS APPLY OPENJSON(d.value,'$.context_all') c
       WHERE c.type<>1 OR DATALENGTH(c.value)>400 OR NULLIF(LTRIM(RTRIM(c.value)),N'') IS NULL)
   THROW 50004,'Each duty needs a phrase and explicit bounded context array',1;
  IF TRY_CONVERT(int,JSON_VALUE(@Payload,'$.required_months'))>0
     AND NOT EXISTS(SELECT 1 FROM OPENJSON(@Payload,'$.experience_rule.accepted_title_phrases'))
     AND NOT EXISTS(SELECT 1 FROM OPENJSON(@Payload,'$.experience_rule.duty_rules'))
   THROW 50004,'Positive reviewed experience requires title or duty evidence',1;
 END;
 BEGIN TRANSACTION;
 DECLARE @existing bit,@effective bit;
 SELECT @existing=Active FROM dbo.Jobs WITH(UPDLOCK,HOLDLOCK) WHERE JobId=@RecordId;
 -- A case-insensitive PK match must not silently change the stable internal spelling.
 IF EXISTS(SELECT 1 FROM dbo.Jobs WHERE JobId=@RecordId AND
     (JobId COLLATE Latin1_General_100_BIN2<>@RecordId COLLATE Latin1_General_100_BIN2 OR DATALENGTH(JobId)<>DATALENGTH(@RecordId)))
 BEGIN ROLLBACK; THROW 50001,'Existing internal identity differs in exact spelling',1; END;
 SET @effective=COALESCE(@Active,@existing,0);
 IF @effective=1
 BEGIN
  IF ISNULL(@RequirementsReviewed,0)<>1 OR ISNULL(@AvailabilityVerified,0)<>1
  BEGIN ROLLBACK; THROW 50005,'Active posting requires explicit requirements and current-availability review',1; END;
  -- Explicit NULL preserves unknown requirements. Never invent values or flatten complex ones.
  IF (SELECT COUNT(*) FROM OPENJSON(@Payload) WHERE [key] COLLATE Latin1_General_100_BIN2
      IN (N'required_skills',N'preferred_skills',N'required_months',N'education_requirement'))<>4
  BEGIN ROLLBACK; THROW 50005,'Review all four requirement fields; use explicit null for unknown values',1; END;
 END;
 UPDATE dbo.Jobs SET EmployerJobId=JSON_VALUE(@Payload,'$.employer_job_id'),Title=JSON_VALUE(@Payload,'$.title'),Company=JSON_VALUE(@Payload,'$.company'),Location=JSON_VALUE(@Payload,'$.location'),SourceUrl=JSON_VALUE(@Payload,'$.source_url'),ApplicationUrl=JSON_VALUE(@Payload,'$.url'),PostingDate=TRY_CONVERT(date,JSON_VALUE(@Payload,'$.posting_date'),23),Active=@effective,Payload=@Payload,UpdatedAt=SYSUTCDATETIME() WHERE JobId=@RecordId;
 IF @@ROWCOUNT=0 INSERT dbo.Jobs(JobId,EmployerJobId,Title,Company,Location,SourceUrl,ApplicationUrl,PostingDate,Active,Payload) VALUES(@RecordId,JSON_VALUE(@Payload,'$.employer_job_id'),JSON_VALUE(@Payload,'$.title'),JSON_VALUE(@Payload,'$.company'),JSON_VALUE(@Payload,'$.location'),JSON_VALUE(@Payload,'$.source_url'),JSON_VALUE(@Payload,'$.url'),TRY_CONVERT(date,JSON_VALUE(@Payload,'$.posting_date'),23),@effective,@Payload);
 DELETE dbo.JobSkills WHERE JobId=@RecordId;
 INSERT dbo.JobSkills(JobId,Skill) SELECT @RecordId,value FROM OPENJSON(JSON_QUERY(@Payload,'$.required_skills')) GROUP BY value;
 COMMIT;
END;
GO
-- Records actual reapplication time, not a fabricated historical execution date.
IF NOT EXISTS(SELECT 1 FROM dbo.SchemaVersions WHERE Version=3)
 INSERT dbo.SchemaVersions(Version) VALUES(3);
