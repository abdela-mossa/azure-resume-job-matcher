-- Offline preparation only. Apply after 001-007 with serving/worker gates closed.
SET XACT_ABORT ON;
BEGIN TRANSACTION;
DECLARE @lock int;
EXEC @lock=sp_getapplock @Resource='emerald-schema-migrations',@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=0;
IF @lock<0 THROW 50000,'Another migration is in progress',1;
IF EXISTS(SELECT 1 FROM dbo.SchemaVersions WHERE Version=8) BEGIN COMMIT; RETURN; END;
ALTER TABLE dbo.SupportRequests ADD
 BoardHistoryRevision int NOT NULL CONSTRAINT DF_Support_HistoryRevision DEFAULT(0),
 ReplyEvidenceRecordedAt datetime2 NULL,
 ValidClosedAt datetime2 NULL,
 BoardStateChangedAt datetime2 NULL,
 ReconciliationRequired bit NOT NULL CONSTRAINT DF_Support_Reconciliation DEFAULT(0),
 PrematureClosure bit NOT NULL CONSTRAINT DF_Support_Premature DEFAULT(0),
 HistoryIssue bit NOT NULL CONSTRAINT DF_Support_History DEFAULT(0);
-- Existing closure timestamps remain retention anchors, never fabricated evidence.
EXEC(N'UPDATE dbo.SupportRequests SET State=''In progress'',PrematureClosure=1,ReconciliationRequired=1
 WHERE State=''Closed'';');
CREATE TABLE dbo.SupportStateEvents(
 RequestId uniqueidentifier NOT NULL,
 BoardRevision int NOT NULL CHECK(BoardRevision>0),
 EventHash char(64) NOT NULL,
 ObservedState nvarchar(32) NOT NULL CHECK(ObservedState IN ('New','In progress','Waiting for requester','Closed')),
 SourceState nvarchar(128) NOT NULL,
 ChangedAt datetime2 NOT NULL,
 ClosureEligible bit NOT NULL,
 RecordedAt datetime2 NOT NULL CONSTRAINT DF_SupportStateEvents_Recorded DEFAULT(SYSUTCDATETIME()),
 CONSTRAINT PK_SupportStateEvents PRIMARY KEY(RequestId,BoardRevision,EventHash),
 CONSTRAINT FK_SupportStateEvents_Request FOREIGN KEY(RequestId) REFERENCES dbo.SupportRequests(RequestId) ON DELETE CASCADE
);
GRANT SELECT,INSERT ON dbo.SupportStateEvents TO emerald_worker;
DENY UPDATE ON OBJECT::dbo.SupportRequests(ReplyEvidenceRecordedAt) TO emerald_web;
DENY UPDATE ON OBJECT::dbo.SupportRequests(ReplyEvidenceRecordedAt) TO emerald_worker;
INSERT dbo.SchemaVersions(Version) VALUES(8);
COMMIT;
GO
CREATE OR ALTER PROCEDURE dbo.RecordSupportReplyEvidence
 @RequestId uniqueidentifier,
 @ActualReplySentAt datetime2,
 @ActualHandlingCompletedAt datetime2,
 @OperatorVerifiedEvidence bit=0
AS
BEGIN
 SET NOCOUNT ON;
 SET XACT_ABORT ON;
 IF @OperatorVerifiedEvidence IS NULL OR @OperatorVerifiedEvidence<>1 OR @RequestId IS NULL
    OR @ActualReplySentAt IS NULL OR @ActualHandlingCompletedAt IS NULL
  THROW 50011,'Explicit case-specific Gmail and handling evidence required',1;
 IF @ActualReplySentAt>SYSUTCDATETIME() OR @ActualHandlingCompletedAt>SYSUTCDATETIME()
  THROW 50012,'Future evidence timestamps are invalid',1;
 BEGIN TRANSACTION;
 DECLARE @reply datetime2,@handling datetime2,@recorded datetime2,@found bit=0;
 SELECT @found=1,@reply=GmailReplyConfirmedAt,@handling=HandlingCompletedAt,@recorded=ReplyEvidenceRecordedAt
 FROM dbo.SupportRequests WITH(UPDLOCK,HOLDLOCK) WHERE RequestId=@RequestId AND DeletionStartedAt IS NULL;
 IF @found=0 OR (@reply IS NOT NULL AND @reply<>@ActualReplySentAt)
    OR (@handling IS NOT NULL AND @handling<>@ActualHandlingCompletedAt)
 BEGIN
  ROLLBACK;
  THROW 50013,'Case unavailable or conflicting evidence; investigate without overwriting',1;
 END;
 -- Identical retry preserves the original server recording time. Legacy evidence
 -- requires explicit re-attestation now; it cannot validate earlier closures.
 UPDATE dbo.SupportRequests SET GmailReplyConfirmedAt=@ActualReplySentAt,
  HandlingCompletedAt=@ActualHandlingCompletedAt,
  ReplyEvidenceRecordedAt=COALESCE(@recorded,SYSUTCDATETIME()) WHERE RequestId=@RequestId;
 COMMIT;
END;
GO
-- Database Admins retain approved broad SSMS permissions. Helpdesk has no SQL access.
DENY EXECUTE ON dbo.RecordSupportReplyEvidence TO emerald_web;
DENY EXECUTE ON dbo.RecordSupportReplyEvidence TO emerald_worker;
