> October 28 Final6 operational update: follow [Final6 alignment](Final6_Alignment.md) and [restricted SQL restore](SQL_Restore.md) for current naming, extraction, backup, diagnostics and cost verification. Earlier contradictory preparation notes below are superseded; they are not live evidence.

# Emerald implementation plan and evidence

Current owner-readiness alignment (26 October 2026): see
[Final4 comparison and staged owner checklist](Owner_Azure_Readiness_2026-10-26.md).
The approved working ceiling is CA$283.31 (displayed US$200 credit equivalent),
not earlier CA$200/CA$180 controls. CA$100 contingency is excluded from planned
funding; 30 deployed days and November 24 credit expiry are distinct limits.
Controls are approved: actual CA$100/175/225, daily review CA$15, inclusive lifecycle closeout CA$240. Historical notes below are
not evidence of live Azure verification; current fresh migration order is 001–013.


Updated 20 October 2026 against the [Final architecture](Architecture_Final.md).
The supplied Final documents govern scope. The public UI cleanup is complete locally. Later processing/cloud stages remain
planned and require separate authorisation. Azure provisioning remains paused.

## What is verified locally

The existing virtual environment ran:

```powershell
.\.venv\Scripts\python.exe -W error::ResourceWarning -m unittest discover -s tests -v
```

All 13 existing test methods passed on 20 October 2026. They cover route/assets and
navigation, disabled contact/sign-in boundaries, stream closure including exceptions,
basic PDF/DOCX validation, missing/empty/unsupported/oversized files, exact 5 MB
boundaries, malformed archives/XML and multipart safety limits. The multipart fix
keeps 128 KiB form-parser buffer headroom without raising the 5 MB file limit;
regression cases cross parser chunks and simulate `wsgi.input_terminated` streams.
This is not a live Linux Gunicorn, Render, browser or Azure test.

Current uploads are validated then discarded. No profiles, jobs database or results
are created. Werkzeug may spool larger uploads to OS temporary files cleaned up
with the request. Basic format validation is not full parsing or malware scanning.
The page/character limits remain planned until document reading is implemented.

## Known repository gaps

| Current evidence | Final requirement / remaining work |
|---|---|
| Admin link/route/template removed; old URL returns 404 | Complete locally; no website dashboard |
| Disabled Contact Us fields; POST returns 405 | Final submitted support form, SQL receipt, clean attachments, managed-identity Boards transfer and delegated Gmail replies all remain planned |
| Privacy now distinguishes current demo and Final planned access/retention/two regions | Complete locally; cloud controls remain planned; synthetic files only |
| No extraction, matching, SQL/Entra integration, scan gate or Azure telemetry in application | Implement and validate in stages; simulated preview is not evidence |
| No ARM JSON resources, readiness route, serving gate or recovery script in repository | Prepare against the fixed Final topology; deployment and drills require later authorisation |
| Render YAML and small Gunicorn configuration exist | Preserve temporary hosting preparation and upload tests; review Azure startup settings separately |

## Completed public UI cleanup milestone

**Approved by the user and completed locally on 20 October 2026.**

Removed the Admin sign-in link, route and template. Updated Contact Us, Privacy,
FAQ, About Us and footer wording, preserving branding/layout/CSS and upload handling.
Contact stays disabled with no form submission or simulated delivery. The separate
static preview now carries a persistent historical notice and is not served by Flask.

All 13 local test methods passed with ResourceWarning treated as an error. Tests
verify the removed route returns 404, no staff links appear, contact POST stays 405,
preview is outside Flask, and upload boundaries/cleanup regressions still pass.
Browser inventory exposed no browser, so desktop/mobile rendering and keyboard
checks could not be performed. CSS and logo assets are unchanged. No Render CLI,
credential environment variable or dashboard browser was available; deployment and
live settings are unverified. See [manual update steps](Render_Update.md).
No dependency installation, Azure provisioning or Final source-document changes.

## Later agreed stages

1. **Local processing preparation:** specify schema/migrations, session ownership,
   status transitions and duplicate handling; implement testable parsing/matching
   rules and curate 30-50 real reviewed postings with source/record IDs. Use at least
   ten consented or purpose-written resumes and known answers; test scanned PDFs,
   missing values, overlapping dates, missing requirements, threshold/tie ordering,
   no/fewer/more-than-five matches and encrypted/unsupported files. Do not label local
   fixtures as Document Intelligence integration evidence.
2. **Primary cloud proof after approval:** ARM JSON in Canada Central; verify web
   and Functions sharing B1, Always On, queue triggers, managed-identity host storage,
   firewalls, SQL identity access and exact-file clean-scan gating before standby.
   First validate subscription SKU support and actual prices within the same $200
   lifecycle budget. Review Gunicorn port/bind, worker/thread count, memory, timeout,
   logging and startup for Azure; `render.yaml` remains Render-specific.
3. **Full Final topology after proof:** Canada East standby and global services,
   separately configured SQL servers and broad Database Admin permissions, compatible
   secrets, least service permissions, private Boards transfer and released-only
   support attachment access. Test Helpdesk denials for SQL/quarantine/resumes and
   Database Admin administrative access on both servers. Verify positive and negative
   session ownership, CSRF, expiry, cleanup, telemetry exclusion and support deletion.
