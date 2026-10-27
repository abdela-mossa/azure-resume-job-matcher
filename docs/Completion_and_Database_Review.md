# Completion summary and database-design review

Review date: 22 October 2026; owner-readiness alignment: 26 October 2026. Storage-authority inventory updated 24 October 2026. Updated after the approved offline database-correction milestone; the original read-only findings are recorded below with their resolution.

After applying migrations through 013, the final schema defines **13 application/operational tables plus one migration-tracking table: 14 tables per database**. JobSkills is removed by guarded migration 012; no other table is added or removed. These are executable definitions, not a claim of a deployed database. Earlier migrations temporarily define ScanEvents; 009 removes it only when empty and dependency-free. The original review had 38 pending files, and saving its first version made 39. Pending file counts are historical snapshots; use `git status --porcelain=v1 --untracked-files=all` for the current total.

The Final design remains **two regional S0 databases—Canada Central and Canada East—with asynchronous replication and a failover-group read/write listener, using manual failover**. The secondary replicates the same logical schema and data. Describe this as **one 14-table logical schema replicated across two regional databases**, do not multiply the logical count by two. Server-level identities, firewall settings and other regional configuration still require separate verification; database replication does not establish them automatically.

This document records implementation evidence and discrepancies. It does not authorize provisioning, deployment, architecture changes or edits to the Final source documents. Apply the approved **CA$283.31 working ceiling** (displayed US$200 credit equivalent, expires 24 November 2026), **maximum 30 deployed days** and provisioning pause. The owner performs Azure operations after explicit approval.

## 1. Completion status

| Area | Implemented offline | Data/configuration we must supply | Requires live verification |
|---|---|---|---|
| Production UI | Shared branding/banner/navigation; upload, processing, results, analytics and support presentation states | Approved privacy/contact details | Actual connected workflows and browser behavior in Azure |
| Matching | 60/25/15 weighting, missing-value handling, 60% qualification threshold, unrounded ranking and five-result maximum | Real reviewed job requirements and per-job relevance rules | End-to-end matching using real SQL jobs and extracted resumes |
| Extraction/relevance | Bounded factual parsing, common headings/month dates, individual employment relevance and overlap merging; ambiguous facts remain unknown | Reviewed title/duty rules for launch jobs; optional approved policy configuration | Document Intelligence Read, runtime limits and real-document behavior |
| SQL access | Parameterized queries, transactions, ownership/expiry checks, leases and durable receipts | Database identities, permissions, endpoint and database name | Migrations, SQL permissions, trigger compatibility, locking and concurrency |
| Scan/processing | Exact-file correlation, early-event inbox, fail-closed processing and Function handlers | Storage/Queue/Read endpoints, scan source and managed identities | Authentic scan delivery, changed-file rejection, retries and released-copy scanning |
| Public analytics | Active-job total/category/country counts from one statement snapshot; genuine zero differs from unavailable | Controlled categories and reviewed country/category assignments | RCSI, SQL aggregation and application connectivity |
| Support | Validation, durable SQL receipt, Boards transfer preparation, closure evidence and reconciliation | Actual Boards process/type/state mappings, marker field, Helpdesk procedures | Basic-slot availability, effective permissions, Gmail evidence handling and deletion |
| Recovery/operations | Templates, configuration examples, serving/worker gates, monitoring and recovery instructions | Resource/group IDs, secrets, network rules, alert recipients and operator evidence | Shared B1 compatibility, Always On, identities, readiness, recovery/failback and cleanup |

Launch preparation still requires **30–50 reviewed active postings**, while retaining all **128 collected records** and leaving collection uncapped. Complex requirements remain inactive until their representation is approved. Azure SQL remains the only runtime job database; the inactive 20-category catalogue is not activated. There is no Excel or Google Drive runtime dependency.

Document Intelligence Read supplies text extraction; the application does not add a second OCR service. Factual extraction, relevance classification and scoring remain separate. Missing or unreviewed experience rules return unknown under the approved scoring rules. Broader real-resume evaluation is a later improvement, not an approved deployment prerequisite.

### Original findings and current resolution

| Finding | Offline resolution / remaining limit |
|---|---|
| Completed Outbox rows had no purge | Purge now runs after parent deletion and required acknowledgments, with no unfinished work for the same aggregate. Unfinished work is never purged to disguise a retention failure. |
| WorkerFailures had no retention policy | Approved seven days after acknowledgment; never automatically delete unacknowledged incidents. Detach upload references at deletion/resume expiry/support deadline. |
| Follow-up relationship was not represented | Approved manual Boards relationship, no SQL table. Staff instructions and an unapproved manual-only relationship configuration example are supplied. Actual relationship name/direction still require project confirmation. |
| Missing/inconsistent internal IDs could bypass SQL validation | Procedure explicitly checks NULL, blank/whitespace, JSON type/count and binary exact identity/length; optional employer IDs remain independent. |
| New jobs defaulted active | Defaults and maintenance now stage new jobs inactive. Explicit activation/review parameters and requirements validation are prepared; existing Active values are preserved. |
| Migration checklist was inconsistent | [Database_Corrections.md](Database_Corrections.md) is the complete fresh/upgrade checklist through 013, including prerequisites, GO batches and versions. |
| Legacy ScanEvents remained | No runtime dependency remains. Migration 009 refuses unexpected records/dependencies before dropping the table. ScanInbox and authentication/correlation remain. |
| Additional indexes were speculative | Deferred until real performance evidence; no speculative indexes added. |

Remaining release risks: live SQL execution/concurrency/permission verification; actual Boards relationship/configuration and deletion behavior; external retry/deletion failures that prevent deadline compliance; and verification of signed file-lifecycle receipt bounds and supported Boards absence/permission checks. Section 8 records the completed bounded offline corrections and their remaining live-verification limits. These are explicit risks, not permission to extend retention. See [Database_Corrections.md](Database_Corrections.md) for details. No WorkerFailures retention decision remains pending.

## 2. First proposed Azure milestone and prerequisites

Use the existing proposal for a **restricted, owner-operated Canada Central proof, lasting at most 24 hours**:

- Prepare one shared Linux B1 plan for web/Functions, primary S0 SQL, regional Storage/Queue, Defender scanning, Event Grid, Read, Key Vault, networking and monitoring.
- Start with gates closed. Verify SQL migrations and identities first, followed by authenticated upload/scan correlation, changed-file rejection, processing leases and cleanup.
- Keep support and public access closed. Do not load artificial application records. Artificial test inputs remain confined to isolated automated tests.
- Add the East replica/failover group and complete controlled-recovery verification before public release; the primary proof alone does not complete the Final architecture.

