> October 28 Final6 operational update: follow [Final6 alignment](Final6_Alignment.md) and [restricted SQL restore](SQL_Restore.md) for current naming, extraction, backup, diagnostics and cost verification. Earlier contradictory preparation notes below are superseded; they are not live evidence.

# Database storage authority — 24 October 2026

This bounded offline change follows the approved JobDetails/salary milestone.
No historical migration, Final source document, live database or service was changed.
The approved UI, architecture, $200 lifecycle budget, maximum 30 deployed days and
provisioning pause remain. No dependency or Azure service is added.

## Decisions and evidence

| Recommendation | Decision | Evidence and implementation |
|---|---|---|
| JobSkills | Accepted removal, guarded | No runtime reader/query uses it. The old SaveReviewedJob alone populates it from required_skills, omitting preferred skills and losing duplicate/order/case distinctions under its PK collation. Matching reads JobDetails arrays. 012 refuses removal if any relational skill is absent from the exact required_skills strings, or unknown dependencies exist. It never silently adds a skill, changes preferred to required, or chooses conflicting data. |
| Posting metadata in JSON and columns | Accepted consolidation into Jobs columns | The old procedure writes both; analytics uses relational Active/category/country, while matching previously used JSON metadata. 012 compares existing IDs/title/company/location/links/employer ID/date/optional activation before stripping only these duplicate JSON keys. Runtime assembles current jobs from columns plus requirements JSON. Unknown nonduplicate detail keys remain. |
| Salary in JSON and columns | Accepted consolidation into salary columns | 011 added the four nullable columns; 012 rejects conflicting old JSON salary rather than guessing/backfilling it. Python sends salary only as explicit procedure parameters; SQL rejects duplicate salary/active JSON input. SalaryProvided=0 preserves values, 1 explicitly replaces/clears them. No currency inference, annualisation or scoring change. |
| BlobUri versus BlobName | Adapted: retain full URI, derive name | Full URI is necessary for authenticated exact-file scan correlation and original-region provenance. Name alone could accidentally target storage in the recovery region. 013 validates existing name equals the exact unescaped URI suffix, then drops BlobName. Queries derive a name for SDK calls; require_local still checks full URI against configured account/container before reads/releases/deletions. Registration rejects a mismatched URI/name. |
| ReleasedUri/ReleasedETag on original versus copy rows | Accepted consolidation into copy rows | The old add_release_copy stores both source markers and an independently scanned Uploads row. 013 resolves every marker to one exact copy, verifies ownership/content/roles, and rejects ambiguity. Copy URI/ETag live only on that row, with nullable SourceUploadId linking the original. The unused mark_released writer is removed. |
| Merge file states, deadlines, support/history or acknowledgments | Rejected | These represent different facts. Original and released files have different ETags/scan lifecycles; scan/processing/results states are not interchangeable. Session and upload expiry, first and valid closure, original/mapped Boards history, timestamps, task leases and deletion confirmations remain separate. |
| Rewrite historical results from current jobs | Rejected | Results.Payload intentionally preserves what was matched/displayed, including posting metadata and salary. No result JSON is migrated or joined back to current Jobs to change a previous answer. Legacy no-salary results keep their safe fallback. |

## Authoritative locations after 013

- Current job identity/metadata: Jobs.JobId, EmployerJobId, Title, Company,
  Location, SourceUrl, ApplicationUrl and PostingDate. Active remains its own column.
- Current salary: Jobs.SalaryMin/SalaryMax decimal(19,4), SalaryPeriod and
  SalaryCurrency, nullable and optional for activation. Salary is informational.
- Requirements: Jobs.JobDetails required_skills, preferred_skills, required_months,
  education_requirement and reviewed experience_rule. Nonduplicate source-detail
  properties remain. The inactive phrase catalogue is not activated.
- Analytics: Jobs.AnalyticsCategoryId/AnalyticsCountry and AnalyticsCategories;
  assignments and SQL aggregation are unchanged.
- File identity: each Uploads row's BlobUri + ETag, with content hash/bytes and
  container role as distinct integrity/security facts. BlobName is a derived query
  alias, not a stored column. URI carries original storage provenance.
- Released identity: released-copy Uploads row. SourceUploadId is a nullable
  application-only relationship, not a FK. A unique filtered index allows at most
  one registered copy per original; a CHECK requires a support/released copy and
  forbids self-links. Historical copies whose original was already deleted keep
  NULL source links; originals are never recreated to fill that gap.
- Historical matches: Results.Payload snapshots, unchanged.

The final schema has **14 tables including SchemaVersions**: 13 application/
operational tables, with **eight database-enforced FKs**. Only JobSkills and its FK
are removed. SourceUploadId adds no FK/table; the same logical schema replicates
between the two regional S0 databases. See the complete column/index/retention
inventory and embedded Mermaid ERD in Completion_and_Database_Review.md.

## Migration and maintenance order

1. Owner closes serving/worker gates and follows existing prerequisites/backups,
   permissions and ordered version checklist for **001–010**, then **011**. Historical
   scripts stay unchanged; do not reinstall an old maintenance procedure afterward.
