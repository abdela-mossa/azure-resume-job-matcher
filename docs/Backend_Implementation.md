# Azure application implementation — 21 October 2026

Current owner-readiness alignment (26 October 2026): see
[Final4 comparison and staged owner checklist](Owner_Azure_Readiness_2026-10-26.md).
The approved working ceiling is CA$283.31 (displayed US$200 credit equivalent),
not earlier CA$200/CA$180 controls. CA$100 contingency is excluded from planned
funding; 30 deployed days and November 24 credit expiry are distinct limits.
Controls are approved: actual CA$100/175/225, daily review CA$15, inclusive lifecycle closeout CA$240. Historical notes below are
not evidence of live Azure verification; current fresh migration order is 001–013.


## Authority and evidence boundary

The supplied Final proposal and corrected architecture, summarized in Architecture_Final.md, remain authoritative. No source document or topology changed. This implementation uses Azure SQL, private Storage/Queue, Defender/Event Grid, Document Intelligence Read, Functions and private Boards. There is no runtime local database, mock service mode, spreadsheet dependency or seeded application data. Database Admins will maintain reviewed postings through SSMS. Azure provisioning remains paused: $200 total lifecycle budget, maximum 30 deployed days, manual scaling only.

Implemented locally: weighted matching, bounded document inspection, conservative structured parsing, signed anonymous sessions/CSRF, ownership and expiry checks, parameterized transactional repository operations, processing leases, exact-file scan correlation, support validation/durable-receipt contract, outbox retries, cleanup preparation and real-adapter integration. Public pages remain unavailable without configuration. No successful processing or receipt is inferred from missing data.

Prepared, not verified against Azure: SQL scripts/permissions, managed-identity connections, Event Grid authentication/delivery, Defender event schema, Read extraction, queues, private attachment access, Boards permissions/transfer/deletion, hourly cleanup, regional gates and controlled recovery. Unit tests use isolated test adapters only; SQL syntax, locking and permissions still require Azure SQL execution tests. No cloud calls or migration execution occurred.

## Approved matching policy

Use exact fractional scores: skills 60%, relevant completed experience 25%, completed education 15%. Remove components without job requirements and renormalize. Unknown candidate values contribute zero for required components and remain flagged. Explicit zero required months scores 100%. Exclude unscorable postings; qualify on raw overall >=60, return at most five. Sort unrounded overall descending, then unrounded skills descending, then stable internal Job ID ascending. Employer Job ID is separate and may be absent or duplicated. Round only display values.