Prerequisites are reviewed deployment packages/Linux ODBC compatibility, owner review of the corrected SQL scripts and remaining retention risks, actual subscription/identity/network inputs, current regional availability and a current lifecycle cost forecast. Configure only the dependencies needed for the restricted proof; do not bypass prerequisites or mark verification complete merely to open gates. Real job-rule approval and controlled analytics labels remain data-preparation tasks before those features are released.

The earlier **CAD 5–10 proof allowance is historical planning guidance, not a refreshed quote**. All proof costs count toward the same **CA$283.31 working ceiling and maximum 30 deployed days**, before credit expiry. Confirm actual currency, tax, earlier spend, usage, monitoring, backup/soft-delete and teardown costs before approval. Export sanitized verification evidence and tear down unless a budgeted continuation is approved. Cost alerts do not enforce a spending cap.

This is a proposal only. No Azure resources, account settings or services were accessed or changed during the review or while saving this document.

## 3. Exact schema inventory

All final tables below are defined by actual `CREATE TABLE` statements in the SQL scripts and survive the later migrations. Historically there are 16 CREATE TABLE definitions; 009 removes unused ScanEvents and 012 removes redundant JobSkills after data/dependency guards, leaving 14. They are **prepared executable definitions, not evidence that any database has been created or migrated**.

| Classification | Count | Tables |
|---|---:|---|
| Core application data | 7 | Jobs, AnalyticsCategories, Sessions, Uploads, Profiles, Results, SupportRequests |
| Application operational/tracking data | 6 | ScanInbox, Outbox, RecoveryControl, UsageCounters, WorkerFailures, SupportStateEvents |
| Migration tracking | 1 | SchemaVersions |
| **Final repository-defined tables after 013** | **14** | **13 application/operational + 1 migration tracker** |

There are no additional executable definitions for separate experience-rule, skill-alias, attachment, analytics-summary or follow-up-link tables. Experience rules and qualifications are held in job JSON/configuration; attachments use `Uploads`; analytics are calculated queries. Documentation and configuration concepts are not additional SQL tables.

Azure SQL’s platform/system catalog objects are separate and are not included in this application-table count. No live catalog was inspected, so this is not an inventory of provisioned platform objects.

### Migration and data-access evidence

| SQL artifact | Prepared purpose |
|---|---|
| [001_initial.sql](../sql/001_initial.sql) | Initial tables, inactive job default, indexes, migration tracker and disabled recovery-control row; temporary legacy ScanEvents |
| [002_permissions.sql](../sql/002_permissions.sql) | Web/worker database roles and permission reference; broad Database Admin authority preserved |
| [003_save_reviewed_job.sql](../sql/003_save_reviewed_job.sql) | Corrected SSMS validation/activation procedure and version 3; no records supplied |
| [004_attachment_constraints.sql](../sql/004_attachment_constraints.sql) | Trigger limiting original support attachments to two |
| [005_offline_corrections.sql](../sql/005_offline_corrections.sql) | Scan inbox, worker incidents, lease and lifecycle additions |
| [006_approved_support_stages.sql](../sql/006_approved_support_stages.sql) | Four application stages, legacy Resolved-to-In-progress amendment and protected evidence fields |
| [007_job_analytics.sql](../sql/007_job_analytics.sql) | Empty controlled categories, reviewed category/country columns and analytics index; RCSI prerequisite |
| [008_support_reconciliation.sql](../sql/008_support_reconciliation.sql) | Reconciliation receipts, separate history cursor and Database Admin evidence procedure |
| [009_database_completion.sql](../sql/009_database_completion.sql) | Preserve existing activation, default new jobs inactive and safely remove empty/dependency-free ScanEvents; version 9 |
| [010_scan_lifecycle.sql](../sql/010_scan_lifecycle.sql) | Add immutable ScanInbox ExpiresAt; refuse legacy receipts with unknown lifecycle; no new table |
| [011_jobs_details_salary.sql](../sql/011_jobs_details_salary.sql) | Atomic Jobs-only metadata rename, nullable salary columns/checks and updated maintenance procedure; existing JSON/data preserved |
| [012_job_authority.sql](../sql/012_job_authority.sql) | Compare metadata/salary/skills, refuse conflicts, remove JobSkills, strip duplicate JSON facts, install final maintenance procedure and JSON authority constraint |
| [013_file_authority.sql](../sql/013_file_authority.sql) | Validate URI/name and released-copy identity, migrate source links, drop duplicated file columns; no state/deadline changes |
| [analytics_counts.sql](../sql/analytics_counts.sql) | Consistent active-job aggregation reference; no summary table |
| [operator_serving_gate.sql](../sql/operator_serving_gate.sql) | Refusal-by-default operator gate reference; not a schema migration |
| [operator_support_reply_evidence.sql](../sql/operator_support_reply_evidence.sql) | Refusal-by-default SSMS evidence handoff reference; not a migration |
| [operator_early_cleanup.sql](../sql/operator_early_cleanup.sql) | Bounded operator Prepare/Finalize around real external deletion; no new table/version or changed retention deadline |
| [operator_fresh_database_check.sql](../sql/operator_fresh_database_check.sql) | Owner-only read-only empty-state/initialization verification after 001–013; not a migration or seeding action |

Application evidence includes [repository.py](../emerald/repository.py), [azure_adapters.py](../emerald/azure_adapters.py), [service.py](../emerald/service.py), [runtime.py](../emerald/runtime.py), [config.py](../emerald/config.py), [analytics.py](../emerald/analytics.py), [support_states.py](../emerald/support_states.py), [maintenance.py](../scripts/maintenance.py) and the [Functions entry points](../azure_functions/function_app.py).

In the following inventory, **`?` means nullable**; all other columns are `NOT NULL`. `datetime2` values are treated as UTC by the application, although that SQL type does not itself store a timezone. Primary keys and unique constraints also provide their corresponding uniqueness indexes; explicitly created secondary indexes are listed separately.

### 1. Jobs — reviewed posting metadata and matching requirements

**Columns:** `JobId nvarchar(120)`, `EmployerJobId nvarchar(200)?`, `Title nvarchar(300)`, `Company nvarchar(300)`, `Location nvarchar(300)`, `SourceUrl nvarchar(2000)`, `ApplicationUrl nvarchar(2000)`, `PostingDate date?`, `Active bit`, `JobDetails nvarchar(max)`, `UpdatedAt datetime2`, `AnalyticsCategoryId int?`, `AnalyticsCountry varchar(24)?`, `SalaryMin decimal(19,4)?`, `SalaryMax decimal(19,4)?`, `SalaryPeriod varchar(6)?`, `SalaryCurrency varchar(3)?`.

