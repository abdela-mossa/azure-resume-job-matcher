# Automated verification

Deploy Emerald RSJM using the [Azure setup guide](azure-setup.md). These checks are for code and release verification; they do not deploy or host a local website.

Install Python 3.13 and Git. From the checkout, run these PowerShell commands (use `.venv/bin/python` on Linux):

```powershell
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
.venv/Scripts/python.exe tools/test.py
.venv/Scripts/python.exe tools/verify_links.py
.venv/Scripts/python.exe tools/review_privacy.py
.venv/Scripts/python.exe tools/package.py web-app
.venv/Scripts/python.exe tools/package.py azure-functions
```

Success: tests report `OK`, links/privacy checks pass, and source ZIPs with manifests appear in ignored `dist/`. Source ZIPs are not prebuilt Linux deployment packages; follow the Azure guide's Linux build and deployment steps.

Tests use synthetic résumés and jobs in `samples/`, actual validation/matching logic, and a test-only Flask fixture under `tests/support/`. The fixture has no server entrypoint. Its in-memory checks do not establish Azure scanning, identity, SQL persistence or Boards delivery.

Optional disposable SQL verification requires Windows LocalDB and ODBC Driver 18:

```powershell
.venv/Scripts/python.exe tools/test_sql.py --instance MSSQLLocalDB
```

Success: `DISPOSABLE_SQL_PASS` and `OWN_DISPOSABLE_DATABASE_REMOVED`. This tool refuses remote hostnames and removes only its own UUID-named database. It does not verify Azure identity or replication. Use [deployment verification](deployment-verification.md) for Azure acceptance.