4. **Operational validation:** all blocked scan states, exact-version correlation,
   late events, duplicates, bounded retries/poison queue, quota refusal and alert
   delivery. Measure five concurrent sessions: latency, queue age, failures, memory,
   DTUs. Reforecast before a short manual two-instance test; autoscaling stays off.
5. **Recovery and closure:** lock/approval, website-only versus regional failure,
   planned versus forced SQL switch with loss acceptance, all-origins-unhealthy
   refusal, gate/readiness, compatible sessions and controlled failback. Measure
   the 60-minute recovery and five-minute SQL-loss objectives, including operator
   response. Export sanitised evidence/costs, remove authorised locks, tear down
   within budget/days and record any remaining backup/soft-delete retention.

## Release and evidence rules

A successful file-validation message is not successful extraction or matching.
A SQL receipt is not successful Boards transfer, and neither proves an email reply.
A passing readiness unit test is not an Azure recovery drill. Record commands,
expected/actual results, environment, dates and limitations with each milestone.
Rendered desktop/mobile and keyboard checks are still required; local route tests
do not prove layout. No live deployment URL was verified by this task.

Render remains a temporary synthetic-file demonstration. Keep the upload fix,
tests, pinned Linux Gunicorn and production-server preparation. No live Render
billing state is asserted. Do not migrate Render settings blindly to Azure.
Budget alerts cannot enforce the $200 ceiling; every chargeable test counts toward
it and the 30 deployed-day maximum. The selected main paid window is 21 days,
subject to validated costs and dates.

## Proposed Contact Us form limits and shared banner

Local public UI update, 20 October 2026: all public pages include one shared
`_graduate_banner.html` below navigation. The CTA always links to `/#resume-upload`.
The existing campus image, disclosure, responsive menu and banner proportions remain.

The disabled Contact Us preview now proposes a required message of at most 2,000
characters, a linked limit label and polite live character counter. Required category
choices: General enquiry; Resume upload issue; Job matches or results; Website or
technical issue; Privacy or data concern; Feedback or suggestion; Other. Up to two optional
PDF/PNG/JPEG attachments are shown, at most 5 MB (5,242,880 bytes) per file.

Attachment count/types now match the Final proposal: two PDF/PNG/JPEG files,
5 MB each. The earlier single-file DOCX-inclusive layout is superseded. Categories
and message length remain approved UI limits. The Final source and architecture
reference remain unchanged.

The entire fieldset stays disabled, no form submits, Contact POST remains 405,
and no attachment is selected, accepted, stored or scanned. The counter script only
updates text locally; disabled fields prevent normal input. No support integration
or successful malware scanning is claimed. Future submission must enforce message,
category, file count, size, extension, signature and safe structure server-side,
with consistent character-count semantics, independent of browser hints. The Final
authenticated exact-file malware-scan gate must block all non-clean/pending/failed/
timed-out/unscanned states before processing or attachment release. Attachment signatures and content must be checked; an accept attribute is not
validation. Retain the Final support receipt, transfer, permissions and retention
requirements. Do not enable this preview merely because client limits are present.

## Production UI milestone

Public production templates replace the previous local-preview-only layouts.
The uncommitted preview runner/fixtures were removed. `/processing`, `/results`
and `/analytics` are now wired with unavailable defaults; no backend state or
fictional data is inferred. Contact remains disabled and uploads remain file-format
checks with cleanup, without redirecting to a fake processing flow. Public wording
now addresses users; development/provider limitations live in documentation.

See [production data contracts and privacy release gates](Production_UI.md).
The original regression suite plus presentation/data-gate tests pass (20 methods).
Scoring, extraction, SQL/session persistence, worker/polling, support submission,
malware scanning, privacy enforcement, aggregate measurements and Azure verification
remain outstanding. The approved appearance and Final architecture are preserved.
No dependency installation, provisioning, deployment, commit or push is authorised.

## Backend milestone update — 21 October 2026

The earlier validation-only and dependency restrictions above are historical. The user approved offline Azure-targeted backend implementation and necessary dependencies. See [current implementation, policies and evidence](Backend_Implementation.md). Fifty tests pass locally; actual SQL/Azure behavior remains unverified. No spreadsheet dependency or seed records are introduced. The production appearance and architecture are preserved; provisioning/deployment/commit/push remain paused.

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

## Bounded parser milestone — 22 October 2026

[Bounded parser](Bounded_Parser.md) records separated extraction/relevance/scoring,
common headings/date patterns, automated evidence and limitations. The 20-category
catalogue remains paused and inactive. Representative-resume evaluation is a later
improvement, not a deployment prerequisite. Real Azure verification, budget and
owner-only provisioning approval remain separate requirements.

## Per-job relevance configuration — 22 October 2026

Mechanism and isolated automated checks are complete; see
[Job experience rules](Job_Experience_Rules.md). Remaining real rule approval is
job-data preparation, not missing parser implementation. No collected records or
catalogue phrases were activated. Missing rules preserve the scored experience
component as unknown. SQL/identity/service verification remains owner-run later.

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


Owner follow-up: [exact proof, early erasure and recording procedure](Owner_Proof_Closeout_and_Recording.md)
now prepares the remaining operator path. Working targets: November 20 submission,
November 22 completed cleanup; formal deadline December 12. No automatic teardown.
Actual pricing, expiry, runtime/SQL/security/cleanup verification still precede release.