**Keys/constraints:** PK `JobId`. FK `AnalyticsCategoryId → AnalyticsCategories.CategoryId`. JSON validity is checked on JobDetails; CK_JobDetails_NoCurrentFacts uses the schema-bound JobDetailsHasNoCurrentFacts function to reject duplicate current posting/salary/activation properties of any JSON type. JobDetails stores requirements, reviewed experience rules and other nonduplicated source details; relational columns own current posting metadata and salary. Migration 012 compares existing values before removing only matching duplicate properties, preserving unknown nonduplicate keys. Required/preferred skills remain distinct arrays in JobDetails; JobSkills is no longer a table. Salary amounts must be nonnegative; a maximum requires a minimum and must be >= it. Period is hourly/annual or NULL; currency is a reviewed three-letter uppercase code or NULL. Salary is optional for activation and has no scoring effect. Existing rows get NULL salary values; no old JSON hints are inferred/backfilled. Country accepts Canada, United States, Canada & United States, or NULL. Defaults include `Active=0` and current `UpdatedAt`. Employer Job ID is optional and not unique; internal Job ID is the stable application identity.

**Indexes:** `IX_Jobs_Active(Active,PostingDate)` and filtered `IX_Jobs_ActiveAnalytics(AnalyticsCategoryId,AnalyticsCountry) WHERE Active=1`.

**Retention:** no automatic deletion. Staff maintain availability; existing Results references restrict deletion. New jobs remain inactive unless explicitly activated after review; ordinary edits do not activate drafts or silently deactivate existing active records. Required/preferred skills, education and experience rules remain in JSON. Database Admins must maintain one active record per duplicated vacancy without automatically deleting collected records.

### 2. AnalyticsCategories — controlled primary category list

**Columns:** `CategoryId int IDENTITY(1,1)`, `Label nvarchar(120)`.

**Keys/constraints:** PK `CategoryId`; unique binary-collated `Label`. Checks reject blank/surrounding-space labels and reserve “Unknown” for missing-data presentation. No FKs originate here. No additional secondary index is defined.

**Retention:** no automatic deletion; referenced categories cannot be deleted without handling Jobs references. The list is empty until reviewed values are supplied. It is separate from experience relevance; the inactive catalogue does not populate it.

### 3. Sessions — anonymous ownership and CSRF records

**Columns:** `SessionHash char(64)`, `CsrfToken varchar(128)`, `CreatedAt datetime2`, `ExpiresAt datetime2`.

**Keys/constraints:** PK `SessionHash`. Check: expiry must follow creation. No outgoing FK.

**Index:** `IX_Sessions_Expiry(ExpiresAt)`.

**Retention:** application access expires after 24 hours. Physical deletion waits until no Uploads or SupportRequests reference the session; support-linked ownership metadata can therefore remain longer than 24 hours under the support lifecycle. Cleanup clears its CSRF token at expiry. Only the ownership hash/timestamps remain for FK integrity; expired resume profiles/results are separately deleted. An expired row does not authorize continued public access. Retrying failed external deletion may temporarily retain necessary upload metadata and must be escalated, not represented as completed erasure.

### 4. Uploads — resume/attachment records, exact-file identity and processing state

**Columns:**

- Identity/ownership: `UploadId uniqueidentifier`, `SessionHash char(64)`, `SupportId uniqueidentifier?`, `Kind varchar(10)`.
- Storage: `ContainerRole varchar(12)`, `IsReleaseCopy bit`, `BlobUri nvarchar(2000)`, `ETag varchar(200)`, `ContentHash char(64)`, `ContentBytes int`, `SourceUploadId uniqueidentifier?`, `Extension varchar(8)`.
- State/timing: `ScanState varchar(20)`, `State varchar(20)`, `CreatedAt datetime2`, `ScanDeadline datetime2`, `ExpiresAt datetime2?`, `ResultsState varchar(12)?`, `QueuedAt datetime2?`, `CompletedAt datetime2?`.
- Worker control: `LeaseUntil datetime2?`, `LeaseToken uniqueidentifier?`, `Attempts int`, `ErrorReference varchar(36)?`.

**Keys/constraints:** PK `UploadId`. FKs `SessionHash → Sessions.SessionHash` and optional `SupportId → SupportRequests.RequestId`. Unique `(BlobUri,ETag)`. SourceUploadId is an application-only original-upload reference, with no FK; UX_Uploads_ReleaseSource is a unique filtered index for non-NULL links. CK_Uploads_ReleaseSource restricts non-NULL links to support released copies and forbids self-links. Full BlobUri is authoritative provenance, and BlobName is derived only in query output. Released-copy rows own their URI/ETag/scan/lifecycle; the old source-row ReleasedUri/ReleasedETag columns are removed. Checks enforce 1–5,242,880 bytes, kind in resume/support, approved scan/processing/result states, nonnegative attempts, scan deadline after creation, NULL expiry for support files and later expiry for resumes. Defaults include quarantine, original-copy flag false, Pending scan, waiting state and zero attempts.

**Indexes:** `IX_Uploads_Expiry(ExpiresAt,State)`, `IX_Uploads_Scan(ScanState,ScanDeadline)` and `IX_Uploads_Owner(SessionHash,CreatedAt DESC)`.

The attachment trigger limits original support attachments to two; file-format validation is application logic. Resume formats are PDF/DOCX; support formats are PDF/PNG/JPEG. SQL storage metadata is not proof that a file passed scanning. Released copies require their own authenticated clean-scan confirmation before release.

**Retention:** resume access expires at 24 hours; source blobs are deleted after processing, with cleanup retries. Failed/timed-out files also become deletion candidates. Support cleanup starts on day 27 after first closure. Row removal waits for blob-deletion acknowledgment and removal of dependent profiles/results. A registered released-copy row also waits until its original upload row is gone, preserving retry/idempotency evidence even if the copy failed or was externally deleted. There is no source FK, so original deletion remains independent; a later cleanup pass removes the copy row after its acknowledgment. This remains case-bound metadata, not a new retention period. Binary files remain in protected Blob storage, not SQL binary columns.

### 5. Profiles — normalized extracted resume profile

**Columns:** `UploadId uniqueidentifier`, `Payload nvarchar(max)`.

**Keys/constraints:** PK and FK `UploadId → Uploads.UploadId`, allowing at most one profile per upload. JSON validity is checked. No additional secondary index is defined.

**Retention:** inaccessible through the expired session/upload; deleted by cleanup when the resume upload expires. No independent expiry column. The payload is structured personal data and requires the same protection as the associated resume workflow.

### 6. Results — qualifying ranked matches

**Columns:** `UploadId uniqueidentifier`, `JobId nvarchar(120)`, `Rank int`, `Payload nvarchar(max)`.

