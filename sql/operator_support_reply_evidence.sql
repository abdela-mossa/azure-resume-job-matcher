-- SSMS operator reference ONLY. Do not run during offline preparation.
-- Helpdesk supplies verified delegated Gmail reply and completed-handling evidence.
-- Database Admin records timestamps only; never email content. No Helpdesk SQL access.
DECLARE @OperatorVerifiedEvidence bit=0;
DECLARE @RequestId uniqueidentifier=NULL;
DECLARE @ActualReplySentAt datetime2=NULL,@ActualHandlingCompletedAt datetime2=NULL;
EXEC dbo.RecordSupportReplyEvidence @RequestId=@RequestId,
 @ActualReplySentAt=@ActualReplySentAt,@ActualHandlingCompletedAt=@ActualHandlingCompletedAt,
 @OperatorVerifiedEvidence=@OperatorVerifiedEvidence;
-- This cannot close a case, backdate recording, or extend its retention deadline.
-- Correct the Boards workflow and perform a subsequent closure after recording.