Skills comparison is case-insensitive with trimmed/collapsed whitespace. Preserve punctuation and versions (C, C++, C# remain distinct). No semantic aliases or inferred proficiency. Preserve original wording in explanations. The reviewed configurable alias table starts empty; required and preferred skills stay separate.

Compare explicit completed education only. Bachelor < Master < Doctorate/PhD; higher degrees meet lower minimum degrees. Secondary, certificates, diplomas, advanced diplomas, associate degrees and postgraduate certificates/diplomas remain distinct. Honor posting alternatives. Do not infer Canadian equivalence, field of study or equivalent work experience. Missing/ambiguous information stays unknown.

Month-level elapsed experience is (end year-start year)*12 + end month-start month, without an extra end month. Same month is zero; Jan 2020–Jan 2022 is 24. Present uses the UTC processing month, excluding its partial month. Merge overlaps. Preserve source date strings and mark month-derived values. Invalid/ambiguous dates stay unknown.

The bounded parser separates factual extraction, reviewed relevance and scoring. It supports common section headings and clear month/year ranges while ambiguous information stays unknown. The 20-category catalogue remains paused/inactive. A representative-resume evaluation set is a later improvement, explicitly not a deployment prerequisite. See [Bounded parser](Bounded_Parser.md) for supported patterns and limitations.

## Database preparation

Apply versioned scripts in sql/ manually in order after review, using the writable failover-group listener. Never run migrations on web startup. Scripts prepare jobs/skills, sessions, uploads/scan evidence, profiles/results, support, transactional outbox, recovery controls and lifecycle quotas. SaveReviewedJob is an SSMS procedure for real reviewed postings; no records are included. Internal IDs must be consistent across the structured payload and SQL columns. Actual SQL execution/constraint/transaction/concurrency tests remain required.

The web/worker roles are prepared separately. Database Admins retain broad administration on both servers. Helpdesk has no SQL or quarantine access. Regional identities/firewalls and Entra administrators require separate configuration on both logical servers.

## Secure processing and support

Validate <=5 MiB; PDF <=5 pages, DOCX <=15,000 text characters. PDF inspection runs in a timed child process; Linux additionally bounds memory/CPU. DOCX decompression/XML and image sizes are bounded. These checks supplement, never replace, Defender.

Only the authenticated Functions Event Grid trigger may record a clean result for the exact stored URI and ETag before its ten-minute deadline. Topic matching alone is not authentication. Verify Event Grid system-key delivery and endpoint restrictions in Azure. There is no public HTTP scan callback or local bypass. Workers require SQL-confirmed Clean, current ownership/expiry, an exclusive processing lease, conditional ETag read and SHA-256 equality. Retries are bounded; queue bodies contain IDs only. Source deletion follows profile/result commit; cleanup retries deletion.

Contact validates seven approved categories, 2,000 characters, at most two PDF/PNG/JPEG files <=5 MiB each. Confirmation follows a committed SQL receipt only. Idempotency keys bind to fields and file hashes. An outbox transfers to Boards, with a configured custom reference field for duplicate lookup. Ambiguous create failures do not automatically recreate a case: operator reconciliation is required if lookup does not resolve delivery.

A released-container copy is a new file: it requires its own scan. Helpdesk reads must be denied until its independently confirmed clean result permits a release tag. Tags are an output access control, never scan evidence. Verify Azure Storage RBAC/ABAC for all access paths before setting EMERALD_RELEASE_ACCESS_READY=true; Helpdesk must have no tag/write permission or alternative broad read grant. If this cannot enforce the Final gate, leave submission disabled and resolve the access-control implementation before release.

Sessions/profiles/results deny access at 24 hours. Cleanup prepares external deletions and only removes dependent metadata after acknowledgments. Support closure must be synchronized to SQL for the 30-day cleanup rule; Boards history synchronization is now prepared with first-closure deadlines and reviewed state mappings. Delegated Gmail replies and permanent mail/Trash deletion remain staff operations requiring a verified runbook. Backups/soft-delete and restored expiry still require verification.

## Configuration and startup

See config/azure.env.example. Backend and serving gates default closed. Use the same strong signing secret via regional Key Vault settings; never commit secrets. Configure managed identity, writable SQL listener/database, private Blob containers/Queue, Read endpoint, exact Event Grid topic and private Boards organization/project/work-item type/reference field. No developer-credential fallback is used.

Deploy Flask with gunicorn --config gunicorn.azure.conf.py app:app after reviewing B1 memory/concurrency. Functions discovery uses root function_app.py and host.json on the same regional B1 plan with Always On. Install Microsoft ODBC Driver 18 in the selected runtime image; pyodbc alone is insufficient. Identity-based Functions host storage and queue settings need Azure permission validation. Keep standby queue processing disabled, serving gate closed and readiness 503 until authorized controlled recovery. Front Door uses HEAD /health/ready, 30-second probes and three of the last four successful responses; configure in Azure, not inferred from unit tests. Readiness checks writable SQL/region without paid scans/extraction.

Render YAML and gunicorn.conf.py remain Render-specific. No deployment was made. Use the same production application; no Render-only feature disabling or security bypass is permitted. Missing Azure dependencies return normal unavailable states.

Dependencies: pypdf/Pillow inspect documents/images; Azure Identity supplies managed identity; Blob/Queue/Read/Functions SDKs implement existing Final services; pyodbc connects SQL with parameters; requests calls Boards; itsdangerous signs sessions/CSRF. Existing Flask/Linux Gunicorn remain. openpyxl was used only for read-only inspection and is not a runtime requirement.

## Remaining decisions and release gates

- Job-specific relevance remains unknown without approved mappings; the 20-category catalogue stays paused. Representative-resume evaluation is optional later improvement, not a deployment prerequisite.
- Public job analytics conventions are approved and the SQL/data-access/route mechanism is implemented. Controlled category values and posting metadata need review; live SQL snapshot/permission verification remains. See [Job analytics](Job_Analytics.md).
- Configure Boards work-item type/reference field and closure synchronization; verify unique/double-delivery behavior and reconcile ambiguous remote writes.
- Validate DOCX Read billing units/page reservation, scan quotas including copies/retries and cross-region recovery accounting. Conservative local reservations do not prove provider billing limits.
- Verify privacy contacts, all retention/deletion claims, telemetry exclusions and provider backups before release. Recovery locks/gates are prepared; an approved operator runbook/CLI orchestration, alerts and failover drills still require implementation/verification. No recovery capability is claimed.

## Checks and next Azure milestone

127 automated unittest methods pass, including existing upload limits/stream cleanup, UI contracts, matching, normalization, document bounds, CSRF/ownership/expiry, scan/lease gates, parameterized SQL commit/rollback contracts, receipt idempotency, worker and outbox failures. SQL tests use test doubles, not an emulated database. No real resume, job, result or analytics fixture is loaded into runtime. Browser appearance and live Azure behavior are unverified.

First proposed Azure milestone, after explicit provisioning approval: validate current costs and shared-B1/identity-based Functions prerequisites against the unchanged budget, then establish the primary secure upload-to-scan path with writable SQL and closed public serving gates. Verify exact-file authenticated clean/blocked/late events, permissions and deletion before enabling extraction or visitor submission. Keep East closed; add and drill controlled recovery before public release. This is a proposal only; no resources have been created.

## Offline correction milestone

See [corrections, evidence and remaining decisions](Offline_Corrections.md) and
[deployment, recovery and retention procedures](Azure_Runbook.md). These supersede
earlier missing-script and all-or-nothing configuration notes above. SQL, scan-inbox,
lease, closure, poison and telemetry corrections are implemented offline. ARM JSON
and guarded CLI procedures are prepared; they have not been validated by Azure.
No source document, approved public appearance or selected topology changed.

## Latest approved policy amendments

See [Approved policy decisions](Approved_Policy_Decisions.md) for inactive relevance
mappings, approved analytics conventions, four support stages, explicit
Boards mappings and manual Gmail reply/completed-handling evidence. Migration 006
follows 001–005; the operator reply-evidence SQL reference is not a migration. New
tests cover relevant academic duties, overlap, skills-only exclusion and closure
evidence. SQL checks remain static/test doubles, never live SQL verification.

Current dataset location: the [Drive evidence review](Dataset_Relevance_Review.md)
corrects the earlier local-template-only observation. Twenty posting-backed
category/phrase proposals are documented and remain inactive. The reference is
not imported; runtime continues to read actual reviewed jobs from Azure SQL.

## Per-job relevance mechanism — 22 October 2026

Implemented [reviewed per-job rules](Job_Experience_Rules.md), an empty configuration
fragment and SSMS review instructions. Known required months remain in scoring
when a rule is missing/draft: candidate experience is unknown, scored zero and
flagged, not an omitted component. Explicit zero required months is unchanged.
The worker ignores the global catalogue. Real rules and posting activation remain
data-preparation tasks for the 30–50 reviewed launch postings; complex records stay
collected but outside active matching pending representation approval. No SQL
migration or new service is required for the existing job JSON payload field.

## Job analytics completion — 22 October 2026

[Job analytics](Job_Analytics.md) records migration 007, per-request consistent
SQL aggregation, Unknown/combined-country buckets and the UTC retrieval label.
No category values or posting records are seeded or activated. SQL migration 007
is independent of support migrations. Approved reconciliation is implemented
offline in [Support reconciliation](Support_Reconciliation.md); live SQL, identity
and Boards/Gmail operations remain unverified. No live SQL execution
is claimed by the isolated test doubles/static checks.

## Support reconciliation — 22 October 2026

Migration 008 prepares immutable-by-application event receipts, separate history
acknowledgments and the Database Admin evidence procedure. Premature closure now
commits its first-closure retention anchor and review flag instead of rolling
back the event. Subsequent valid closure cannot reset retention. Reconciliation
never gates day-27 cleanup. See [Support reconciliation](Support_Reconciliation.md)
for operator steps, concurrency design, tests and live verification requirements.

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

## JobDetails and optional salary — 24 October 2026

Migration 011 atomically renames Jobs.Payload to JobDetails, adds nullable salary
columns and installs the updated reviewed-job procedure. Runtime reads salary from
SQL columns and carries exact decimal strings into Results.Payload snapshots and
the actual result cards. Other Payload columns, scoring and retention are unchanged.
See [Jobs_and_Salary.md](Jobs_and_Salary.md); SQL execution remains unverified.


## Current storage authority after migrations 012/013 — 24 October 2026

Apply verified 001–011, then 012_job_authority.sql and 013_file_authority.sql,
with serving/worker gates closed, before this application version. Historical
scripts remain unchanged; do not reapply old SaveReviewedJob definitions afterward.
[Database_Redundancy.md](Database_Redundancy.md) supersedes earlier JobSkills,
duplicated JSON metadata/salary, BlobName and ReleasedUri/ReleasedETag guidance.
It includes refusal/reconciliation steps, current maintenance contracts, file retry/
scan/deletion boundaries and the Planning & Architecture handoff. The executable
final inventory/ERD is now **14 tables including SchemaVersions, eight SQL FKs**.
Jobs columns own current posting metadata/salary; JobDetails owns requirements and
nonduplicate details. Released-copy rows own their exact identity and scan lifecycle,
with application-only SourceUploadId links; names are derived from full BlobUri.
Results and deletion-task snapshots remain intentional. No SQL/Azure execution or
real data reconciliation is claimed. All live verification, retention deadlines,
controlled recovery, $200 lifecycle budget and 30-day maximum remain unchanged.


Owner follow-up: [exact proof, early erasure and recording procedure](Owner_Proof_Closeout_and_Recording.md)
now prepares the remaining operator path. Working targets: November 20 submission,
November 22 completed cleanup; formal deadline December 12. No automatic teardown.
Actual pricing, expiry, runtime/SQL/security/cleanup verification still precede release.
