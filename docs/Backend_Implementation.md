# Azure application implementation — 21 October 2026

## Authority and evidence boundary

The supplied Final proposal and corrected architecture, summarized in Architecture_Final.md, remain authoritative. No source document or topology changed. This implementation uses Azure SQL, private Storage/Queue, Defender/Event Grid, Document Intelligence Read, Functions and private Boards. There is no runtime local database, mock service mode, spreadsheet dependency or seeded application data. Database Admins will maintain reviewed postings through SSMS. Azure provisioning remains paused: $200 total lifecycle budget, maximum 30 deployed days, manual scaling only.

Implemented locally: weighted matching, bounded document inspection, conservative structured parsing, signed anonymous sessions/CSRF, ownership and expiry checks, parameterized transactional repository operations, processing leases, exact-file scan correlation, support validation/durable-receipt contract, outbox retries, cleanup preparation and real-adapter integration. Public pages remain unavailable without configuration. No successful processing or receipt is inferred from missing data.

Prepared, not verified against Azure: SQL scripts/permissions, managed-identity connections, Event Grid authentication/delivery, Defender event schema, Read extraction, queues, private attachment access, Boards permissions/transfer/deletion, hourly cleanup, regional gates and controlled recovery. Unit tests use isolated test adapters only; SQL syntax, locking and permissions still require Azure SQL execution tests. No cloud calls or migration execution occurred.

## Approved matching policy

Use exact fractional scores: skills 60%, relevant completed experience 25%, completed education 15%. Remove components without job requirements and renormalize. Unknown candidate values contribute zero for required components and remain flagged. Explicit zero required months scores 100%. Exclude unscorable postings; qualify on raw overall >=60, return at most five. Sort unrounded overall descending, then unrounded skills descending, then stable internal Job ID ascending. Employer Job ID is separate and may be absent or duplicated. Round only display values.

Skills comparison is case-insensitive with trimmed/collapsed whitespace. Preserve punctuation and versions (C, C++, C# remain distinct). No semantic aliases or inferred proficiency. Preserve original wording in explanations. The reviewed configurable alias table starts empty; required and preferred skills stay separate.

Compare explicit completed education only. Bachelor < Master < Doctorate/PhD; higher degrees meet lower minimum degrees. Secondary, certificates, diplomas, advanced diplomas, associate degrees and postgraduate certificates/diplomas remain distinct. Honor posting alternatives. Do not infer Canadian equivalence, field of study or equivalent work experience. Missing/ambiguous information stays unknown.

Month-level elapsed experience is (end year-start year)*12 + end month-start month, without an extra end month. Same month is zero; Jan 2020–Jan 2022 is 24. Present uses the UTC processing month, excluding its partial month. Merge overlaps. Preserve source date strings and mark month-derived values. Invalid/ambiguous dates stay unknown.

The conservative parser recognizes recorded job skill spellings and explicitly labelled completed education. It does not yet understand arbitrary resume prose. Relevant experience requires reviewed relevance-term mappings; none are invented by default. Unrecognized information stays unknown. This limitation must be tested with reviewed representative resumes before release; it can reduce match recall substantially.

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

Render YAML and gunicorn.conf.py remain Render-specific. No deployment was made. Do not enable this Azure backend through temporary Render configuration.

Dependencies: pypdf/Pillow inspect documents/images; Azure Identity supplies managed identity; Blob/Queue/Read/Functions SDKs implement existing Final services; pyodbc connects SQL with parameters; requests calls Boards; itsdangerous signs sessions/CSRF. Existing Flask/Linux Gunicorn remain. openpyxl was used only for read-only inspection and is not a runtime requirement.

## Remaining decisions and release gates

- Approve experience relevance mappings and representative completed-education extraction examples; no semantic policy is guessed.
- Agree aggregate analytics public scope, reporting window, suppression and refresh. Only explicit completed/failed count calculations are prepared; the public analytics route remains unavailable.
- Configure Boards work-item type/reference field and closure synchronization; verify unique/double-delivery behavior and reconcile ambiguous remote writes.
- Validate DOCX Read billing units/page reservation, scan quotas including copies/retries and cross-region recovery accounting. Conservative local reservations do not prove provider billing limits.
- Verify privacy contacts, all retention/deletion claims, telemetry exclusions and provider backups before release. Recovery locks/gates are prepared; an approved operator runbook/CLI orchestration, alerts and failover drills still require implementation/verification. No recovery capability is claimed.

## Checks and next Azure milestone

81 automated unittest methods pass, including existing upload limits/stream cleanup, UI contracts, matching, normalization, document bounds, CSRF/ownership/expiry, scan/lease gates, parameterized SQL commit/rollback contracts, receipt idempotency, worker and outbox failures. SQL tests use test doubles, not an emulated database. No real resume, job, result or analytics fixture is loaded into runtime. Browser appearance and live Azure behavior are unverified.

First proposed Azure milestone, after explicit provisioning approval: validate current costs and shared-B1/identity-based Functions prerequisites against the unchanged budget, then establish the primary secure upload-to-scan path with writable SQL and closed public serving gates. Verify exact-file authenticated clean/blocked/late events, permissions and deletion before enabling extraction or visitor submission. Keep East closed; add and drill controlled recovery before public release. This is a proposal only; no resources have been created.

## Offline correction milestone

See [corrections, evidence and remaining decisions](Offline_Corrections.md) and
[deployment, recovery and retention procedures](Azure_Runbook.md). These supersede
earlier missing-script and all-or-nothing configuration notes above. SQL, scan-inbox,
lease, closure, poison and telemetry corrections are implemented offline. ARM JSON
and guarded CLI procedures are prepared; they have not been validated by Azure.
No source document, approved public appearance or selected topology changed.
