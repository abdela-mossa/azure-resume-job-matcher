# Database corrections and ordered deployment checklist

Current Final6 baseline: 14 tables including SchemaVersions, eight SQL foreign keys,
full migrations 001–013, and two S0 databases with independently verified GRS,
seven-day PITR and disabled LTR. Owner-led Azure implementation remains paused.
See Azure_Runbook.md and SQL_Restore.md.

Initial record dated 22 October 2026. Offline preparation only: no SQL Server execution, Azure calls,
posting population/activation, deployment, commit or push has occurred.

## What changed

- `SaveReviewedJob` explicitly rejects absent/null/blank/non-string/duplicated or
  inconsistent internal IDs, including exact-case/length mismatches. Employer IDs
  remain optional. Metadata and requirement structures are validated; unknown
  requirements stay explicit null, and complex unsupported requirements are not
  flattened. SQL structural validation is not semantic approval of a real posting.
- New jobs default to inactive, including through application maintenance access.
  `@Active=NULL` preserves an existing job's activation status and inserts a new job
  inactive. `@Active=0` explicitly deactivates. `@Active=1` explicitly activates.
  Saving an already active job requires renewed requirements/current-availability
  attestations too; failure rejects the edit without deactivating the existing row.
  Active saves require all four requirement fields, allowing explicit null for
  unknown values. Missing/draft relevance rules still follow approved unknown
  scoring; the procedure invents no relevance mapping or new scoring requirement.
- Completed outbox work is purged only after its parent upload/case is gone, its
  lease is clear, and no unfinished work for the same aggregate remains. Cleanup
  consumes blob/Boards deletion acknowledgments before deleting parents, then
  purges completed work in the same transaction. It never purges unfinished work
  or completion evidence needed by live parents or related unfinished work.
- WorkerFailures policy is approved: purge acknowledged incidents seven days after
  acknowledgment; never automatically purge unacknowledged incidents. Detach
  UploadId when its upload is deleted, its resume expires or the associated support
  deadline is reached. Remaining opaque reference/timestamps carry no resume/profile
  contents. Acknowledgment means staff have completed incident handling. IT investigates;
  an authorized Database Admin records AcknowledgedAt in SSMS only after confirmation.
  No public acknowledgment control or automatic acknowledgment is added.
- Expired session CSRF tokens are cleared. Expired Sessions rows still referenced
  by support cases retain their ownership hash/timestamps for support integrity,
  not resume access. Profiles/results expire separately after 24 hours. This is
  not a promise that every Sessions row physically disappears at 24 hours.
- Matched ScanInbox metadata is removed at resume expiry/acknowledged blob deletion;
  uncorrelated receipts are bounded to 24 hours instead of 48. Original exact-file
  authentication/correlation, duplicate detection and clean-scan gate remain.
- Legacy ScanEvents has no runtime insert/query consumer; its only runtime reference
  was obsolete cleanup SQL, now removed. Migration 009 refuses nonempty tables or
  unexpected SQL dependencies before dropping it. Historical 001/002 still define/
  grant it before 009 removes it: do not skip historical migration steps.
- No speculative indexes or extra application relationship tables are added.

## Ordered owner-run checklist: fresh database

Do not execute during offline preparation. Keep serving/worker gates closed and
review current costs/remaining lifecycle allowance before any later Azure operation.
Database Admin uses the writable endpoint/listener, Entra authentication and a tool
supporting `GO` batch separators (SSMS). `GO` is a client separator, not T-SQL; do
not send a whole multi-batch script through one pyodbc execute call.

1. Verify approved subscription/regions, Entra Database Admin group on BOTH servers,
   restricted network paths, Linux/ODBC package prerequisites, managed identity IDs,
   alert recipients and current budget forecast. Do not use broad Allow Azure services.
2. Verify target database and privileges, serving/worker gates, sanitized restore/
   rollback procedure and no concurrent schema work. No migrations run at app startup.
