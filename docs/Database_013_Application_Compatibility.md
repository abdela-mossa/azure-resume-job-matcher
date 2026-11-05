# Application compatibility with Azure SQL 001–013

Date: November 5, 2026. Approved database: `emerald`. Migration 014 remains deferred.

## Result and evidence boundary

The website and background repository now target migrations 001–013. Support
intake, automatic Boards case delivery and staff case retrieval are deliberately
unavailable in this application release, even if their environment gates are set
to true. Other supported behavior and the website design are preserved.

The owner reports that 001–013 were applied, the final read-only check passed,
and the empty database has 14 tables including SchemaVersions and eight foreign
keys. This task performed source review only; it did not independently connect
to that database. No tests, application startup, worker startup, Azure commands,
SQL execution, deployment or data seeding were performed. No SQL file was edited.

No AGENTS.md was found in the repository or its ancestor directories. Reviewed
README, Database_Release_013, Approved_Policy_Decisions, Backend_Implementation,
Database_Redundancy, and the Contact_Us_Next_Local_Change_Plan; migration definitions
001–013 are the schema authority. Existing documentation describing a 014-enabled
support MVP is historical/future work and does not enable it in this release.

## Files changed for this task

| File | Change |
| --- | --- |
| `emerald/schema_compat.py` | Central source-level refusal for support capabilities absent from this release. No environment override, schema probe or network access. |
| `emerald/config.py` | Support validation fails closed; web, resume, scan, queue and Boards cleanup configuration remain independent. The existing Contact availability rendering therefore stays disabled. |
| `emerald/service.py` | Reject Contact intake and support transfer before database or external writes. Pump requests only non-support work. Existing resume, retention, cleanup and state reconciliation remain intact. |
| `emerald/repository.py` | Replace the two 014-only SQL operations with explicit unavailable errors before connection acquisition. Reject direct support receipt creation. Always exclude support deliveries in outbox claims, including when a caller passes `include_support=True`; preserve attempts on those rows. Return claim results through an explicit table variable using only 001/005 columns. |
| `README.md` | Add the current compatibility outcome and report link above older milestone notes. |
| `docs/Database_013_Application_Compatibility.md` | This summary, database-operation inventory, limitations and later checks. |

The working tree already contained extensive modified/untracked work when this
task began. It was preserved. The GitHub commit isolates the compatibility edits
against the existing committed baseline; it does not publish unrelated pending
infrastructure, UI, support, test or operator changes. In particular, the pending
staff API files and deferred migration remain local work. The local repository's
staff_case method now refuses access without executing SQL, so those pending
callers cannot query the absent procedure either. No GitHub workflow was added or
changed to deploy anything.

## Full database-operation trace

Runtime composition is `app.py` → `emerald/runtime.py` → `Backend` →
`SqlRepository`. `ManagedSql` in `emerald/azure_adapters.py` supplies an encrypted,
parameterized ODBC connection; it does not install or migrate schemas. Root
`function_app.py` imports `azure_functions/function_app.py`; the queue, scan,
outbox, cleanup, synchronization, poison and monitoring handlers use the same
repository. The standby observation executes only `SELECT 1 AS available`.

All query/query_write/cursor.execute paths in application, worker and operator
Python source were inspected, including dynamically assembled support-state
column lists and lease assignments. SQL scripts and non-Python application and
operator sources were also searched for additional consumers. No additional
014-only runtime database object references were found beyond the two removed
SQL calls. References in deferred SQL, historical documentation and tests are
not executed application calls.

