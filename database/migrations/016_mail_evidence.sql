-- NEW SCOPED DDL FOR SEPARATE APPROVAL. No data mutation, migration replay or runtime grant.
IF NOT EXISTS(SELECT 1 FROM dbo.SchemaVersions WHERE Version=15) THROW 50140,'Apply 001-015 first',1;
IF COL_LENGTH('dbo.SupportRequests','MailDeletionConfirmedAt') IS NULL
 OR COL_LENGTH('dbo.SupportRequests','DeletionStartedAt') IS NULL
 OR DATABASE_PRINCIPAL_ID('emerald_web') IS NULL OR DATABASE_PRINCIPAL_ID('emerald_worker') IS NULL
 THROW 50140,'Required accepted support schema/roles missing',1;
GO
CREATE OR ALTER PROCEDURE dbo.RecordSupportMailDeletionEvidence
 @RequestId uniqueidentifier,
 @SupportFromUtc datetime2,
 @OperatorVerifiedMailAndTrash bit=0,
 @EvidenceReference varchar(100)=NULL
AS
BEGIN
 SET NOCOUNT ON; SET XACT_ABORT ON;
 IF @RequestId IS NULL OR @SupportFromUtc IS NULL OR @OperatorVerifiedMailAndTrash<>1
 OR @OperatorVerifiedMailAndTrash IS NULL OR @EvidenceReference IS NULL OR LEN(@EvidenceReference)<8
 THROW 50141,'Actual case-specific delegated mailbox and Trash evidence required',1;
 BEGIN TRANSACTION;
 UPDATE dbo.SupportRequests WITH(UPDLOCK,HOLDLOCK)
 SET MailDeletionConfirmedAt=COALESCE(MailDeletionConfirmedAt,SYSUTCDATETIME())
 WHERE RequestId=@RequestId AND CreatedAt>=@SupportFromUtc AND DeletionStartedAt IS NOT NULL
 AND ClosedAt>=CreatedAt AND ClosedAt<=DATEADD(day,-27,SYSUTCDATETIME());
 IF @@ROWCOUNT<>1 BEGIN ROLLBACK; THROW 50142,'Exact due prepared support case required',1; END;
 SELECT RequestId,MailDeletionConfirmedAt,USER_NAME() AS OperatorDatabaseUser,
 CONVERT(varchar(64),HASHBYTES('SHA2_256',@EvidenceReference),2) AS EvidenceReferenceHash
 FROM dbo.SupportRequests WHERE RequestId=@RequestId;
 COMMIT;
END;
GO
DENY EXECUTE ON dbo.RecordSupportMailDeletionEvidence TO emerald_web;
DENY EXECUTE ON dbo.RecordSupportMailDeletionEvidence TO emerald_worker;
DENY UPDATE ON OBJECT::dbo.SupportRequests(MailDeletionConfirmedAt) TO emerald_web;
DENY UPDATE ON OBJECT::dbo.SupportRequests(MailDeletionConfirmedAt) TO emerald_worker;
GO

IF NOT EXISTS(SELECT 1 FROM dbo.SchemaVersions WHERE Version=16) INSERT dbo.SchemaVersions(Version) VALUES(16);
GO
