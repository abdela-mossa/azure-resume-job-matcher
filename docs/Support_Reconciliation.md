# Support reconciliation — approved offline completion, 22 October 2026

## Approved rules and implementation

Application stages remain New, In progress, Waiting for requester and Closed.
The exact source name `Resolved` maps to In progress, never automatic closure.
All other source names need explicit `boards_state_map` entries. The actual
private Boards process, work-item type, states and marker field remain unverified;
no process or additional state correspondence is selected by this milestone.

A Closed observation always records the earliest observed `ClosedAt`, even when
reply/completion evidence is absent, the event is late, or history conflicts.
This is a retention anchor, not a claim of completed handling. Deletion remains
within 30 days of that first closure. An earlier historical closure can shorten
the remaining window; reconciliation must never extend it.

A new closure is valid only if all three timestamps are no later than its actual
Boards transition time: verified Gmail reply, completed handling, and SQL's
server-generated evidence-recording time. The application then records the
subsequent `ValidClosedAt`. Later recording of evidence cannot validate an older
closure, even if the claimed reply occurred earlier or the closure arrives late.
No timestamps are invented or backdated. No Gmail integration has been added.

Premature closure presents as In progress, sets `PrematureClosure` and
`ReconciliationRequired`, and commits its history receipt and retention anchor.
After Helpdesk supplies evidence and a Database Admin records it, staff correct
the workflow and perform a **subsequent** closure. This can clear the premature
flag, but never resets `ClosedAt`. Reopening or history conflicts retain separate
operator flags. A conflict involving an already Closed stage returns it to In
progress for review rather than trusting disputed current history.

Reopened originals retain `RetentionHold` as an attention flag, **not a hold on
deletion**. Helpdesk creates a new linked follow-up case; no old message or
attachment is automatically copied. Reconciliation cannot authorize retention
extension, cancel deletion, or resurrect a deleted/deleting case.

## SSMS evidence handoff and migration

Owner review and later manual execution only: follow the complete fresh/upgrade checklist in Database_Corrections.md through 009; apply versioned migrations 001–009
in order with serving and worker gates closed. Migration 007 remains independently
usable for analytics. Migration 006 maps legacy Resolved to In progress. Migration
008 adds metadata-only event receipts, reconciliation fields and the
`dbo.RecordSupportReplyEvidence` procedure. Existing Closed cases retain their
original deadlines and return to In progress for evidence/workflow review;
no legacy evidence is fabricated. History polling restarts from revision zero
to reconcile old history; already applied old events cannot silently overwrite
current state. Investigate legacy flags and overdue cases before reopening gates.

1. Helpdesk checks the real delegated Gmail sent reply and completion of handling.
2. Helpdesk gives verified UTC event times and the case reference to Database Admin.
   Helpdesk still has no SQL access or quarantine attachment access.
3. Database Admin uses `sql/operator_support_reply_evidence.sql` in SSMS, explicitly
   replacing its refusal defaults and confirming case-specific verification.
   It invokes the prepared procedure, not a public or worker endpoint.
4. The procedure locks the case, refuses deletion-in-progress and conflicting
   evidence, stores the server recording time, and makes identical retries safe.
   It changes no state, revision or retention deadline. Web/worker roles cannot
   execute it or update the protected evidence columns. Database Admin retains
   approved broad permissions; this procedure is the audited operating procedure,
   not a claim that a broad administrator is technically unable to bypass it.
5. Staff correct Boards and record a later valid closure after the SQL recording.
   Boards delivery is not evidence of email. Check clock synchronization; clock
   discrepancies fail closed and require investigation, not a timestamp bypass.

Only timestamps and source-state/revision metadata enter these records. Do not
put email bodies, recipients, attachment contents or secrets in evidence, errors
or logs. No website administrator dashboard is introduced.

## Repeated events, concurrency and failed history

`SupportStateEvents` keys each receipt by case, source revision and a hash of the
normalized stage/source name/UTC transition time. A duplicate never reevaluates
closure eligibility. Conflicting versions of a revision remain separately
recorded and flag operator review; they are never silently overwritten.

The repository locks the parent case with UPDLOCK/HOLDLOCK before reading receipts,
evidence and state, then inserts the event and updates state in one transaction.
The evidence procedure takes the same parent lock. SQL rollback leaves both
uncommitted; retry is safe. Out-of-order delivery is sorted by source revision.
Unseen stale revisions or backwards transition times record their observation,
retain/shorten a closure deadline when applicable, and flag inconsistent history
without rolling current state backwards. These are SQL design/static/test-double
checks; real lock contention and transactions still need SQL Server verification.