| Repository methods / caller | Approved definitions and behavior |
| --- | --- |
| `transaction`, `query`, `query_write` | SQL Server transaction/session settings and parameter binding; no schema changes or migration-on-startup. |
| `session`, `create_session` | Sessions SessionHash/CsrfToken/CreatedAt/ExpiresAt, 001; ownership and 24-hour expiry unchanged. |
| `serving`, `set_serving_region`, `recovery_lock` | RecoveryControl singleton and revision, 001; built-in DATABASEPROPERTYEX/sp_getapplock. Recovery writes remain operator-only. |
| `reserve_quota`, `reserve_bytes` | UsageCounters CounterDate/Meter/Used, 001; existing serialized lifecycle quotas unchanged. |
| `add_upload`, `create_upload`, `request`, `latest` | Uploads base identity/content/state/scan/expiry fields, 001; no retired stored BlobName/ReleasedUri/ReleasedETag. SourceUploadId is from 013 and is not an FK. Blob basename is derived from BlobUri. |
| `jobs`, `add_reviewed_jobs` | Jobs relational identity/posting facts, JobDetails and salary fields, 001/011/012. EXEC SaveReviewedJob uses the final 012 named parameters RecordId, JobDetails, Active, RequirementsReviewed, AvailabilityVerified, SalaryProvided, SalaryMin/Max/Period/Currency. No JobSkills access; no Jobs.Payload access. Maintenance remains administrative, with no web/worker EXECUTE grant invented. |
| `job_analytics`, `emerald/analytics.py` | Jobs.Active/AnalyticsCategoryId/AnalyticsCountry and AnalyticsCategories.CategoryId/Label, 007; existing RCSI check and GROUPING SETS retained. Empty data produces real zero counts. No category seeding or inferred labels. |
| `scan_result`, `_apply_scan`, `reconcile_scans` | ScanInbox event hash/URI/ETag/Clean/ReceivedAt, 005; ExpiresAt, 010. Uploads scan lifecycle, 001/005. Durable process Outbox entries, 001. No retired ScanEvents access after 009. |
| `claim_processing`, `complete`, `fail_processing`, `results` | Uploads state/lease/attempt/result fields, 001; QueuedAt/CompletedAt, 005. Profiles and Results payload/rank/job/upload FKs, 001. No extra retained personal-detail columns or permanent resume storage added. |
| `claim_outbox`, `_lease_write`, `renew_outbox`, `ack_outbox`, `retry_outbox`, `defer_outbox` | Outbox identity/kind/aggregate/payload/availability/attempt/completion fields, 001; LeaseToken, 005. Claims always exclude Kind='support', but process/delete-blob/delete-board work remains eligible. No 014 latch read or write. |
| `support_receipt`, `existing_receipt`, `support`, `has_support_attachments`, `pending_attachments` | Base SupportRequests and Uploads fields, 001; DeletionStartedAt, 005. Receipt creation is now explicitly unavailable, including direct repository calls; existing read/cleanup helpers use approved fields. |
| `released_attachments`, `add_release_copy`, `set_board_id` | Approved support/upload fields, leases, ownership and clean checks, 001/005/013. HasReleaseCopy is a query alias based on SourceUploadId, not a missing stored column. Existing helpers are retained; no new support delivery or release is authorized by this change. |
| `cases_to_sync`, `support_state`, `flag_support_reconciliation`, `synced_revision`, `note_sync_attempt` | BoardRevision/BoardSyncAt/RetentionHold/DeletionStartedAt, 005; approved stages/reply and handling evidence, 006; BoardHistoryRevision/ReplyEvidenceRecordedAt/ValidClosedAt/BoardStateChangedAt/ReconciliationRequired/PrematureClosure/HistoryIssue and SupportStateEvents, 008. Dynamic update lists do not write protected reply evidence. |
| `prepare_cleanup`, `confirm_mail_cleanup` | Approved Sessions/Uploads/Profiles/Results/Outbox/SupportRequests/ScanInbox/WorkerFailures fields, 001/005/008/010/013. Existing acknowledgment ordering, source/copy cleanup, first-closure retention and mail deletion confirmation preserved. SupportStateEvents cascade belongs to 008. No new retention or deletion policy. |
| `record_poison`, `operational_counts`, `alertable_failures`, `has_blob` | WorkerFailures Reference/UploadId/CreatedAt/AcknowledgedAt, 005; other approved upload/outbox/support state fields as above. Operational counts retain no resume contents. |
| `begin_board_create` | Previously UPDATE Outbox.BoardsCreateStartedAt from 014. Now raises unavailable before any connection or HTTP authorization; does not replace the latch with Attempts or a process-local flag. |
| `staff_case` | Previously EXEC ReadSupportCase from 014. Now raises unavailable before any connection; no broad SELECT replacement and no borrowed web/worker identity grants. |
| `scripts/early_cleanup.py`, `scripts/maintenance.py` | Additional direct queries use Uploads.UploadId/Kind/SessionHash/SupportId, SupportRequests.RequestId/ClosedAt/BoardItemId/DeletionStartedAt, and Outbox lease/attempt/payload/completion fields from 001/005. Inspected, not executed or changed here. |
| `scripts/recovery.py` | Calls recovery repository helpers and built-in writable-database check; no 014 objects. Inspected, not executed or changed. |

