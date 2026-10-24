-- File identity consolidation. Apply after 012 with all serving/worker gates closed.
SET XACT_ABORT ON;
BEGIN TRANSACTION;
DECLARE @lock int;
EXEC @lock=sp_getapplock @Resource='emerald-schema-migrations',@LockMode='Exclusive',@LockOwner='Transaction',@LockTimeout=0;
IF @lock<0 THROW 50000,'Another migration is in progress',1;
IF EXISTS(SELECT 1 FROM dbo.SchemaVersions WHERE Version=13) BEGIN COMMIT; RETURN; END;
IF (SELECT COUNT(*) FROM dbo.SchemaVersions WHERE Version BETWEEN 1 AND 12)<>12
 THROW 50061,'Apply prerequisites through 012',1;
DECLARE @locked bigint;
SELECT @locked=COUNT_BIG(*) FROM dbo.Uploads WITH(TABLOCKX,HOLDLOCK);
IF COL_LENGTH('dbo.Uploads','SourceUploadId') IS NOT NULL
 THROW 50061,'Unexpected existing source-link column; investigate',1;
-- URI remains full provenance, never reconstructed from the currently serving region.
IF EXISTS(SELECT 1 FROM dbo.Uploads WHERE BlobUri NOT LIKE N'https://%'
 OR CHARINDEX(N'?',BlobUri)>0 OR CHARINDEX(N'#',BlobUri)>0 OR CHARINDEX(N'%',BlobUri)>0
 OR CHARINDEX(NCHAR(92),BlobUri)>0
 OR DATALENGTH(RIGHT(BlobUri,CHARINDEX(N'/',REVERSE(BlobUri))-1))<>2*DATALENGTH(BlobName)
 OR RIGHT(BlobUri,CHARINDEX(N'/',REVERSE(BlobUri))-1) COLLATE Latin1_General_100_BIN2<>BlobName COLLATE Latin1_General_100_BIN2)
 THROW 50061,'Blob URI/name conflict or noncanonical path; preserve and reconcile',1;
IF EXISTS(SELECT 1 FROM dbo.Uploads WHERE (ReleasedUri IS NULL AND ReleasedETag IS NOT NULL)
 OR (ReleasedUri IS NOT NULL AND ReleasedETag IS NULL)
 OR (IsReleaseCopy=1 AND (ReleasedUri IS NOT NULL OR ReleasedETag IS NOT NULL)))
 THROW 50061,'Incomplete or unexpected release marker; no identity guessed',1;
-- Every old marker must resolve to exactly one real registered copy with matching ownership/content.
IF EXISTS(SELECT 1 FROM dbo.Uploads s WHERE s.ReleasedUri IS NOT NULL AND
 (SELECT COUNT(*) FROM dbo.Uploads r WHERE r.BlobUri COLLATE Latin1_General_100_BIN2=s.ReleasedUri COLLATE Latin1_General_100_BIN2
 AND r.ETag COLLATE Latin1_General_100_BIN2=s.ReleasedETag COLLATE Latin1_General_100_BIN2
 AND DATALENGTH(r.BlobUri)=DATALENGTH(s.ReleasedUri) AND DATALENGTH(r.ETag)=DATALENGTH(s.ReleasedETag)
 AND s.IsReleaseCopy=0 AND s.Kind='support' AND r.IsReleaseCopy=1 AND r.Kind='support'
 AND s.ContainerRole='quarantine' AND r.ContainerRole='released'
 AND r.SessionHash=s.SessionHash AND r.SupportId=s.SupportId AND r.ContentHash=s.ContentHash
 AND r.ContentBytes=s.ContentBytes AND r.Extension=s.Extension
 AND r.BlobName COLLATE Latin1_General_100_BIN2=s.BlobName COLLATE Latin1_General_100_BIN2)<>1)
 THROW 50061,'Released marker lacks an exact matching copy; reconcile before retry',1;
IF EXISTS(SELECT ReleasedUri COLLATE Latin1_General_100_BIN2,ReleasedETag COLLATE Latin1_General_100_BIN2 FROM dbo.Uploads WHERE ReleasedUri IS NOT NULL
 GROUP BY ReleasedUri COLLATE Latin1_General_100_BIN2,ReleasedETag COLLATE Latin1_General_100_BIN2 HAVING COUNT(*)>1)
 THROW 50061,'Multiple originals claim one released copy; reconcile',1;
-- Unlinked historical copies may survive a deleted original. Do not recreate it.
-- If an original still exists, however, a missing/mismatched marker needs review.
IF EXISTS(SELECT 1 FROM dbo.Uploads r JOIN dbo.Uploads s ON s.SupportId=r.SupportId AND s.IsReleaseCopy=0
 AND s.BlobName COLLATE Latin1_General_100_BIN2=r.BlobName COLLATE Latin1_General_100_BIN2
 WHERE r.IsReleaseCopy=1 AND (s.ReleasedUri IS NULL OR s.ReleasedETag IS NULL
 OR s.ReleasedUri COLLATE Latin1_General_100_BIN2<>r.BlobUri COLLATE Latin1_General_100_BIN2
 OR s.ReleasedETag COLLATE Latin1_General_100_BIN2<>r.ETag COLLATE Latin1_General_100_BIN2))
 THROW 50061,'Existing original/copy relationship is ambiguous; no inference allowed',1;
IF EXISTS(SELECT 1 FROM sys.sql_expression_dependencies d JOIN sys.columns c ON c.object_id=d.referenced_id AND c.column_id=d.referenced_minor_id
 WHERE d.referenced_id=OBJECT_ID('dbo.Uploads') AND c.name IN ('BlobName','ReleasedUri','ReleasedETag'))
 OR EXISTS(SELECT 1 FROM sys.sql_expression_dependencies d JOIN sys.sql_modules m ON m.object_id=d.referencing_id
 WHERE d.referenced_id=OBJECT_ID('dbo.Uploads') AND d.referencing_id<>OBJECT_ID('dbo.SupportAttachmentLimit'))
 THROW 50061,'Unexpected stored SQL dependency on retired file fields; inspect',1;
ALTER TABLE dbo.Uploads ADD SourceUploadId uniqueidentifier NULL;
EXEC(N'UPDATE r SET SourceUploadId=s.UploadId FROM dbo.Uploads r JOIN dbo.Uploads s
 ON r.BlobUri COLLATE Latin1_General_100_BIN2=s.ReleasedUri COLLATE Latin1_General_100_BIN2
 AND r.ETag COLLATE Latin1_General_100_BIN2=s.ReleasedETag COLLATE Latin1_General_100_BIN2 WHERE s.ReleasedUri IS NOT NULL;');
EXEC(N'CREATE UNIQUE INDEX UX_Uploads_ReleaseSource ON dbo.Uploads(SourceUploadId) WHERE SourceUploadId IS NOT NULL;');
EXEC(N'ALTER TABLE dbo.Uploads ADD CONSTRAINT CK_Uploads_ReleaseSource CHECK(SourceUploadId IS NULL OR (IsReleaseCopy=1 AND Kind=''support'' AND ContainerRole=''released'' AND SourceUploadId<>UploadId));');
-- No FK: source deletion must not block independent copy cleanup or recreate originals.
ALTER TABLE dbo.Uploads DROP COLUMN BlobName,ReleasedUri,ReleasedETag;
INSERT dbo.SchemaVersions(Version) VALUES(13);
COMMIT;
