# Database administrator guide

Start with the [Azure setup guide](../azure-setup.md) for deployment. This role guide covers responsibilities and operations within that Azure installation.

SSMS is a Windows management tool, not an Azure resource. Use your individual Entra account/Database Admin group; Helpdesk does not need SQL access.

## 1. Install a new schema

1. Create a new empty database as in the Azure guide. Confirm READ_WRITE and READ_COMMITTED_SNAPSHOT enabled. Do not replay the installer against the completed project.
2. Connect SSMS using Entra MFA to your primary and select that database. Run `SELECT DB_NAME(),DATABASEPROPERTYEX(DB_NAME(),'Updateability');` Expect your database/READ_WRITE.
3. Open `database/install.sql`, enable **Query > SQLCMD Mode**, set RepoRoot/DatabaseName and execute the whole file. `:r` reads the supplied scripts from your Windows computer; Azure SQL does not read a client drive. Stop on any error.
4. Expect versions **1–17**, `NEW_DATABASE_INSTALL_PASS`, serving disabled. Publication fixes in 006/007/009/011 address fresh-install syntax/batch/dependency issues without dropping the final guards. Later migrations include complete Analytics and regional retention.
5. Set actual regional Blob endpoints and immutable support boundary in `database/operators/configure-installation.sql`; review/run once. Expect `INSTALLATION_PROFILE_SAVED`. Use that same boundary in app settings.
6. Create each regional Web/Functions contained Entra user and map it to its role. Verify `sys.database_role_members`. Replication carries contained users; each logical server still needs correct Entra/network setup. If names are duplicated, use Microsoft's object-ID-qualified CREATE USER flow, not a guessed identity.

```sql
CREATE USER [your-wcus-web] FROM EXTERNAL PROVIDER;
ALTER ROLE emerald_web ADD MEMBER [your-wcus-web];
CREATE USER [your-wcus-functions] FROM EXTERNAL PROVIDER;
ALTER ROLE emerald_worker ADD MEMBER [your-wcus-functions];
-- Repeat for the two distinct WUS2 identities. Never give app users db_owner.
```

## 2. Reusable SSMS workbook import

Install openpyxl through the development requirements. Open `database/import/SSMS_Update_Jobs_From_Workbook.sql`. Set PythonExe, ToolsDir, Workbook, StartDate, EndDate, DatabaseName, ExpectedServer and ServingRegion for **your** installation; execute all in SQLCMD Mode.

The sample workbook has the exact headers. The local reader handles XLSX/XLSM without executing macros or connecting to SQL. Dates must be verified within the inclusive Toronto calendar window. Salary needs explicit numerical evidence; `$90,000` remains usable if a separate upper token is malformed, with original wording retained.

New IDs get source-derived scoring fields. Required/preferred and OR/AND stay distinct; unclear requirements are not fabricated. Selected jobs without usable scoring fields cause a report and transaction stop. Existing IDs change **Active only**, preserving other facts, repaired links, salary and matching history. Jobs absent from the workbook become inactive. This rule affects the whole catalogue: review the source/window first.

Expected: `COMMITTED`, insert/status totals and preservation checks. Repeating the same workbook makes no further inserts/status changes. A fresh nonce prevents stale generated data being imported after reader failure. Generated files stay private/ignored. Missing-field repairs are separate, not routine refresh.

## 3. Optional automated SQL verification (development only)

Install SQL Server Express LocalDB and ODBC Driver 18, then use an existing local instance:

```powershell
.venv/Scripts/python.exe tools/test_sql.py --instance MSSQLLocalDB
```

Expect MIGRATION_PASS 001–017, synthetic 3/2 counts, DISPOSABLE_SQL_PASS and OWN_DISPOSABLE_DATABASE_REMOVED. The tool refuses remote hostnames and removes only its UUID-named database. It is not Azure identity/replication verification.

## 4. Staff evidence

Review the guarded `RecordSupportReplyEvidence` and `RecordSupportMailDeletionEvidence` procedures. Supply actual case-specific reply/mailbox/Trash observations, never fabricated completion. Normal app roles cannot write protected evidence. Do not clear a latch/hold or change deadlines to make a case finish. Ownership changes require the IT lease/drain/fencing sequence.
