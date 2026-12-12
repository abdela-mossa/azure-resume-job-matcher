-- Azure SQL S0. Apply manually to the writable failover-group listener, never on import/startup.
SET XACT_ABORT ON;
BEGIN TRANSACTION;
DECLARE @lock int;
EXEC @lock=sp_getapplock @Resource='emerald-schema-migrations',@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=0;
IF @lock<0 THROW 50000,'Another migration is in progress',1;
IF OBJECT_ID('dbo.SchemaVersions') IS NULL CREATE TABLE dbo.SchemaVersions(Version int NOT NULL PRIMARY KEY,AppliedAt datetime2 NOT NULL DEFAULT SYSUTCDATETIME());
IF EXISTS(SELECT 1 FROM dbo.SchemaVersions WHERE Version=1) BEGIN COMMIT; RETURN; END;
CREATE TABLE dbo.Jobs(
 JobId nvarchar(120) NOT NULL PRIMARY KEY, EmployerJobId nvarchar(200) NULL,
 Title nvarchar(300) NOT NULL, Company nvarchar(300) NOT NULL, Location nvarchar(300) NOT NULL,
 SourceUrl nvarchar(2000) NOT NULL, ApplicationUrl nvarchar(2000) NOT NULL,
 PostingDate date NULL, Active bit NOT NULL DEFAULT 0, Payload nvarchar(max) NOT NULL CHECK(ISJSON(Payload)=1),
 UpdatedAt datetime2 NOT NULL DEFAULT SYSUTCDATETIME());
CREATE TABLE dbo.JobSkills(JobId nvarchar(120) NOT NULL REFERENCES dbo.Jobs(JobId),Skill nvarchar(120) NOT NULL,PRIMARY KEY(JobId,Skill));
CREATE INDEX IX_Jobs_Active ON dbo.Jobs(Active,PostingDate);
CREATE TABLE dbo.Sessions(SessionHash char(64) NOT NULL PRIMARY KEY,CsrfToken varchar(128) NOT NULL,
 CreatedAt datetime2 NOT NULL,ExpiresAt datetime2 NOT NULL,CHECK(ExpiresAt>CreatedAt));
CREATE INDEX IX_Sessions_Expiry ON dbo.Sessions(ExpiresAt);
CREATE TABLE dbo.SupportRequests(
 RequestId uniqueidentifier NOT NULL PRIMARY KEY,SessionHash char(64) NOT NULL REFERENCES dbo.Sessions(SessionHash),
 IdempotencyKey varchar(100) NOT NULL,RequestHash char(64) NOT NULL,Category varchar(30) NOT NULL CHECK(Category IN ('general','upload','results','technical','privacy','feedback','other')),
 Email nvarchar(254) NOT NULL,Subject nvarchar(160) NOT NULL,Message nvarchar(2000) NOT NULL,
 Name nvarchar(120) NULL,ErrorReference nvarchar(120) NULL,CreatedAt datetime2 NOT NULL,
 ClosedAt datetime2 NULL,State varchar(30) NOT NULL DEFAULT 'New' CHECK(State IN ('New','In Progress','Waiting for User','Resolved','Closed')),
 BoardItemId int NULL, UNIQUE(SessionHash,IdempotencyKey));
