-- Manual SSMS procedure preparation. No job data is included or loaded.
CREATE OR ALTER PROCEDURE dbo.SaveReviewedJob @RecordId nvarchar(120),@Payload nvarchar(max)
AS
BEGIN
 SET NOCOUNT ON; SET XACT_ABORT ON;
 IF ISJSON(@Payload)<>1 OR JSON_VALUE(@Payload,'$.job_id')<>@RecordId OR NULLIF(@RecordId,'') IS NULL
   THROW 50001,'A matching stable internal RecordId and valid JSON payload are required',1;
 IF JSON_VALUE(@Payload,'$.title') IS NULL OR JSON_VALUE(@Payload,'$.company') IS NULL OR JSON_VALUE(@Payload,'$.location') IS NULL OR JSON_VALUE(@Payload,'$.source_url') IS NULL OR JSON_VALUE(@Payload,'$.url') IS NULL
   THROW 50002,'Reviewed posting metadata is required',1;
 IF JSON_VALUE(@Payload,'$.required_months') IS NOT NULL AND (TRY_CONVERT(int,JSON_VALUE(@Payload,'$.required_months')) IS NULL OR TRY_CONVERT(int,JSON_VALUE(@Payload,'$.required_months'))<0)
   THROW 50003,'Minimum completed experience must be an explicit non-negative integer or null',1;
 IF EXISTS(SELECT 1 FROM OPENJSON(@Payload,'$.required_skills') WHERE type<>1 OR LEN(value)>120 OR LEN(LTRIM(RTRIM(value)))=0)
   THROW 50004,'Required skills must be non-empty recorded strings',1;
 BEGIN TRANSACTION;
 UPDATE dbo.Jobs WITH(UPDLOCK,SERIALIZABLE) SET EmployerJobId=JSON_VALUE(@Payload,'$.employer_job_id'),Title=JSON_VALUE(@Payload,'$.title'),Company=JSON_VALUE(@Payload,'$.company'),Location=JSON_VALUE(@Payload,'$.location'),SourceUrl=JSON_VALUE(@Payload,'$.source_url'),ApplicationUrl=JSON_VALUE(@Payload,'$.url'),PostingDate=TRY_CONVERT(date,JSON_VALUE(@Payload,'$.posting_date')),Payload=@Payload,UpdatedAt=SYSUTCDATETIME() WHERE JobId=@RecordId;
 IF @@ROWCOUNT=0 INSERT dbo.Jobs(JobId,EmployerJobId,Title,Company,Location,SourceUrl,ApplicationUrl,PostingDate,Payload) VALUES(@RecordId,JSON_VALUE(@Payload,'$.employer_job_id'),JSON_VALUE(@Payload,'$.title'),JSON_VALUE(@Payload,'$.company'),JSON_VALUE(@Payload,'$.location'),JSON_VALUE(@Payload,'$.source_url'),JSON_VALUE(@Payload,'$.url'),TRY_CONVERT(date,JSON_VALUE(@Payload,'$.posting_date')),@Payload);
 DELETE dbo.JobSkills WHERE JobId=@RecordId;
 INSERT dbo.JobSkills(JobId,Skill) SELECT @RecordId,value FROM OPENJSON(@Payload,'$.required_skills') GROUP BY value;
 COMMIT;
END;