**Keys/constraints:** composite PK `(UploadId,JobId)`. FKs to `Uploads.UploadId` and `Jobs.JobId`. Unique `(UploadId,Rank)` plus `Rank BETWEEN 1 AND 5` enforces at most five ranked rows per upload. JSON validity is checked. No additional secondary index is defined.

**Retention:** access requires an owned, unexpired, completed upload. Cleanup deletes rows after upload expiry. Result payloads preserve presentation data; they are not fabricated placeholders. Qualification/scoring is application logic, not a SQL score constraint.

### 7. SupportRequests — durable support receipt and lifecycle

**Columns:**

- Receipt: `RequestId uniqueidentifier`, `SessionHash char(64)`, `IdempotencyKey varchar(100)`, `RequestHash char(64)`, `Category varchar(30)`, `CreatedAt datetime2`.
- User content: `Email nvarchar(254)`, `Subject nvarchar(160)`, `Message nvarchar(2000)`, `Name nvarchar(120)?`, `ErrorReference nvarchar(120)?`.
- Workflow: `State varchar(30)`, `BoardItemId int?`, `BoardRevision int`, `BoardHistoryRevision int`, `BoardSyncAt datetime2?`, `BoardStateChangedAt datetime2?`.
- Closure/evidence: `ClosedAt datetime2?`, `ValidClosedAt datetime2?`, `GmailReplyConfirmedAt datetime2?`, `HandlingCompletedAt datetime2?`, `ReplyEvidenceRecordedAt datetime2?`.
- Reconciliation/deletion: `RetentionHold bit`, `ReconciliationRequired bit`, `PrematureClosure bit`, `HistoryIssue bit`, `DeletionStartedAt datetime2?`, `MailDeletionConfirmedAt datetime2?`.

**Keys/constraints:** PK `RequestId`. FK `SessionHash → Sessions.SessionHash`. Unique `(SessionHash,IdempotencyKey)`. Category check covers general/upload/results/technical/privacy/feedback/other. Migration 006 enforces New, In progress, Waiting for requester and Closed. State defaults to New; revision counters and flags default to zero. No dedicated secondary synchronization/closure index is defined.

Evidence updates/procedure execution are denied to web/worker roles. Helpdesk supplies actual Gmail reply and completed-handling evidence; Database Admin records it through `dbo.RecordSupportReplyEvidence`. Server recording time prevents later evidence from validating an earlier closure. Broad Database Admin permissions remain unchanged; the procedure is the approved operating path, not a technical restriction on a broad administrator.

**Retention:** earliest observed `ClosedAt` anchors the 30-day deadline, including premature closure. `ValidClosedAt` separately records a subsequent verified closure. Cleanup begins on day 27 and waits for attachment/Boards acknowledgments and confirmed Gmail cleanup. Reopening and reconciliation do not extend retention or block timely deletion. No closure-based deadline exists until a closure is observed. Follow-ups are new linked cases without automatic copying; link persistence remains a review item.

ScanEvents is a **removed historical table**, not a final application table. Migration 009 refuses to discard existing rows or unexpected SQL dependencies; no runtime insert/read caller or required cleanup dependency remains. It does not remove ScanInbox.

### 8. ScanInbox — durable early authenticated scan receipts

**Columns:** `EventId nvarchar(200)`, `EventHash char(64)`, `BlobUri nvarchar(2000)`, `ETag varchar(200)`, `Clean bit`, `ReceivedAt datetime2`, `ExpiresAt datetime2`.

**Keys/constraints:** PK `EventId`. URI/ETag use binary collation. **No Uploads FK**, deliberately allowing receipt before the upload row exists. Received time defaults to SQL UTC.

**Index:** `IX_ScanInbox_Received(ReceivedAt)`.

**Retention:** ExpiresAt is the signed original scan deadline (existing ten-minute maximum, shortened by the original session expiry/known support deadline where applicable), never receipt time plus a new period. Missing, expired, forged or unverifiable proof is not persisted. Early valid receipts can precede their Uploads row, but cannot create it. Cleanup deletes expired receipts; expiry blocks use even before physical cleanup. Application logic correlates exact URI/ETag, detects conflicting event identities and checks the same original deadline. A durable receipt acknowledgment is not a claim of successful processing.

### 9. Outbox — durable delivery, processing and deletion work

**Columns:** `OutboxId uniqueidentifier`, `Kind varchar(20)`, `AggregateId uniqueidentifier`, `Payload nvarchar(max)`, `CreatedAt datetime2`, `AvailableAt datetime2`, `LeaseUntil datetime2?`, `LeaseToken uniqueidentifier?`, `Attempts int`, `CompletedAt datetime2?`.

**Keys/constraints:** PK `OutboxId`; unique `(Kind,AggregateId)`. Kind is restricted to process/support/delete-blob/delete-board; payload must be JSON. Created/available times default to SQL UTC; attempts default to zero. Unlike Uploads, no nonnegative-attempt CHECK is defined here.

**Index:** `IX_Outbox_Delivery(CompletedAt,AvailableAt,LeaseUntil) INCLUDE(Attempts)`.

No FK exists on polymorphic `AggregateId`. Application code binds acknowledgment/retry to valid lease ownership. Process/delete-blob work references an upload; support/delete-board work references a support request through application logic.

**Retention:** completed rows are purged after parent upload/case deletion and required acknowledgments, with cleared leases and no unfinished work for the same aggregate. No resume/profile/message content is stored in operational payloads. Unfinished work and required acknowledgments are retained for retry, with overdue/orphaned work contributing to the existing outbox failure alert. Failed external cleanup is an explicit deadline conflict, never an automatic retention extension. Delete work retries beyond the normal attempt limit.

### 10. RecoveryControl — singleton regional serving gate

**Columns:** `Id int`, `ServingRegion varchar(30)?`, `ServingEnabled bit`, `Revision bigint`.

**Keys/constraints:** PK `Id`, with `CHECK(Id=1)`. Initial control row has serving disabled; enabled/revision default to zero. No FKs or additional secondary indexes.

**Retention:** persists for the application lifecycle. Region choices and writable-database checks are enforced by application/operator code; there is no SQL region-value check. The SQL gate alone does not open web/worker environment gates. This intentional control record is not sample application data.

### 11. UsageCounters — lifecycle usage safeguards

**Columns:** `CounterDate date`, `Meter varchar(30)`, `Used bigint`.

**Keys/constraints:** composite PK `(CounterDate,Meter)`; check `Used>=0`. No FKs or additional secondary indexes.

**Retention:** no automatic purge/reset. Despite the date-shaped key, current code uses `2000-01-01` as a lifecycle-wide bucket, not a daily allowance. These operational safeguards are not public resume/session analytics or a complete Azure billing cap.

### 12. WorkerFailures — durable poison-message incidents