CREATE TABLE dbo.Uploads(
 UploadId uniqueidentifier NOT NULL PRIMARY KEY,SessionHash char(64) NOT NULL REFERENCES dbo.Sessions(SessionHash),
 SupportId uniqueidentifier NULL REFERENCES dbo.SupportRequests(RequestId),Kind varchar(10) NOT NULL CHECK(Kind IN ('resume','support')),
 ContainerRole varchar(12) NOT NULL DEFAULT 'quarantine' CHECK(ContainerRole IN ('quarantine','released')),IsReleaseCopy bit NOT NULL DEFAULT 0,
 BlobUri nvarchar(2000) NOT NULL,BlobName varchar(200) NOT NULL,ETag varchar(200) NOT NULL,ContentHash char(64) NOT NULL,ContentBytes int NOT NULL CHECK(ContentBytes BETWEEN 1 AND 5242880),
 ReleasedETag varchar(200) NULL,ReleasedUri nvarchar(2000) NULL,
 Extension varchar(8) NOT NULL,ScanState varchar(20) NOT NULL DEFAULT 'Pending' CHECK(ScanState IN ('Pending','Clean','Blocked','TimedOut')),
 State varchar(20) NOT NULL DEFAULT 'waiting' CHECK(State IN ('waiting','queued','processing','completed','failed','timed-out','expired')),
 CreatedAt datetime2 NOT NULL,ScanDeadline datetime2 NOT NULL,ExpiresAt datetime2 NULL,
 ResultsState varchar(12) NULL CHECK(ResultsState IN ('ready','empty','no-jobs')),
 LeaseUntil datetime2 NULL,LeaseToken uniqueidentifier NULL,Attempts int NOT NULL DEFAULT 0 CHECK(Attempts>=0),ErrorReference varchar(36) NULL,
 UNIQUE(BlobUri,ETag),CHECK(ScanDeadline>CreatedAt),CHECK((Kind='support' AND ExpiresAt IS NULL) OR (Kind='resume' AND ExpiresAt>CreatedAt)));
CREATE INDEX IX_Uploads_Expiry ON dbo.Uploads(ExpiresAt,State);
CREATE INDEX IX_Uploads_Scan ON dbo.Uploads(ScanState,ScanDeadline);
CREATE INDEX IX_Uploads_Owner ON dbo.Uploads(SessionHash,CreatedAt DESC);
CREATE TABLE dbo.ScanEvents(EventId nvarchar(200) NOT NULL PRIMARY KEY,UploadId uniqueidentifier NOT NULL REFERENCES dbo.Uploads(UploadId),ReceivedAt datetime2 NOT NULL DEFAULT SYSUTCDATETIME());
CREATE TABLE dbo.Profiles(UploadId uniqueidentifier NOT NULL PRIMARY KEY REFERENCES dbo.Uploads(UploadId),Payload nvarchar(max) NOT NULL CHECK(ISJSON(Payload)=1));
CREATE TABLE dbo.Results(UploadId uniqueidentifier NOT NULL REFERENCES dbo.Uploads(UploadId),JobId nvarchar(120) NOT NULL REFERENCES dbo.Jobs(JobId),Rank int NOT NULL CHECK(Rank BETWEEN 1 AND 5),Payload nvarchar(max) NOT NULL CHECK(ISJSON(Payload)=1),PRIMARY KEY(UploadId,JobId),UNIQUE(UploadId,Rank));
CREATE TABLE dbo.Outbox(
 OutboxId uniqueidentifier NOT NULL PRIMARY KEY,Kind varchar(20) NOT NULL CHECK(Kind IN ('process','support','delete-blob','delete-board')),
 AggregateId uniqueidentifier NOT NULL,Payload nvarchar(max) NOT NULL CHECK(ISJSON(Payload)=1),
 CreatedAt datetime2 NOT NULL DEFAULT SYSUTCDATETIME(),AvailableAt datetime2 NOT NULL DEFAULT SYSUTCDATETIME(),
 LeaseUntil datetime2 NULL,Attempts int NOT NULL DEFAULT 0,CompletedAt datetime2 NULL,
 UNIQUE(Kind,AggregateId));
CREATE INDEX IX_Outbox_Delivery ON dbo.Outbox(CompletedAt,AvailableAt,LeaseUntil) INCLUDE(Attempts);
CREATE TABLE dbo.RecoveryControl(Id int NOT NULL PRIMARY KEY CHECK(Id=1),ServingRegion varchar(30) NULL,ServingEnabled bit NOT NULL DEFAULT 0,Revision bigint NOT NULL DEFAULT 0);
INSERT dbo.RecoveryControl(Id,ServingEnabled) VALUES(1,0);
CREATE TABLE dbo.UsageCounters(CounterDate date NOT NULL,Meter varchar(30) NOT NULL,Used bigint NOT NULL CHECK(Used>=0),PRIMARY KEY(CounterDate,Meter));
INSERT dbo.SchemaVersions(Version) VALUES(1);
COMMIT;