3. Apply **001_initial.sql**: initial schema, inactive job default, disabled recovery
   singleton and SchemaVersions version 1. It temporarily defines legacy ScanEvents.
4. Apply **002_permissions.sql**: web/worker roles/grants and version 2. Populate real
   users/role memberships separately; Helpdesk receives no SQL access. Existing later
   evidence DENY permissions must remain effective when this script is reapplied.
5. Apply **003_save_reviewed_job.sql**: corrected procedure and version 3. It includes
   `GO`; verify full procedure definition and parameters, not just a version row.
6. Apply **004_attachment_constraints.sql**: original-attachment trigger and version 4.
   Verify UPDATE OUTPUT INTO behavior against the real trigger later.
7. Apply **005_offline_corrections.sql**: scan inbox, incidents, leases and version 5.
8. Apply **006_approved_support_stages.sql**: approved stages/protected evidence and
   version 6. Resolved maps to In progress; retain existing first-closure deadlines.
9. Verify READ_COMMITTED_SNAPSHOT is enabled before **007_job_analytics.sql**, which
   creates the empty controlled category list/columns/index and version 7. No labels
   or postings are seeded. This script checks RCSI; it does not enable it for you.
10. Apply **008_support_reconciliation.sql**, including ALL `GO` batches: history
    receipts, independent cursor, evidence procedure and permissions. Version 8 alone
    cannot prove subsequent procedure/permission batches completed. Review legacy
    Closed cases without fabricated evidence or a retention extension.
11. Apply **009_database_completion.sql**: checks versions 1–8 and corrected procedure
    presence, replaces the Active default without updating existing Active values,
    refuses unexpected ScanEvents records/dependencies, drops the empty legacy table,
    and records version 9. If refusal occurs, preserve data and investigate; do not
    manually empty the table to make the migration pass.
12. Apply **010_scan_lifecycle.sql**; refuse unknown legacy scan lifecycles.
13. Apply **011_jobs_details_salary.sql**; rename only Jobs.Payload, preserve JSON,
    add nullable decimal salary columns and validate the new maintenance parameters.
14. Apply **012_job_authority.sql**; compare duplicate metadata/salary and JobSkills,
    refuse unique/conflicting data or unexpected dependencies, replace the procedure,
    strip only reconciled duplicate JSON properties and safely remove JobSkills.
15. Apply **013_file_authority.sql**; validate exact URI/name and released identities,
    migrate SourceUploadId links and retire duplicated file columns transactionally.
16. Inspect actual schema, defaults, constraints/function, roles, procedures, triggers
    and all versions 1–13. Expected final count: 13 application/operational plus
    SchemaVersions = **14 tables, eight SQL FKs**. Verify live rollback/rerun,
    ownership, concurrent release registration and deletion acknowledgment behavior.
    A successful static test is not a migration result; preserve conflicting data.
17. Configure actual identities, endpoint/listener, same protected signing secret,
    regional service settings and verified readiness dependencies. Enable only the
    authorized restricted proof. Support stays off until actual Boards state mapping,
    Basic-slot availability, effective deletion permissions, released-file access and
    Gmail/retention responsibilities are verified. Never set verification flags to
    bypass checks. Add/drill the East replica and controlled recovery before release.
18. Database Admin reviews 30–50 launch jobs, real current availability, full source
    requirements, approved education policy, exact skills and job-specific relevance.
    Keep complex records inactive until representation is agreed. Populate the empty
    analytics controlled list separately and assign reviewed category/country values.
    Collection remains uncapped; retain all 128 collected records. No workbook runtime
    dependency or automatic posting activation is introduced.

## Existing database upgrade

Keep gates closed. Inspect actual applied objects/versions and back up under the
approved retention rules. Do not blindly rerun 001 or already applied ALTER migrations.
Reapply updated **002, 003 and 004** so their actual execution is recorded as versions
2/3/4 if absent; this records reapplication time, not invented original timestamps.
They are prepared for reapplication. Verify roles/grants, the full corrected job
procedure and trigger; version rows alone are insufficient. Apply missing 005–008
in order, including the procedure/permission batches after `GO`, then 009. Preserve
existing Active values and unexpected ScanEvents records. Test this upgrade path
on SQL Server before relying on it; no live execution is claimed.