**Columns:** `Reference uniqueidentifier`, `UploadId uniqueidentifier?`, `CreatedAt datetime2`, `AcknowledgedAt datetime2?`.

**Keys/constraints:** PK `Reference`. **UploadId is not a declared FK**, so an incident can remain after upload deletion. Created time defaults to SQL UTC. No additional secondary index is defined.

**Retention:** approved purge seven days after acknowledgment; unacknowledged incidents are never automatically deleted. UploadId is detached when the upload is deleted, the resume expires or the support first-closure deadline is reached. Remaining opaque reference/timestamps contain no message bodies or resume/profile content. Acknowledgment begins the seven-day window, not immediate deletion.

### 13. SupportStateEvents — reconciliation event receipts

**Columns:** `RequestId uniqueidentifier`, `BoardRevision int`, `EventHash char(64)`, `ObservedState nvarchar(32)`, `SourceState nvarchar(128)`, `ChangedAt datetime2`, `ClosureEligible bit`, `RecordedAt datetime2`.

**Keys/constraints:** composite PK `(RequestId,BoardRevision,EventHash)`. FK `RequestId → SupportRequests.RequestId` with **ON DELETE CASCADE**. Checks require a positive revision and an approved observed stage. Different hashes preserve conflicting versions of a revision. Recorded time defaults to SQL UTC. No additional secondary index is defined.

**Retention:** cascades with final support-case deletion; no independent deadline. Duplicate receipts do not reevaluate closure eligibility after later evidence. This is metadata-only history, not stored Gmail content or proof that a reply was sent.

### 14. SchemaVersions — migration tracking, listed separately

**Columns:** `Version int`, `AppliedAt datetime2`.

**Keys/constraints:** PK `Version`; applied time defaults to SQL UTC. No FKs or additional secondary indexes.

**Retention:** retained for database lifetime. Every script 001–013 now records its version. On older databases, updated 002–004 must actually be reapplied/verified before recording missing versions; the recording time is not a fabricated original execution date. Versions alone cannot prove that every later GO batch, procedure or permission completed; inspect objects and effective permissions too. See Database_Corrections.md for the ordered checklist. Database initialization metadata is not artificial job/profile/result data.

## 4. Mermaid ER diagram

The diagram is embedded in this Markdown file. **There is no separate diagram/image attachment.**

For this diagram, **solid lines denote declared SQL foreign keys**; **dashed lines denote application-only references**, which may be absent or dangling. This explicit legend is used to distinguish enforcement; the dashed lines do not imply SQL foreign keys. Entity boxes show key/reference columns; the inventory above lists all columns.

```mermaid
erDiagram
    AnalyticsCategories |o--o{ Jobs : category
    Sessions ||--o{ SupportRequests : owns
    Sessions ||--o{ Uploads : owns
    SupportRequests |o--o{ Uploads : optional_case
    Uploads ||--o| Profiles : profile
    Uploads ||--o{ Results : "ranked matches: maximum 5"
    Jobs ||--o{ Results : matched_job
    SupportRequests ||--o{ SupportStateEvents : "receipts; delete cascade"

    Uploads |o..o| Uploads : "SourceUploadId on copy; no FK"
    Uploads |o..o{ ScanInbox : "URI and ETag; no FK"
    Uploads |o..o{ WorkerFailures : "UploadId; no FK"
    Uploads |o..o{ Outbox : "AggregateId for process/delete-blob"
    SupportRequests |o..o{ Outbox : "AggregateId for support/delete-board"

    Jobs {
        nvarchar JobId PK
        int AnalyticsCategoryId FK
        nvarchar JobDetails
        decimal SalaryMin
        decimal SalaryMax
        varchar SalaryPeriod
        varchar SalaryCurrency
    }
    AnalyticsCategories {
        int CategoryId PK
        nvarchar Label UK
    }
    Sessions {
        char SessionHash PK
        datetime2 ExpiresAt
    }
    Uploads {
        uniqueidentifier UploadId PK
        char SessionHash FK
        uniqueidentifier SupportId FK
        nvarchar BlobUri
        varchar ETag
        uniqueidentifier SourceUploadId
    }
    Profiles {
        uniqueidentifier UploadId PK,FK
        nvarchar Payload
    }
    Results {
        uniqueidentifier UploadId PK,FK
        nvarchar JobId PK,FK
        int Rank
    }
    SupportRequests {
        uniqueidentifier RequestId PK
        char SessionHash FK
        int BoardItemId
        datetime2 ClosedAt
        datetime2 ValidClosedAt
    }
    ScanInbox {
        nvarchar EventId PK
        nvarchar BlobUri
        varchar ETag
        datetime2 ExpiresAt
    }
    Outbox {
        uniqueidentifier OutboxId PK
        uniqueidentifier AggregateId
        varchar Kind
    }
    RecoveryControl {
        int Id PK
        varchar ServingRegion
    }
    UsageCounters {
        date CounterDate PK
        varchar Meter PK
    }
    WorkerFailures {
        uniqueidentifier Reference PK
        uniqueidentifier UploadId
    }
    SupportStateEvents {
        uniqueidentifier RequestId PK,FK
        int BoardRevision PK
        char EventHash PK
    }
    SchemaVersions {
        int Version PK
    }
```

Additional application-only references include `Uploads.SourceUploadId` from a released copy to its original (may dangle after independent original deletion), and `SupportRequests.BoardItemId` to external Boards work items. Neither is a SQL FK. Follow-ups deliberately use a manual Boards relationship, not a SQL relationship table; actual reference name/direction must be confirmed before staff use it. No automatic copying or recreation is implemented. External Blob, Boards, Gmail and Entra objects are not additional application SQL tables.

There are **8 declared foreign-key relationships** in the final combined schema. Only SupportStateEvents-to-SupportRequests specifies delete cascade; the other relationships require explicit handling before parent deletion. The Outbox and early ScanInbox intentionally do not enforce parent existence with FKs.

## 5. Verification limits

The original read-only review inspected every SQL script, repository/data-access code, Azure SQL adapter, orchestration, configuration and operational callers. The subsequent approved offline corrections changed code/scripts/docs and ran automated checks, but **never executed SQL or contacted live services**.

The previous storage-authority suite passed **208 automated tests**, including authority/release/retry/deletion checks, isolated job-maintenance validation, salary validation/display/snapshots, parameterized procedure calls, SQL guard/retention contracts, final-schema inventory, legacy-table removal and existing upload/security/reconciliation regressions. `pip check` and `git diff --check` pass. SQL assertions and cursor doubles do not prove actual procedure branches, successful migrations, concurrent locking, effective permissions, replication or deletion.

