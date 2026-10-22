# Offline corrections and deployment preparation

Updated 21 October 2026. This note supersedes the earlier readiness findings where
the code has now changed. Nothing here establishes live Azure readiness.

## Source comparison completed before editing

Read the complete Final proposal body/tables and Final submission body, extracted
both PDF pages, and visually inspected the PDF's architecture diagram. No earlier
draft was used. The DOCX and PDF submission descriptions agree with the proposal:
two shared Linux B1 plans, two S0 databases with a failover-group listener, independent
regional Storage/Queue/Read services, authenticated exact-file scanning, four staff
groups, no public administrator dashboard, operator-controlled recovery, and the
$200 total/maximum 30 deployed days/manual-scaling limits. No topology conflict was found.

Authoritative source files, unchanged:

| File | SHA-256 |
|---|---|
| `D:/GBP/WIP/Resume Scanner/Proposal/Final/Emerald_Project_Proposal_Final.docx` | `05208adc4548e8cf625e2b86ce7afcff193a80e11749ac1dd3e8e22c7ef3e960` |
| `D:/GBP/WIP/Resume Scanner/Prof Ali/Final/Emerald_Professor_Submission_Final.docx` | `9cf3793097d1a75c024c0d962750c0b6f69535626dd230900e9ad16e2dc55e89` |
| `D:/GBP/WIP/Resume Scanner/Prof Ali/Final/Emerald_Professor_Submission_Final.pdf` | `0c0443eb6185a3a54917cd2a9eabda87df65954ec1378dded4d19407aa20a57e` |

The old `Emerald_Architecture_Final_Corrected.pdf` path is superseded by these
newly identified authoritative submission files. Repository reference paths are
updated; the supplied source documents are not edited.

## Explicit user-approved amendments