`BoardHistoryRevision` is separate from `BoardRevision` (latest applied state).
An unmapped/malformed event keeps the history cursor unacknowledged for retry;
other known transitions, especially closures, still get processed. Other cases
continue. A successfully recorded premature closure may acknowledge history,
because its durable flag and event remain; its duplicate cannot become valid
merely because evidence was added later. Missing/unavailable history flags review
and retries, never guesses a state. Resolving a mapping/history discrepancy needs
Database Admin/operator review of receipts and the actual Boards history; no
automatic conflict reset or unsupported history repair tool is introduced.

Reconciliation flags contribute to existing numeric `retention_holds` monitoring;
this metric counts attention flags, not authorization to retain data. The worker
also emits the existing `boards_sync_failed` signal after processing its batch
when reconciliation is needed. No personal content is included in telemetry.
Verify alert routing and staff response before enabling production workers.

## Deadline and deletion responsibilities

Cleanup starts on day 27 and retries before day 30; day-29 outstanding records
alert. It depends on earliest `ClosedAt`, **not** State, ValidClosedAt, evidence,
RetentionHold or ReconciliationRequired. Late discovery of a day-27/overdue closure
requires immediate cleanup/operator escalation; it does not earn another 30 days.
The receipt table cascades with final SQL case deletion and cannot retain history
indefinitely after case deletion. Deletion already in progress cannot be reversed
by a late workflow event.

Delete quarantine originals and released attachment copies, permanently destroy
Boards items, delete Gmail case emails and empty Trash, then confirm actual mail
cleanup and external acknowledgments before final SQL personal-data removal.
Do not fake acknowledgments to meet a deadline. Failed acknowledgments require
urgent operator action. Verify Basic-slot availability and narrowly scoped private
project deletion permissions for both Functions identities; Basic alone does not
authorize permanent deletion. Preserve the three staff Basic assignments.

SQL backups/PITR, Blob versions/soft delete and provider recoverability periods
need owner verification/documented responsibilities. Restores must preserve
original expiry/deletion deadlines and replay deletion obligations. Reconciliation
does not imply that Gmail, Boards, attachments or backups were actually erased.

## Evidence and remaining blockers

`tests/test_support_reconciliation.py` covers premature/subsequent closure,
non-retroactive evidence, missing evidence, duplicate receipt, stale/conflicting
history, backwards times, reopening, deleting/deleted cases, transaction failure,
poll-cursor isolation and continued processing after an unmapped event. Tests use
isolated inputs only. Existing policy, upload, security, parsing, analytics and
presentation regressions run unchanged in scope; no public UI changes are made.

No offline support policy decision remains outstanding for the approved rules.
Real Boards process/type/state mapping/marker confirmation and actual project
configuration remain required before activation. Verify migrations and procedure
permissions, lock/concurrency behavior, trigger compatibility, authenticated
history pagination, effective identity permissions, alert delivery and end-to-end
delete/retry behavior in live SQL/Azure/Boards later. Manual Gmail evidence and
backup/soft-delete duties need operational verification. These tests prove none
of those live properties. Azure provisioning stays paused; the owner executes
all Azure work. No services/dependencies are added. Preserve $200 total lifecycle
budget and maximum 30 deployed days.

## Planning & Architecture handoff

Approved support amendment: Resolved means In progress. Premature Closed records
first observed closure/deletion deadline and a reconciliation flag; later evidence
cannot validate that timestamp. Helpdesk supplies verified delegated Gmail reply
and completion evidence; Database Admin records it with the SSMS procedure. Staff
may correct workflow and close subsequently, while deletion stays within 30 days
of first closure. Follow-ups are new linked cases with no copied content or
retention reset. Duplicate/retry/out-of-order handling and independent history
cursor are prepared offline; reconciliation never blocks cleanup. Actual Boards
process mapping, effective Basic licensing/permissions, SQL behavior, Gmail and
external deletion remain verification requirements. Later approved Final-source
updates should replace conflicting five-state/Stakeholder wording; source files
are unchanged. Final topology, approved UI, $200 budget and 30-day maximum stay
unchanged; provisioning and deployment remain paused.

## Completed offline checks

The complete existing suite plus focused reconciliation tests passed: 145 tests.
`pip check` found no broken requirements; `git diff --check` passed. All SQL checks
are static or cursor doubles, and serial-order decision tests do not prove live
concurrent locking. No live services, provisioning, deployment, commit or push
occurred. All earlier pending work remains uncommitted and preserved.

## Manual follow-up relationship and retention correction

Follow-ups use a manual Boards relationship, never a new SQL relationship table.
See [Database_Corrections.md](Database_Corrections.md) for reviewed relationship
configuration, no-copy/no-recreation instructions and deletion behavior. Expired
support ownership hashes are distinct from expired resume content. Completed outbox
cleanup waits for required acknowledgments; WorkerFailures drops expired upload
links and purges acknowledged incidents after the approved seven days. No integration
or manual link can extend the original first-closure deadline.