No Final source document was edited. No dependencies were added and no commit, push or deployment was performed. Live verification still includes migrations/defaults/version tracking/GO batches, procedure and trigger execution, RCSI, identities on both servers, authenticated scan events, attachment denials, concurrent receipts/cleanup, actual deletion and recoverable-copy responsibilities, readiness gates and controlled failover/failback. Prices/account state were not refreshed. Section 8 supersedes earlier receipt-time TTL and ambiguous-deletion findings with the bounded offline corrections; physical deletion, permissions and actual runtime behavior remain unverified.

## 6. Proposal-ready summary for Emerald — Planning & Architecture

> EMERALD uses Azure SQL as its sole runtime application database. The Final architecture provides an S0 database in Canada Central and a replicated S0 secondary in Canada East, joined through a manually controlled failover group. The repository defines one logical schema containing 13 application/operational tables and one migration-tracking table, replicated rather than counted as separate regional datasets. It stores reviewed jobs, anonymous ownership records, upload and scan metadata, normalized profiles, ranked results, support receipts and operational work. Public analytics are calculated from active job records. Resume access expires after 24 hours; support deletion is governed by first closure, with cleanup beginning on day 27 and a 30-day deadline. SQL scripts and application interfaces are prepared offline; live migration, security, replication, recovery and deletion verification remain required. Completed operational work is purged after required acknowledgments; acknowledged incidents expire after seven days with expired upload links detached. Follow-ups use a manual Boards relationship without copied content or retention extension. New jobs default inactive and require explicit reviewed activation. Signed scan lifecycle bounds and authenticated active/Recycle Bin deletion verification are implemented offline; the live-verification limits in section 8 remain before release. No retention extension is approved.

The latest approved support amendment remains: Resolved maps to In progress; premature closure records the original retention deadline and reconciliation flag; Helpdesk supplies verified Gmail reply/completed-handling evidence for Database Admin recording; a subsequent valid closure never resets the original deadline. No website administrator dashboard or Gmail integration is introduced. Preserve the Final architecture, approved UI, amended CA$283.31 lifecycle ceiling and 30-day maximum. Final proposal/architecture source updates require a later approved task.

## 7. Approved correction evidence and owner checklist

[Database_Corrections.md](Database_Corrections.md) contains the complete fresh/upgrade migration order, validation and activation contract, approved seven-day incident policy, Outbox cleanup conditions, support ownership distinction, manual Boards follow-up instructions, outstanding risks and revised Planning & Architecture handoff. [support-followup.example.json](../config/support-followup.example.json) is an unapproved manual-only configuration reference; it is not consumed by the application and enables no automatic relationship or recreation behavior.

The corrected final table count is **14 total: seven core application, six application-operational and one migration tracker**, with **eight database-enforced foreign keys**. All 14 final tables remain replicated to the secondary; do not double the logical count.

## 8. Bounded retention corrections — completed offline 22 October 2026

This section supersedes the earlier receipt-time TTL and ambiguous-deletion gaps.
Only the two approved corrections were implemented. No new services, dependency,
public UI, business scoring, retention extension or Final source edit is introduced.
Historical schema after 010 was **15 tables with nine SQL foreign keys**.

### A. Late or uncorrelated scan metadata

**Trustworthy lifecycle before scanning:** when writing the original file, the
existing application signs a purpose-separated lifecycle proof using the existing
protected signing secret and stores it as Blob metadata in the same upload write.
It binds the exact Blob URI, kind, content hash, original creation time, existing
scan deadline and resume session expiry. It contains no resume text, profile or
contact content. The existing ten-minute scan window is shortened by the original
session expiry, never extended. A released support copy has its own scan window
bounded by the known case deadline where applicable. A retry finding an existing
copy reads its original proof; it cannot replace metadata, overwrite the file or
mint a new window for that existing copy.

**Authenticated exact-file ingestion:** the authenticated Function still verifies
origin/type and allowed file path. A conditional Blob-properties request checks the
exact event ETag. The proof signature, URI, kind and immutable time bounds must be
valid. Original registration dates/deadlines come from that proof, not a later SQL
registration timestamp. The SQL inbox stores only event ID/hash, URI/ETag, result,
receipt time and fixed ExpiresAt; the signed token itself is not copied into SQL.
This preserves early events between the Blob write and Uploads SQL registration.
SQL applies them only to the exact registered file with the identical unexpired
scan deadline. It never creates Uploads/Sessions rows from an event.

**Unknown/deleted/late cases:** missing, invalid, expired or wrong-file proof is
ignored without an inbox row, guessed expiry, processing success or recreation.
A positively missing or changed Blob version is also ignored. Blob authentication,
permission and dependency failures cause retry, not assumed absence. Valid proof
can permit an early receipt even without a SQL parent; its fixed deadline cannot
restart when the event arrives, repeats, or is replayed after cleanup. SQL also
checks expiry at insert time, covering a receipt that expires while connecting.
Duplicate event identity includes the original expiry and cannot update it.

**Retention boundary:** receipts become unusable at original ExpiresAt and are
removed on successful hourly cleanup; healthy timer timing is not a new grace
period or a guarantee of physical deletion at that instant. Cleanup failures still
require staff response. The receipt no longer has a 24-hour-from-receipt clock.
No personal-content tombstone, new ownership table or retention period is added.
The exact-file clean gate and processing's content-hash check remain in force.
Changing scan-proof metadata changes the file version; it is not a scan bypass.

**Migration 010:** after verified prerequisites 001–009, add non-null ScanInbox
ExpiresAt. It refuses existing legacy receipts because their original trusted
bounds cannot be reconstructed by this migration. Keep gates closed, investigate
existing receipts under the approved lifecycle and preserve trustworthy evidence;
never backfill a fresh expiry from migration/receipt time. Old files lacking proof
remain unprocessable and time out; users may submit a new upload, but the application
must not silently recreate/re-time the old one. No live migration has run.

**Remaining verification:** conditional properties/ETag behavior, metadata delivery
before early events, immutable existing-copy retries, UTC clock synchronization,
shared signing configuration in both regions, secret rotation fail-closed behavior,
SQL parameters/transactions, cleanup scheduling and expired/replayed event races.
Verify that platform diagnostics do not record the proof or file contents. Automated
tests do not establish any of these live Azure properties. No new policy choice is
needed for unknown receipts: they are not persisted/processed without trusted proof.

### B. Ambiguous permanent Boards deletion

Microsoft distinguishes ordinary deletion (recoverable Recycle Bin) from permanent
destruction. Active-item DELETE uses destroy=true; an item already in the Recycle
Bin uses the dedicated Recycle Bin destroy endpoint. Merely disappearing from live
queries is not permanent-deletion evidence.