The proposal's integration-identity Stakeholder wording needs a later approved
source update. The user now approves Basic access for both regional Functions
managed identities, subject to verifying two remaining free Basic slots. Preserve
the three planned staff Basic assignments. Purchase no licenses. Basic access is
not deletion authorization: give only necessary work-item/query/edit and permanent
deletion permissions in the private support project, not broad organization or
Project Administrator membership. Effective permissions and actual free slots
remain release blockers. Microsoft documents Stakeholder's permanent-deletion
restriction in its [Boards deletion guidance](https://learn.microsoft.com/en-us/azure/devops/boards/backlogs/remove-delete-work-items).

See the [Boards access amendment](Boards_Access.md) for the scoped permission plan
and required release evidence for both regional identities.

The original case must be deleted within 30 days of its FIRST closure. Reopening
never resets the deadline. Flag reopened cases for Helpdesk; follow-up work uses a
new linked case with its own lifecycle. Do not automatically copy old messages or
attachments. A fresh submitted request creates its own durable SQL receipt; staff
link cases in Boards. Do not create an untracked Boards-only follow-up and assume
SQL retention manages it. The `RetentionHold` column is a historical technical
name: it flags follow-up attention, and DOES NOT prevent or postpone deletion.

## Corrections and evidence

| Area | Correction | Evidence boundary |
|---|---|---|
| Trigger-compatible SQL | All `UPDATE ... OUTPUT` statements against Uploads use table variables and `OUTPUT INTO`. NOCOUNT avoids intermediate row-count results. | Static statement checks and transactional doubles; no SQL engine execution. |
| Early scan results | Authenticated events commit to ScanInbox without an Uploads foreign key. The worker reconciles pending rows each minute (status reads also enforce the ten-minute deadline), covering originals and released copies registered later. | Early/duplicate/conflicting/blocked/late-event contracts tested with doubles. |
| Exact-file identity | Strong ETags are canonicalized without changing their case or version. Binary URI/ETag comparisons remain exact. Conditional SDK reads and hashes protect changed files. | Real Defender/SDK ETag and event authentication remain Azure checks. |
| Service authority | Only the worker can insert scan evidence or set Clean. The web role just registers uploads; it cannot forge scan release through the new inbox. | Prepared SQL grants, not effective Azure permission evidence. |
| Durable acknowledgment | Event Grid invocation succeeds only after inbox commit; database failures propagate for delivery retry. Subscription preparation includes bounded delivery retry and a protected dead-letter container. | Delivery/dead-letter replay/authentication unverified. Never trust a locally supplied event body. |
| Outbox ownership | One item is claimed at a time. Renew, acknowledge, retry and defer require its current token and unexpired lease. RCSI-compatible READPAST preparation is included. | SQL doubles test rejected stale leases; actual concurrent SQL workers remain unverified. |
| Boards closure | Polls authenticated item history and checks its application reference. Uses recorded state-transition times and revision guards, not polling time. Final state names work directly; other names require approved mappings. | Adapter/history/unknown-state tests; no Boards calls. |
| Retention | First closure is preserved. Cleanup begins on day 27, leaving 72 hours for retries; day-29 outstanding records alert. Metadata deletion waits for attachment/case acknowledgments AND operator-confirmed Gmail deletion. | Timing/query/lifecycle tests are not proof of effective deletion. |
| Original-region cleanup | Cleanup payloads preserve the original blob URI. Cross-region mismatches fail closed rather than acknowledging a deletion in the wrong account. | Operator reconciliation is needed after regional recovery; no replication is implied. |
| Poison work | Persist an ID-only incident and failed state before acknowledging poison work. Malformed bodies never enter logs or incident content. | SQL-unavailable failure propagates; cloud poison/retry/alert delivery must be tested. |
| Measurements | Numeric duration, queue delay, completion/failure, waiting/outbox/retention/poison counts and metadata-only standby observations. No names, emails, files, text, session values or secrets. | Unit log contracts and prepared KQL/alerts only. |
| Component configuration | Core UI/SQL, scan, queue, resume and support/Boards validation are separate. Adapters initialize lazily. Support defaults off and cannot be enabled without release-access verification. | Configuration isolation tests; no bypass or fake verification values. |
| Parsing | Strict month names, UTC Present endpoint, overlap regressions, explicit negative-skill exclusion and whitespace handling. DOCX limits include headers/footers/other Word text parts. | Isolated fixtures only; this is still conservative parsing, not general resume understanding. |

Remote operations remain at-least-once. A stale worker cannot acknowledge a new
lease, but Azure transactions cannot atomically encompass a Boards API call.
Marker lookup, first-attempt-only creation and operator reconciliation prevent
blind duplicate creation after an ambiguous outcome. Verify suspension, timeout,
double-delivery and lease-loss scenarios before enabling support.

Migration `005_offline_corrections.sql` follows 001-004. Stop old web/worker versions
and close gates before applying changes; do not mix old tokenless workers with the
new version. Migrations are never applied on application startup. None was executed.

## Remaining decisions and release blockers

1. Approve recorded experience relevance keys/phrases for reviewed job postings.
   No relevance mappings or job requirements are invented.
2. Parser improvements are implemented in [Bounded parser](Bounded_Parser.md).
   Broader/representative-resume evaluation remains later improvement work, not
   a deployment prerequisite under the explicit 22 October approval.
3. Public analytics conventions and implementation are complete offline. Approve
   actual controlled category values and review posting metadata; verify migration
   007, RCSI snapshots and effective SQL permissions later. See Job_Analytics.md.
4. Supply the actual Boards process/type/reference field and every actual state
   mapping except approved Resolved -> In progress. Unmapped transitions persist
   a review flag and remain retryable; other known closures/cases continue.
   See Support_Reconciliation.md for the completed offline evidence/lifecycle rules.
5. Verify both integration identities' free Basic slots and narrow effective rights.
6. Verify Canada East Read model/API/SKU availability and price. Earlier absence of
   retail meters was inconclusive; do not relocate extraction without a decision.
7. Approve actual backup/soft-delete retention settings, privacy contact information
   and operational Gmail delegation/deletion evidence. Key Vault's prepared seven-day
   soft-delete setting is a minimum technical choice for secrets, not a personal-data
   deletion guarantee. Storage/SQL recoverability and provider logs need verification.
8. ARM JSON and CLI preparation need Azure schema validation/what-if, network and
   identity tests. Linux Python/ODBC Driver 18 must be verified before paid proof.
   JSON parsing and resource assertions do not prove successful deployment.

## First Azure milestone revised

Before provisioning: review this diff; resolve the blockers needed for a restricted
resume proof, validate the deployment artifacts and Linux package offline, confirm
cost currency/tax/earlier spend and obtain explicit provisioning approval. Support
and public analytics need not be enabled for the resume proof.

Then propose a restricted Canada Central proof lasting at most 24 hours: one shared
B1 plan with web/Functions, S0 SQL, the existing regional Storage/Queue, Defender,
Event Grid, Read, Key Vault, outbound subnet/NSG and monitoring. Gates start closed;
actual permission and security evidence is required before opening any gate. Prove
SQL migrations, trigger compatibility, authentication, early/late scans, changed-file
denials, leases/retries, source deletion and session isolation. Do not populate sample
application jobs, profiles or results. Artificial inputs remain in isolated tests.

Previous public CAD rates implied about CAD 1.82 fixed primary cost for 24 hours
before tax, plus usage. Reserve CAD 5-10 for the proof inside the SAME $200 total;
this is a planning allowance, not a spending cap or refreshed quote. Recheck current
rates, actual remaining balance and subscription prerequisites before approval.
The 21-day main forecast and maximum 30 deployed days remain unchanged; the earlier
30-day CAD 210.12 tax-inclusive example is over budget and is not approved.

Export sanitized evidence and remove proof resources unless a separately approved
continuation is budgeted. Include all earlier proof costs, retries, copies, monitoring,
backup/soft-delete and teardown residuals. Budget alerts do not stop spending. Begin
teardown at predicted lifecycle cost $180; no automatic scaling or paid licenses.

See [deployment and recovery procedures](Azure_Runbook.md). Azure provisioning,
deployment, commit and push remain paused during this milestone.

## Final local checks

Boards history validation also rejects backwards transition timestamps even when
revision numbers increase. Equal timestamps remain valid in revision order. This
guards retention synchronization against inconsistent history without inventing
state mappings; isolated regressions cover both cases. Live Boards behavior still
requires owner verification.

81 unittest methods pass with ResourceWarning treated as an error. Existing upload,
UI, CSRF and matching regressions remain. Added checks cover early scan persistence,
original/copy reconciliation, blocked/late/conflicting/duplicate events, canonical
versions, stale leases, trigger-compatible statements, first-closure/reopen query
contracts, history mapping, independent-case synchronization, malformed poison data,
configuration isolation, bounded parsing, ARM resource/settings assertions and
recovery approval guards. These fixtures/doubles exist only in automated tests.

Dependency consistency passes without installing anything. Python sources and all
prepared JSON parse; PowerShell scripts pass parser checks. Default deployment,
package, publication, teardown, recovery and maintenance paths print preparation
only and make no Azure calls. No package was built or uploaded. The eight generated
ARM JSON files exactly match their checked-in generator. This is not Azure ARM
schema validation, SQL Server execution or a Linux hosting test. Approved UI assets,
navigation, templates and image are unchanged. Source-document hashes are rechecked.

The prepared web Blob role is scoped to quarantine only. Helpdesk reads only the
released-container scope under the clean-release condition; neither receives tag
write access. Functions remains the trusted scan/application authority. Verify all
actual inherited permissions and overwrites/version behavior before attachment release.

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