## Maintenance procedure use (no real records supplied)

`@RecordId` and payload `job_id` must be exactly identical stable internal strings.
The procedure takes a wide input parameter so overlength IDs can be rejected before
column truncation. `@Active=NULL` is the default; it never activates a draft.
To activate or retain an active posting while editing, Database Admin supplies
`@RequirementsReviewed=1` and `@AvailabilityVerified=1` only after actual review.
For deliberate activation also supply `@Active=1`. Do not use those flags to bypass
review. Required/preferred distinctions and missing values remain explicit. All
unrepresentable complex requirements stay collected and inactive. Required skill
rows and job JSON are saved transactionally; analytics columns are maintained
separately and are not overwritten by this procedure.

## Operator/query scripts are NOT migrations

- `operator_serving_gate.sql`: refusal-by-default region gate after actual verification.
- `operator_support_reply_evidence.sql`: Helpdesk-to-Database-Admin evidence handoff;
  invokes the procedure from 008. It never closes/backdates a case or resets retention.
- `analytics_counts.sql`: read-only aggregation reference, no schema or seed data.
- `scripts/maintenance.py`: separately authorized operator mail-confirmation/original-
  region cleanup; no automatic Gmail integration.
- Deployment/recovery scripts and ARM files are prepared instructions only. Owner
  execution requires the separate approved runbook, current costs and private inputs.

## Retention conflict handling and operational content

Outbox writes contain only operation IDs, file name/URI/ETag/container provenance or
Boards item ID; they never serialize resume text, profiles, matches, messages or
email addresses. WorkerFailures contains opaque incident/upload IDs and timestamps,
not the poison message body. Do not expand these payloads with personal content.

Required retry/deletion evidence cannot be erased merely to claim deadline success.
Unfinished resume work after expiry or orphaned work older than 24 hours contributes
to the existing `outbox_failures` alert signal; overdue support retains the day-29
retention warning. If external deletion cannot finish, escalate before the deadline.
This is a retention conflict, NOT permission to retain indefinitely. Cleanup retries
and alerts are not proof of actual deletion. Never fabricate acknowledgments.

An authenticated scan received after its SQL parent was already deleted may be
uncorrelated; its 24-hour inbox TTL runs from receipt, not original session creation.
Without a surviving ownership record, current code cannot reconstruct the original
expiry reliably. This late-orphan metadata edge remains a release risk requiring
owner review of actual delivery/retry windows and a narrowly scoped solution if
observed/required; do not silently claim a strict original-session erasure guarantee.
Normal matched resume receipts are removed on expiry/deletion. No new Azure service,
permissive scan bypass or long-lived content-bearing tombstone is introduced.

Support-linked SessionHash/timestamps are support ownership metadata under the
case lifecycle. They must not retain expired resume profiles/results; the CSRF token
is scrubbed at expiry. If policy instead requires deletion of every session ownership
hash at 24 hours, that conflicts with current support FKs and needs an explicit
retention decision rather than a silent schema redesign. Backups/soft delete, Gmail
Trash and permanent Boards deletion still need live operational verification.

## Manual Boards follow-up relationship

Helpdesk creates a new case with only newly supplied content, then manually links
its Boards item to the original item using the relationship confirmed for the actual
private project. Do not choose an unconfirmed process/relation name. Record the
reviewed display/reference name and direction in the operator configuration example
`config/support-followup.example.json` (not consumed by runtime; manual-only).