Before absence checks, the adapter resolves the configured private support project,
reads the documented Project/CSS permission metadata and evaluates the caller's
actual project read/delete/permanent-delete and Area Path visibility permissions.
It checks a complete bounded area tree; missing/denied/truncated permission evidence
fails closed. These are future read-only API checks, not permission grants. They
require actual Entra/Basic/effective-permission verification at setup; Basic alone
is insufficient. No broader role or additional service is provisioned by this code.

The adapter checks the exact live ID and the supported ID-filtered Recycle Bin API.
Visible items must match both the current case marker and project before destruction.
Items remaining in the Recycle Bin must be destroyed, then checked again. A successful
permanent DELETE response is positive evidence, but still followed by verification.
On a lost response, the adapter rechecks actual permissions and both stores instead
of treating the transport failure as success. A retry after a lost SQL acknowledgment
can confirm already-completed deletion without recreating a work item.

Authentication/permission errors, timeouts, server failures, malformed/partial data,
generic/proxy 404 and unknown error shapes never prove absence. Only the recognized
item-missing response combined with positive visibility and successful Recycle Bin
verification can support absence. If the server explicitly says missing OR hidden
by permissions and there is no acknowledged permanent-delete response, the outcome
stays unresolved for retry/operator reconciliation. No error is blanket-acknowledged.
The worker's SQL acknowledgment still requires the current valid lease; completion
of API verification cannot bypass lease ownership.

These observations are scoped to the configured private support project. At setup,
verify that area enumeration and permission-token evaluation expose all relevant
support items and that hidden/moved/foreign items cannot masquerade as deletion.
A project mismatch, unreadable item, unsupported response or unprovable absence
must remain unacknowledged; do not broaden permissions or add a manual success
shortcut merely to clear it. If actual service semantics cannot supply sufficient
proof, retain the failure and escalate that exact integration limitation for a
separate decision. No new operator-override policy is selected in this milestone.

**Remaining verification:** actual supported 7.1 response envelopes/error identifiers,
Entra access to permission endpoints, hierarchical Area Path token evaluation,
Basic availability and effective narrowly scoped rights, complete area visibility,
permanent deletion/recycle/restore/concurrent changes and lost-response/SQL-ack
scenarios. Bounded iteration/area/response-size limits deliberately fail closed;
verify they fit the actual private project. No live Boards API was called.

### C. External failure and staff responsibilities remain unchanged

Outbox retries retain work/required acknowledgments instead of fabricating deletion.
Hourly cleanup and the one-minute outbox worker (normally five-minute retry delay)
remain prepared; deletion work is not discarded at the normal three-attempt ceiling.
Resume access ends at 24 hours. Support cleanup starts day 27 and deletion remains
required within 30 days of first closure. Neither late events, retries, reconciliation,
manual links nor reopening reset these deadlines. Persistent failure is a retention
incident, not an authorized extension. Physical cleanup still requires working
SQL/services and timely staff response; these corrections do not guarantee deletion
through an outage or erase provider backup/soft-delete copies automatically.

IT investigates/restores dependencies and overdue work; Database Admins reconcile
case-specific evidence through approved access; Helpdesk verifies Gmail/Trash
cleanup for authorized recording. Preserve required evidence, escalate before the
deadline, and verify original/released files and permanent Boards deletion. Expired
resume profiles/results are not deliberately retained as delete-ack evidence.

### D. Boards follow-up remains configurable and manual

`config/support-followup.example.json` remains approved=false, manual-only, with
actual relationship name/reference/direction unset. Confirm them during setup.
No automatic linking, copied content, original-case recreation, SQL relationship
table or retention extension is introduced by the deletion correction.

### E. Official Microsoft references checked (documentation only)

