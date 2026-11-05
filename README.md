Current application compatibility (November 5, 2026): migrations **001–013** only. Support intake, automatic Boards delivery and staff retrieval are safely unavailable in this release, regardless of environment flags. See [compatibility summary and database-call inventory](docs/Database_013_Application_Compatibility.md). This supersedes older compatibility notes below; it does not approve deployment.

Current local preparation and owner release blockers: [Final6 alignment](docs/Final6_Alignment.md). No Azure verification is implied.

# Emerald RSJM — Resume Scanner and Job Matcher

Emerald RSJM is an individual Work Integrated Project (WIP) by **Abdela Ahmed Mossa**.

The supplied Final proposal and corrected Azure architecture are authoritative. See [architecture](docs/Architecture_Final.md), [current backend implementation](docs/Backend_Implementation.md) and [production UI](docs/Production_UI.md).

The approved public branding, shared graduate banner, responsive menu and production templates are preserved. The application now contains Azure-targeted matching, validation, sessions, SQL access, worker and support integration code. Missing configuration fails safely: no fabricated jobs, results, analytics or successful submissions. There is no local substitute database, public sample data or staff dashboard. Database Admins maintain reviewed jobs using SSMS.

Azure SQL scripts, SDK adapters and Functions entry points are prepared, **not verified with live Azure services**. No provisioning, deployment, commit or push occurred. Keep the **$200 total budget**, **maximum 30 deployed days**, manual scaling and controlled regional recovery. Provisioning remains paused.

## Run locally

Use the existing environment:

```powershell
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000/. Without Azure configuration, data-dependent actions remain unavailable. Stop with Ctrl+C. No local configuration bypass enables fake processing.

```powershell
.\.venv\Scripts\python.exe -B -W error::ResourceWarning -m unittest discover -s tests
```

81 automated tests pass. Artificial inputs and adapter doubles stay inside automated tests. Live SQL syntax/permissions, SDK delivery, scanning, extraction, Boards, privacy retention and recovery require Azure verification. Browser rendering was not verified in this backend milestone.

## Structure

- app.py, templates/, static/: production public UI and safe request integration.
- emerald/: matching, parsing/validation, sessions, Azure adapters, repository and orchestration.
- sql/: versioned schema/permission and reviewed-job maintenance scripts; no data or automatic migrations.
- function_app.py, azure_functions/, host.json: Functions handlers and bounded worker settings.
- config/azure.env.example: configuration names with gates closed and no credentials.
- gunicorn.azure.conf.py: Azure startup preparation; requires ODBC Driver 18/runtime review.
- render.yaml and gunicorn.conf.py: existing Render-specific preparation, kept separate. Render remains temporary, Free and manually deployed; nothing deployed here.

Read [remaining decisions, configuration and first Azure milestone](docs/Backend_Implementation.md) before enabling services. Existing historical design references are not runtime authentication or recovery evidence.

No license is granted. Reuse, modification or distribution requires prior written permission from the relevant copyright holder(s).


## Offline corrections and deployment preparation

See [correction evidence and source comparison](docs/Offline_Corrections.md) and
[Azure deployment/recovery/retention procedures](docs/Azure_Runbook.md). `infra/`
contains prepared ARM JSON; `scripts/` defaults to offline preparation. Do not run
an execution path without separately approved cloud access, prerequisites and costs.
No Azure resource or Final source document was changed in this milestone.


## Current database preparation

Apply migrations in order through **013** before deploying this application version.
The current inventory is **14 logical tables including SchemaVersions**, replicated
across the existing two S0 databases. See [storage authority and migration guards](docs/Database_Redundancy.md)
and the [complete inventory and ER diagram](docs/Completion_and_Database_Review.md).
208 tests pass locally; no SQL/Azure migration or deployment is implied. Earlier
milestone test counts above are historical. Gates and provisioning remain paused.


## Owner-operated Azure preparation — 26 October 2026

Read [Final4 alignment and the staged implementation checklist](docs/Owner_Azure_Readiness_2026-10-26.md)
before any owner-operated setup. The CA$283.31 working ceiling supersedes earlier
CA$200 controls; CA$100 contingency is not planned funding. Credit expiry on
November 24, 2026 and maximum 30 deployed days are separate limits. Approved controls are actual CA$100/175/225, daily review CA$15 and inclusive lifecycle closeout CA$240. Operations monitoring can precede Front Door; public/
support gates stay closed during the <=24-hour Central proof. Migrations 001–013
remain unchanged. Pre-scan validation is basic only, with deep checks after clean
scan evidence. All deployment scripts remain preparation-only without execution
switches and real owner evidence; local checks do not prove Azure readiness.


[Owner-only proof, early cleanup and recording instructions](docs/Owner_Proof_Closeout_and_Recording.md)
include the live demonstration/resource inventory requirement and November 20/22
submission/cleanup targets. Formal submission is December 12; cleanup does not wait
until December. No automatic Azure operation is scheduled. Approved controls are
recorded in config/deployment-controls.json; verify actual credit/currency/expiry.


## Fresh recreation kit

[Complete fresh recreation instructions](docs/Fresh_Recreation.md) explain local
allowlisted packaging, exact release/package hashes, fresh parameters, empty SQL
001–013, external dependencies and off-Azure artifact preservation before teardown.
No previous application data or secrets are backed up/restored. All gates start
closed. Local candidates are explicitly not finalized releases or proof of live
recreation; final commit capture requires separate authorization and a clean checkout.