Final table inventory from the approved definitions: Jobs, AnalyticsCategories,
Sessions, SupportRequests, Uploads, Profiles, Results, Outbox, RecoveryControl,
UsageCounters, ScanInbox, WorkerFailures, SupportStateEvents and SchemaVersions.
001–013 also define SaveReviewedJob, RecordSupportReplyEvidence,
JobDetailsHasNoCurrentFacts and SupportAttachmentLimit. The application does not
invent grants or bypass the protected evidence procedure. The 014-only column,
PreserveBoardsCreateStart trigger, ReadSupportCase procedure and
emerald_support_reader role are not required by any enabled runtime path.

## Unavailable features and decisions

- New Contact submissions: SQL 013 could store a receipt, but the current approved
  minimized support design cannot safely deliver or expose it to staff. Accepting
  requests that cannot be handled would mislead visitors. The existing page uses
  its unavailable rendering; no receipt or success is fabricated.
- Automatic Boards Issue creation/delivery: deferred 014 provides the persistent
  irreversible create latch. Attempts is not an approved substitute. Restoring
  delivery requires separately approving the database capability and reviewing
  duplicate reconciliation, legacy replay and failure behavior. This task neither
  recommends nor authorizes applying 014.
- Staff one-case retrieval: deferred 014 provides the least-privilege procedure
  and dedicated SQL role. Restoring it requires separate approval of that database
  boundary, staff identity/authorization, hosting, auditing and actual permissions.
  Broad table access or use of the worker identity is not an acceptable fallback.

No unresolved schema mismatch remains in an enabled path from this source review.
Live SQL syntax, effective identity permissions and integration behavior are not
proven by source inspection. Enabling/deploying services remains separate work.
The database is empty, so real reviewed job/category preparation is still needed
for useful matching/analytics; it was explicitly excluded from this task. With
no jobs, the existing supported no-jobs behavior remains honest.

Resume handling is unchanged: temporary private quarantine and scan gates,
bounded extraction, session-bound profile/results expiry and cleanup remain.
No resume contents, extracted personal details, credentials or permanent files
were added to logs or storage by these changes.

## Tests and checks for later authorization

None were run for this task. Existing test expectations for successful support
submission/delivery/retrieval may need adjustment to this intentionally disabled
013 release; a failing old success-path test must not justify removing the guard.

- `tests/test_backend.py`, `test_support_mvp.py`, `test_outbox_delivery_safety.py`,
  `test_staff_completion.py`: review disabled support behavior, no SQL/HTTP calls,
  no receipt creation, and preservation of pending support attempts. Test direct
  repository calls and `include_support=True` as well as service calls.
- `tests/test_pages.py`, `test_production_ui.py`, `test_upload.py`: verify Contact
  stays unavailable even with support=true and normal public/resume UI is preserved.
- `tests/test_scan_lifecycle.py`, `test_storage_authority.py`,
  `test_database_completion.py`, `test_support_reconciliation.py`,
  `test_boards_deletion.py`: verify scan deadlines, leases, 013 source identity,
  protected support evidence, cleanup and deletion remain correct.
- `tests/test_job_analytics.py`, `test_salary.py`, `test_job_relevance.py`:
  verify real zero/no-jobs behavior and relational job/salary authority.
- `tests/test_recreation.py`: review exact 001–013 package guards. Existing
  deployment-approval and dirty-tree restrictions remain in force; removing known
  014 references is not deployment approval.
- A separately authorized Azure review can validate actual schema, effective
  web/worker permissions and transactional/concurrency behavior. Do not run
  network integration tests, migrations, operator execution switches or any
  application process against Azure without that authorization.

Source searches and Git diff review were used to inspect the edits; these are
not a test pass or evidence of a successful live database integration.