If the original has already been deleted, do not recreate it, copy its old content,
retrieve it from backups or block the new case on a missing relationship. Record a
minimal non-content staff note if needed under approved operating policy. A manual
link never authorizes a retention extension or content copy. Before deleting the
original, verify the selected Boards relation's behavior: remove that relation only
if needed to allow permanent deletion; keep the new case and its own lifecycle.
Runtime transfer creates/looks up only the current case marker and does not traverse
follow-up links. There is no automatic linking/Gmail integration and no SQL link table.

## Historical Planning & Architecture handoff after 009

The intermediate historical schema after 009 had **14 application/operational tables plus one migration
tracker (15 logical tables)**, replicated to the two regional S0 databases through
the unchanged manually controlled failover group. Legacy ScanEvents is removed only
when empty and dependency-free; authenticated ScanInbox remains. Jobs default to
inactive, internal IDs are explicitly validated and activation requires actual
requirements/availability review. Completed outbox work is removed after dependent
cleanup; acknowledged incidents expire seven days after acknowledgment and expired
upload links are detached. Support follow-ups use manual Boards relationships with
no copied content, recreation or retention extension. Support ownership metadata
is distinct from expired resume profiles/results. Live SQL/permissions/deletion and
late-orphan scan-retention risks remain verification/review items. Approved UI,
The historical funding comparison in that review was $200; current planned funding is CA$283.31. The 30-day maximum and provisioning pause remain.

## Historical offline verification result after 009

158 automated tests pass, including existing upload/security/presentation/matching/
reconciliation regressions and focused maintenance/retention/migration contracts.
`pip check` reports no broken requirements and `git diff --check` passes. The inventory
and embedded ER diagram listed 15 intermediate tables at that milestone (historical CREATE definitions minus
the guarded DROP). SQL checks are static/cursor doubles, not execution on SQL Server.
No dependency, speculative index, public UI or Final source document changes were made.

## Historical migration 010 implementation record

The two remaining offline gaps above are corrected in section 8 of
[Completion_and_Database_Review.md](Completion_and_Database_Review.md). At that intermediate milestone the sequence was 001–009 followed by **010_scan_lifecycle.sql** with
gates closed. It requires versions 1–9 and an empty legacy ScanInbox; it refuses
unknown existing receipt lifecycles instead of guessing new expiry values. Inspect
the new required ExpiresAt column and version 10; table count remains 15.

Files now carry signed original lifecycle proof from their first write. Valid early
receipts use that fixed short scan bound; expired/unknown proof is not persisted.
No receipt-time TTL, upload recreation, new retention window or new table is added.
Supported Boards permanent-delete/recycle verification and effective read/delete
permission checks handle lost outcomes fail-closed. Unprovable missing/hidden cases
remain unacknowledged, not automatically declared deleted. Actual API semantics,
identity rights, clock/ETag/metadata behavior, migration execution and physical
cleanup remain live verification. Follow-up relationship configuration stays manual
and unconfirmed. Budget, Final topology and all prior pending work are preserved.

Latest bounded-correction suite: 184 passing automated tests (isolated only).
Historical intermediate state after 010: 15 tables. This is not the current inventory;
after the complete 001–013 sequence there are 14 tables including SchemaVersions and eight SQL foreign keys.

## Historical migration 011 implementation record — 24 October 2026

After the complete 001–010 sequence and object/version checks, apply
[011_jobs_details_salary.sql](../sql/011_jobs_details_salary.sql) with gates closed,
then deploy the matching application version. The atomic upgrade renames only
Jobs.Payload to JobDetails, adds four nullable salary columns and replaces the
maintenance procedure with @JobDetails and explicit optional salary parameters.
Do not reapply historical 003 after 011. No JSON is rewritten/backfilled and existing
Active values/records are preserved. [Jobs_and_Salary.md](Jobs_and_Salary.md) supplies
full validation/display contracts and live verification steps. Salary is employer-
supported, optional and informational; matching rules are unchanged. Count remains
15 tables in that historical 011 intermediate state; current deployment requires 001–013,
14 tables including SchemaVersions and eight SQL foreign keys. No live SQL execution occurred.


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