- [Work Items Delete: destroy=true](https://learn.microsoft.com/en-us/rest/api/azure/devops/wit/work-items/delete?view=azure-devops-rest-7.1).
- [Recycle Bin ID-filtered references](https://learn.microsoft.com/en-us/rest/api/azure/devops/wit/recyclebin/get-deleted-work-items?view=azure-devops-rest-7.1).
- [Recycle Bin permanent destruction](https://learn.microsoft.com/en-us/rest/api/azure/devops/wit/recyclebin/destroy-work-item?view=azure-devops-rest-7.1).
- [Effective permission evaluation](https://learn.microsoft.com/en-us/rest/api/azure/devops/security/permissions/has-permissions?view=azure-devops-rest-7.1), [namespace metadata](https://learn.microsoft.com/en-us/rest/api/azure/devops/security/security-namespaces/query?view=azure-devops-rest-7.1) and [permission/token reference](https://learn.microsoft.com/en-us/azure/devops/organizations/security/namespace-reference?view=azure-devops).
- [Private project lookup](https://learn.microsoft.com/en-us/rest/api/azure/devops/core/projects/get?view=azure-devops-rest-7.1), [classification nodes](https://learn.microsoft.com/en-us/rest/api/azure/devops/wit/classification-nodes/get?view=azure-devops-rest-7.1) and [Basic/permanent-deletion prerequisites](https://learn.microsoft.com/en-us/azure/devops/boards/backlogs/remove-delete-work-items?view=azure-devops).

The links establish supported API semantics, not that this organization's identities,
response variants or permissions were tested. No Azure/Boards account was accessed.

### F. Offline evidence

Focused isolated tests cover lifecycle signatures, exact-file conditional reads,
unknown/expired proof, short remaining session lifetime, early SQL receipts, delayed
registration, immutable copy retries, replay/expiry, SQL insertion race, unknown
legacy migration refusal, lost destroy response, lost SQL acknowledgment, live and
Recycle Bin verification, permanent destruction, identity mismatch, generic/masked
404, denied permissions and incomplete visibility proof. SDK/HTTP and SQL use test
doubles only. Existing upload/security/presentation/matching regressions remain.
No dependencies, services, UI or Final source files were changed. Provisioning,
deployment, commit and push remain paused. Preserve the amended CA$283.31 lifecycle ceiling,
maximum 30 deployed days and owner-operated Azure setup boundary.

Offline verification for these two bounded corrections: **184 tests passed**;
`pip check` found no broken requirements and `git diff --check` passed. SQL/SDK/
HTTP assertions use isolated fixtures and test doubles; no real SQL or account
operation is implied. The ER diagram and table inventory include required
ScanInbox.ExpiresAt from migration 010 without adding a table.

## 9. Jobs naming and informational salary — 24 October 2026

[Jobs_and_Salary.md](Jobs_and_Salary.md) records migration 011, validation/maintenance,
lossless decimal snapshots, actual match-card display, legacy fallback and the short
Planning & Architecture handoff. Only Jobs.Payload is renamed to JobDetails; Profiles,
Results and Outbox keep Payload. Four nullable salary columns add no table or FK:
inventory at migration 011 was **15 tables and nine SQL foreign keys**; migration 012 below supersedes that count, replicated to both
S0 regions without multiplying the logical count. Missing salary is not a review/
activation blocker. No ranking, 60/25/15 weights, 60% threshold or tie rule changes.

Apply verified 001–010 first, then atomic 011, 012 and 013 with serving/worker gates closed, before
deploying this app. Historical 001/003 references to Payload are intentional before
011; do not reapply old 003 over the new procedure. Compare existing JSON byte hashes,
IDs, activation flags and row counts across the real rename; verify new columns are
NULL on existing rows. No migration or application-record update has run here.
Tests/static checks do not prove actual SQL execution, ODBC or geo-replication.
The full regression suite passes 194 tests after this change; dependency and
whitespace checks pass. The earlier 184-test result in section 8 records that
previous milestone, before the salary tests were added.

## 10. Bounded storage-authority consolidation — 24 October 2026

[Database_Redundancy.md](Database_Redundancy.md) records each accepted/adapted recommendation,
reader/writer evidence, conflict boundaries, migration sequence, live verification and
Planning & Architecture handoff. The resulting executable schema is **14 tables,
eight SQL FKs**: seven core, six operational, one migration tracker. The secondary
replicates this same schema/data, not an additional set of logical tables.

Current posting metadata and salary are relational Jobs columns; requirements and
reviewed relevance remain JobDetails JSON. SaveReviewedJob validates a full input,
stores only nonduplicate JSON, writes metadata/salary columns atomically and preserves
explicit activation guards. Unknown source-detail keys are retained. Results.Payload
continues to snapshot matches including salary; later posting edits never rewrite it.
AnalyticsCategories and category/country assignments remain unchanged.

Uploads.BlobUri retains full region/account/container provenance; names are derived,
not reconstructed from serving-region configuration. Each released-copy Uploads row
owns its own URI, ETag, authenticated scan result and original lifecycle, linked by
SourceUploadId. It never inherits a clean scan from its original. Independent blob
deletion receipts, scan inbox, source/copy deadlines, support first/valid closure,
observed/mapped history and task-specific lease acknowledgments remain distinct.

Migrations 001–011 remain unchanged. Apply 012 then 013 only after every existing-data
and dependency guard succeeds; conflicts halt that transactional migration without
choosing a winner. Do not skip guards or fabricate values. No real database/catalog,
SQL execution, Azure resource, live recovery or file deletion was tested here.

Offline completion evidence for 012/013: **208 automated tests passed**, `pip check`
reported no broken requirements, and `git diff --check` passed. SQL checks remain
static and use cursor doubles; concurrency/DDL/constraints require real SQL testing.


## 11. Owner-operated Azure readiness — 26 October 2026

[Owner_Azure_Readiness_2026-10-26.md](Owner_Azure_Readiness_2026-10-26.md) compares
Final4 proposal text/architecture/ER diagrams and Aligned4 with this repository.
The diagrams agree with **14 tables including SchemaVersions and eight SQL FKs**.
Migrations 001–013 remain unchanged in this review; operator scripts are separate.
No SQL, Azure account, current price/availability or live permission was inspected.

The approved budget amendment supersedes all older CA$200/CA$180 language, including
historical quotations elsewhere: plan within CA$283.31, not CA$383.31; CA$100 is only
unexpected-cost contingency, and any likely need must be reported promptly. Credit
expires November 24, 2026; its displayed CAD equivalent and exact expiry time need
owner confirmation. This is independent of the 30 deployed-day maximum. Approved
actual alerts are CA$100/175/225, daily review CA$15 and inclusive lifecycle closeout
at CA$240. Runtime execution guards require agreement,
verified cutoff and a forecast including tax/cleanup rather than silently retaining
old limits. No payment, credit increase or subscription upgrade is authorized.

Confirmed local corrections: basic signatures only before quarantine; post-clean
deep inspection retained for resumes and required before support copies; independent
Operations deployment delays paid Front Door; empty Front Door ID keeps web ingress
denied; new budget template has no default alert thresholds; teardown requires
external cleanup evidence and removes monitoring last. UI, salary, scoring, schemas,
scan authentication and recovery fencing remain unchanged. A representative-resume
accuracy study is deferred; live security/integration/cleanup checks remain required.

Restricted proof cannot rely on session expiry to finish within 24 hours, and normal
day-27 support cleanup cannot alone complete earlier project closeout. Confirm an
authorized earlier erasure/closeout path or budgeted continuation, without changing
expiry/deadlines or fabricating acknowledgments. Keep support closed until its
process mappings, permissions and before-teardown closure/cleanup are verified.

Local alignment checks: **216 automated tests passed**, ARM generator/JSON consistency,
PowerShell syntax/preparation-only paths, allowlisted local source ZIP construction,
`pip check` and `git diff --check`. No SQL migration or Final source changed. The new
dated readiness review contains the staged checklist and exact Implementation Guidance
handoff files; these results are not live Azure/SQL evidence.


## 12. Owner-approved proof, closeout and recording preparation

The exact owner-operated procedures now exist in
[Owner_Proof_Closeout_and_Recording.md](Owner_Proof_Closeout_and_Recording.md): private
Central harness, SSMS Prepare / genuine external deletion / SSMS Finalize, and a
read-only sanitized resource inventory exporter. operator_early_cleanup.sql is not
a numbered migration; no table/FK is added. Final count remains **14 including
SchemaVersions, eight SQL FKs**. No expiry, first/valid closure or acknowledgment is
fabricated. Early scoped erasure stays within existing maximum retention rules.

All cost controls are approved; verify actual portal currency/current credit/exact
expiry and retain stage approvals. Prefer the existing portal budget, never duplicate
it. Formal submission December 12, working early submission November 20 and completed
cleanup November 22 replace the old December 13 cleanup intention. Record/check the
live demonstration and created-resource list, submit early, then delete with real
evidence. No automatic schedule or live operation was performed.

231 automated tests pass, including isolated owner tools, genuine-deletion/failure
paths and static SQL guards. Actual SQL/Azure/authentication, operator SCM managed
identity, permissions, runtime/pricing/quotas, erasure and recording remain unverified.


## 13. Fresh-only recreation preparation

[Fresh_Recreation.md](Fresh_Recreation.md) defines the reusable source/packages,
parameter examples, release hashes and off-Azure pre-teardown checklist. Apply
001–013 to an empty primary; do not export/restore jobs, categories, resumes,
sessions, profiles, results, support data or old operational rows. Only required
SchemaVersions and disabled RecoveryControl initialization remain. No startup
migration/seeding was added. The owner-only fresh-database check adds no table or
migration: 14 tables including SchemaVersions/eight SQL FKs are unchanged. Live
SQL/Azure/runtime/security/recreation still require future owner verification.