2. Apply **012_job_authority.sql**. It uses the schema lock, a transaction and table
   locks while comparing existing representations. Conflicts/unique skills/unknown
   dependencies THROW before destructive work. It installs the final SaveReviewedJob,
   strips only reconciled duplicate properties, drops JobSkills and adds the
   schema-bound JobDetailsHasNoCurrentFacts function/CK_JobDetails_NoCurrentFacts.
   The constraint rejects retired current-fact properties including JSON nulls and
   objects, not merely scalar non-NULL values. Unknown nonduplicate keys remain.
3. Apply **013_file_authority.sql**. It locks Uploads; validates URI/name pairs,
   complete release markers and exact-copy correspondence; populates SourceUploadId
   from verified markers; creates its unique index/CHECK; drops BlobName,
   ReleasedUri and ReleasedETag. No file is copied/deleted and no deadline reset.
4. Verify schemas/procedures/constraints/permissions, unchanged row counts/IDs/
   activation/salary/analytics/requirements/results and expected JSON-key removal.
   Then deploy this application version through the separate approved workflow.

Each migration records its version only after all its steps succeed, and returns
on an already-recorded version. 012/013 are separate transactions: a conflict in
013 does not undo a completed 012. Keep all gates closed until both are verified.
For an operator SQL error, inspect transaction state and roll back any open failed
transaction before retrying. Never manually mark an unsuccessful migration applied.

The maintenance procedure still accepts a full job object with identity/metadata
for validation, then writes columns and a stripped JobDetails atomically. Salary
and activation use separate explicit parameters. Existing application requirements,
reviewed activation and missing-value rules remain. Database Admin broad permissions
are preserved; they must use the current procedure and not reinsert duplicated JSON
keys. Dynamic/external SQL consumers cannot be proven absent by catalog checks:
inspect actual database dependencies and maintenance tooling before execution.

## Release, retry, cleanup and security boundaries

add_release_copy validates current outbox lease/owner case, locks the existing clean
completed original, verifies its exact URI/ETag and copy ownership/hash/size/format,
then registers a Pending copy with its original signed lifecycle. A retry with the
same registered identity is a no-op; changed source/copy identities fail closed.
Unique SourceUploadId and locks prevent concurrent duplicate registration. The
copy must independently pass authenticated exact-file scanning before publishing;
HasReleaseCopy is only existence/idempotency evidence, never proof of a clean scan.

Keep a registered copy row until its original row has gone, even after copy deletion
is acknowledged, so a failed/timed-out copy does not get recreated by a retry. The
source can be deleted independently (no FK); a later cleanup pass removes the copy
after its own blob acknowledgment. Completed Outbox acknowledgments remain while
their parent row is needed. This is case-bound minimal metadata, not an extended
retention window. Support day-27 retry preparation/first-closure 30-day deadline,
resume/session expiry, orphan detection and staff escalation remain unchanged.

Outbox deletion payloads deliberately snapshot name + full URI + ETag + container
role: they are immutable task-specific provenance needed to retry the same exact
deletion, not a second editable current file record. ScanInbox URI/ETag remains
independent early-event evidence with its immutable scan expiry. It is not folded
into Uploads or assigned a new lifecycle.

## Offline evidence and remaining verification

Focused automated fixtures cover authoritative reads/parameter writes, requirement
distinctions, exact release registration, duplicate/changed files, ownership/lease
failures, derived SDK names, copy scan isolation, deletion ordering/acknowledgments,
saved-result compatibility, and static migration refusal/order contracts. Existing
matching, scan authentication/lifecycle, support, upload and recovery tests still run.
Fixtures are confined to tests; no application data has been populated or activated.

All **208 automated tests passed**; `pip check` and `git diff --check` passed.
No real SQL migration/constraint/UDF/procedure, concurrent locking, catalog, ODBC,
Azure authentication/scanning, retention or regional recovery is verified offline.
Live upgrade testing must include matching/conflicting legacy rows, rollback/rerun,
unique skill preservation, NULL/partial salary, JSON property preservation, exact
released-copy registration under concurrency and deletion-before-retry behavior.
Reconcile real data conflicts using reviewed source evidence before retrying; never
pick a representation automatically. No new business-policy decision is required
for this mechanism; actual data/dependency conflicts remain execution blockers.

## Planning & Architecture handoff

The reviewed storage consolidation removes redundant JobSkills after loss-prevention
guards. Current posting metadata/salary use Jobs columns; requirements/relevance
remain JobDetails. Historical Results.Payload snapshots stay unchanged. Full blob
URI/ETag retain exact identity and region provenance; names are derived. Released
copies own their independent scan/lifecycle and URI/ETag, linked by SourceUploadId
without a deletion-blocking FK. The resulting schema is **14 logical tables and
eight SQL FKs**, replicated across the existing two S0 regions. Apply 012 then 013
after 001–011; conflicts stop migration for reconciliation. No scoring, approved UI,
retention period, Azure service, budget or architecture behavior changes. Update
Final source wording only in a separately authorized documentation task.
