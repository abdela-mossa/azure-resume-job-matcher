-- Apply manually after 001_initial.sql. Never applied by startup.
CREATE OR ALTER TRIGGER dbo.SupportAttachmentLimit ON dbo.Uploads AFTER INSERT,UPDATE AS
BEGIN
 SET NOCOUNT ON;
 IF EXISTS(SELECT u.SupportId FROM dbo.Uploads u JOIN(SELECT DISTINCT SupportId FROM inserted WHERE SupportId IS NOT NULL) i ON i.SupportId=u.SupportId WHERE u.Kind='support' AND u.IsReleaseCopy=0 GROUP BY u.SupportId HAVING COUNT_BIG(*)>2)
  THROW 50010,'At most two original support attachments are allowed',1;
END;

GO
IF NOT EXISTS(SELECT 1 FROM dbo.SchemaVersions WHERE Version=4)
 INSERT dbo.SchemaVersions(Version) VALUES(4);
