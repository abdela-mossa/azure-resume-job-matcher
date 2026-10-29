> October 28 Final6 operational update: follow [Final6 alignment](Final6_Alignment.md) and [restricted SQL restore](SQL_Restore.md) for current naming, extraction, backup, diagnostics and cost verification. Earlier contradictory preparation notes below are superseded; they are not live evidence.

# Production public UI and release connections

Updated 20 October 2026. The approved Emerald branding, shared graduate banner,
caption, menu and responsive system remain the visual baseline. Production templates
now cover upload, processing, results, aggregate analytics, Contact Us, About, FAQ,
How It Works and Privacy. The previous uncommitted development launcher, fixtures
and preview pages were retired. No extra preview workflow is needed.

## Current implementation

See [backend implementation and release gates](Backend_Implementation.md) for the current behavior, approved matching conventions and configuration. This note supersedes the earlier validation-only status.

Without configured real services, upload/contact return normal unavailable states and never confirm success. With configured gates, uploads create real quarantined records, processing polls session-owned SQL state, results render committed matches, and Contact confirms only a durable SQL receipt. Analytics remains unavailable pending public metric scope/window decisions. No sample records or preview workflow exists in runtime.

Reusable partials under templates/presentation receive server-owned data; browser query parameters cannot assert completion or supply matches. Output escaping, safe HTTP(S) job links, five-card cap and distinct unavailable/empty/error/expired presentations remain. The approved branding, banner/caption, navigation and responsive design are preserved.

Privacy wording describes the intended secure processing lifecycle. Before public release verify exact-file scanning, source deletion, raw-text disposal, 24-hour ownership/expiry, hourly cleanup, support closure/30-day deletion including Boards and delegated Gmail, broad Database Admin access, Helpdesk denials, telemetry exclusions, provider backups and restored expiry. The deployed service must prove these controls; preparation and tests are not production evidence.

Fifty local automated tests pass. Browser rendering, Linux hosting, SQL execution, Azure scanning/extraction, Boards delivery, live retention and regional recovery remain unverified. No provisioning, deployment, commit or push was performed.

## Offline correction status — 21 October 2026

The approved appearance is preserved. Current backend corrections, source comparison,
licensing/first-closure amendments and deployment preparation are recorded in
[Offline_Corrections.md](Offline_Corrections.md). Eighty-one tests pass locally; SQL/Azure
execution, authentication, effective deletion and recovery remain unverified.
Provisioning, deployment, commit and push are paused for this milestone.

## Current policy amendment — 21 October 2026

[Approved policy decisions](Approved_Policy_Decisions.md) supersedes earlier
unresolved public-analytics scope and five-state support wording in these notes.
Public analytics is job-posting-only; counting/refresh conventions are approved and implemented offline;
actual metadata review and live SQL verification remain. Application stages are New, In progress, Waiting for requester and
Closed, with explicit actual Boards mapping still required. Closed requires verified
delegated Gmail reply and completed handling, not Boards delivery. Apply migration
006 and 008 under owner review (with 001–007 prerequisites); never run the
operator evidence reference as a migration. The evidence procedure is created by
008; see [Support reconciliation](Support_Reconciliation.md). Relevance phrase proposals remain inactive. No source
documents, Azure topology, budget or lifecycle limits were changed.

## Analytics completion — 22 October 2026

[Job analytics](Job_Analytics.md) supersedes earlier pending-convention notes.
Migration 007 and the counts query are prepared, with data access and public route
wired. Country labels, Unknown handling, duplicate-vacancy responsibility and UTC
retrieval timestamps follow the approved conventions. The category list is empty
until staff approve real labels. Migration 007 is independent of support 006;
approved support reconciliation is now implemented offline; actual Boards mapping,
permissions and live SQL behavior still require verification. No live operation or posting activation
occurred. Retain 30–50 reviewed launch jobs, uncapped collection and all 128
collected records. Owner-run SQL verification is still required.

## Approved database corrections — 22 October 2026

[Database_Corrections.md](Database_Corrections.md) records explicit job-ID validation,
inactive defaults/reviewed activation, completed-outbox cleanup, approved seven-day
acknowledged-incident retention, expired upload-link detachment, manual Boards
follow-up links and the complete fresh/upgrade SQL checklist through 009. Final
schema is 14 application/operational tables plus SchemaVersions (15 total), with
legacy ScanEvents removed only when empty/dependency-free. ScanInbox/authentication
remain; expired resume profiles/results are distinct from support ownership hashes.
Late uncorrelated scan receipts and failed external cleanup remain explicit retention
risks. No live SQL execution, provisioning, deployment, commit or push occurred.
Final topology, approved UI, $200 lifecycle budget and 30-day maximum are unchanged.

## Informational match-card salary — 24 October 2026

Actual qualifying match cards now display reviewed salary snapshot values, with
Salary not provided. for missing/legacy amounts. Partial currency/period values
are never inferred and hourly pay is never annualized. Formatting/scoring/data
contracts and migration 011 are in [Jobs_and_Salary.md](Jobs_and_Salary.md).
