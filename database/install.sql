-- NEW EMPTY DATABASE ONLY. SSMS Query > SQLCMD Mode; edit these two paths/names.
:setvar RepoRoot "C:\Projects\emerald-rsjm"
:setvar DatabaseName "emerald-rsjm"
:on error exit
IF DB_NAME()<>N'$(DatabaseName)' OR DB_NAME() IN(N'master',N'model',N'msdb',N'tempdb')
 THROW 51000,'Select the exact new application database',1;
IF EXISTS(SELECT 1 FROM sys.tables WHERE is_ms_shipped=0)
 THROW 51000,'Installer is for an empty database only; no existing schema replay',1;
IF NOT EXISTS(SELECT 1 FROM sys.databases WHERE database_id=DB_ID() AND is_read_committed_snapshot_on=1)
 THROW 51000,'Enable READ_COMMITTED_SNAPSHOT on the new database before installation',1;
GO
:r "$(RepoRoot)\database\migrations\001_initial.sql"
:r "$(RepoRoot)\database\migrations\002_permissions.sql"
:r "$(RepoRoot)\database\migrations\003_save_reviewed_job.sql"
:r "$(RepoRoot)\database\migrations\004_attachment_constraints.sql"
:r "$(RepoRoot)\database\migrations\005_offline_corrections.sql"
:r "$(RepoRoot)\database\migrations\006_approved_support_stages.sql"
:r "$(RepoRoot)\database\migrations\007_job_analytics.sql"
:r "$(RepoRoot)\database\migrations\008_support_reconciliation.sql"
:r "$(RepoRoot)\database\migrations\009_database_completion.sql"
:r "$(RepoRoot)\database\migrations\010_scan_lifecycle.sql"
:r "$(RepoRoot)\database\migrations\011_jobs_details_salary.sql"
:r "$(RepoRoot)\database\migrations\012_job_authority.sql"
:r "$(RepoRoot)\database\migrations\013_file_authority.sql"
:r "$(RepoRoot)\database\migrations\014_support_mvp.sql"
:r "$(RepoRoot)\database\migrations\015_complete_analytics.sql"
:r "$(RepoRoot)\database\migrations\016_mail_evidence.sql"
:r "$(RepoRoot)\database\migrations\017_regional_retention.sql"
SELECT Version FROM dbo.SchemaVersions ORDER BY Version;
SELECT ServingRegion,ServingEnabled,Revision FROM dbo.RecoveryControl WHERE Id=1;
PRINT 'NEW_DATABASE_INSTALL_PASS; ownership remains closed; no jobs activated';
