> October 28 Final6 operational update: follow [Final6 alignment](Final6_Alignment.md) and [restricted SQL restore](SQL_Restore.md) for current naming, extraction, backup, diagnostics and cost verification. Earlier contradictory preparation notes below are superseded; they are not live evidence.

# Owner proof, early erasure and recorded submission

Current owner decisions, 26 October 2026. This is offline preparation for **Abdela**
to perform with Implementation Guidance. No command below has been executed against
Azure. Scripts default to preparation only; explicit stage/operation approvals and
actual prerequisites are still required. No automatic teardown is scheduled.

## Approved funding and working dates

`config/deployment-controls.json` records the approved CAD controls: planned ceiling
283.31, actual alerts 100/175/225, daily review/owner notification 15, inclusive
lifecycle forecast closeout trigger 240 and uncertainty reserve 43.31. Personal
contingency is at most 100 for unexpected costs only, never included in the plan.
Notify Abdela promptly if the forecast indicates it may be needed. Maximum deployed
duration stays 30 days. Verify the current CAD credit value, CAD budget currency,
eligible charges/tax and exact November 24 expiry instant before any paid stage.

The formal submission deadline is **December 12, 2026**. Early submission is allowed.
Working targets are **November 20 submission** and **November 22 completed cleanup**,
subject to actual verification/progress. These replace the previous December 13
cleanup intention. No exact target-day hour is implied; agree operational UTC times
before starting. The earlier credit/day limit governs even if submission is delayed.
Record and validate the live demonstration and created-resource inventory, submit
early, then perform verified cleanup before credit expiry. The deadline does not
authorize keeping chargeable resources alive until December.

### Portal budget reuse and distinct forecasts

First Abdela inspects the existing subscription budgets in the portal, confirming
currency, amount, period, scope, recipients and the approved actual notification
values. Prefer retaining the owner-created budget. `deploy.ps1 -Stage Budget`
requires `budgetAction=Reuse` or an explicit `Create` action; Reuse creates/changes
nothing. Create requires reviewed parameters with ownerRequestsBudgetCreation=true,
existingBudgetsReviewed=true and a live complete budget inventory with **no existing
subscription budgets**. Any existing or incomplete inventory stops creation for
owner review, rather than making a duplicate. Creation defaults false in ARM even
though cost controls themselves are now approved. Do not deploy the budget template
directly over a portal budget or create another under a new name to evade this guard.

The ARM notification percentages are generated from approved CAD amounts against
283.31. Azure's calendar-period forecast notification is informative; it is **not**
the project lifecycle forecast or an automatic closeout command. Maintain the latter
separately across all proof, regional/global, drill, tax, unbilled and cleanup costs.
At 15 daily or 240 inclusive lifecycle forecast, notify Abdela and follow the approved
review/controlled-closeout process. Keep reserve for uncertainty, not planned extras.

## Restricted Canada Central proof procedure

### A. Before executing anything

1. Abdela and Guidance complete the dated readiness checklist: actual CAD credit/
   expiry/tax and cost forecast, supported shared Linux B1/Python/Functions runtime,
   ODBC Driver 18/native dependencies, regional Read availability, actual identities,
   resource names, source IPs, notifications and <=24h proof start/end. Approvals
   identify the exact subscription, actor object ID, stage, parameter/package hashes
   and expiry. Do not set verification flags until actual checks support them.
2. Deploy only Operations monitoring and the approved Central stack using the
   reviewed stage scripts. No Front Door/East/failover prerequisite for this private
   stage. Keep web public ingress default Deny (empty Front Door allow list), SCM
   restricted to operator CIDRs and authenticated owner access. No public bypass,
   localhost tunnel, new route, debug server or alternative backend is introduced.
3. With app/worker gates closed, Abdela/Database Admin applies the full 001–013
   checklist including GO batches, RCSI and each refusal guard. Configure the real
   web/worker SQL principals and least required Azure permissions; Database Admin
   broad access remains. Set the real vault secret securely; prove it resolves in
   the actual runtime without printing it. No dummy secret or unresolved reference.
4. Publish reviewed production packages and configure real identity-backed host/
   queue settings and authenticated Event Grid delivery. Verify actual scan topic,
   exact-file/lifecycle validation, queues, worker indexing, Read and SQL. Keep
   EMERALD_SUPPORT_ENABLED=false and EMERALD_RELEASE_ACCESS_READY=false.
5. Through the existing operator_serving_gate.sql reference, explicitly allow only
   the Central SQL serving-region permission needed for real worker processing.
   Activate only the necessary Central Functions backend/worker/queue/scan settings
   after dependencies are verified; no public web setting is opened. The deployed
   web app keeps EMERALD_SERVING_ENABLED=false and EMERALD_WORKERS_ENABLED=false.
   Approval and verification remain manual; this document does not execute them.

### B. Exact operator-only harness

Use `scripts/central_proof.py` and `scripts/operator_common.py`. Copy these reviewed
operator files **separately** to a private SCM directory, for example
`/home/data/emerald-operator/scripts/`, retaining their relative layout. They are
intentionally excluded from the production Web/Functions ZIP allowlists. Upload one
consented, real owner resume privately to the operator directory, never to Git or a
public static folder. Use a neutral filename for privacy. Record its SHA-256 locally,
not its contents, in the private approval. Remove the local copy after the proof.

The signed-in owner opens the existing authenticated, IP-restricted web SCM terminal.
Confirm this is the Central web app and real managed identity; if SCM does not expose
the identity endpoint or resolved Key Vault setting, stop and resolve that live
prerequisite. Do not substitute an operator token, fake adapter or secret. This is
an owner-run process inside the deployed app environment, not a local substitute.

Prepare a private JSON approval for operation `central-proof` with:

- Common fields: approved=true, operator=Abdela, actual subscriptionId/operatorObjectId,
  verifiedUtc and expiresUtc (fresh, no more than one hour apart).
- Exact webAppName, region=canadacentral, SHA-256 of deployed app.py and the consented
  resume, proofStartedUtc/proofEndsUtc with <=24h duration and before credit cutoff.
- Genuine attestations: publicIngressDeniedVerified, operatorScmRestrictedVerified,
  normalWorkerScanPathVerified, consentedRealResume, earlyErasureApproved and
  budgetAndCreditVerified. No default true evidence file is supplied.

After reviewing all arguments, **Abdela** runs the equivalent of:

```text
python /home/data/emerald-operator/scripts/central_proof.py --execute
  --approval-file <private-proof.approval.json> --app-root /home/site/wwwroot
  --resume <private-consented-resume.pdf> --report <new-private-proof.evidence.json>
```

Join the lines for the chosen shell. This command is not run by the assistant.
Without --execute the script only describes preparation. The process verifies
Central/site identity, closed deployed-web flags, artifact/file hashes, resolved
secret and proof window. It opens **no listener**. A process-local environment enables
only the existing app interfaces in that one process; it does not change Azure app
settings, Front Door, public ingress, support or any other process. Worker processing
continues separately through the normal managed-identity Functions/scan/queue flow.

The harness uses Flask's in-process HTTP client against the **actual production app**:
normal GET creates a real SQL session, normal secure cookies and hidden CSRF token
are used for normal POST, then the same owned processing/status/results endpoints
are checked. SQL ownership and region gates, CSRF, byte/signature limits, quarantine,
authenticated exact-URI/ETag scan and post-clean processing are not replaced or
patched. No scoring/extraction is run locally and no synthetic job is inserted.
No jobs yields the normal no-jobs result, never invented matches.

It records the opaque session hash immediately before upload; confirmed SQL upload
ID is written to a separate `.upload.json` receipt. It polls for at most ten minutes
and no later than proof end, reporting success only for actual completed state and
an HTTP 200 results page. It does **not** certify parser accuracy, all security cases,
regional recovery or erasure. Keep HTML, resume text, cookies and tokens out of output.
On failure retain the private receipts. A missing SQL upload receipt does not prove
no blob exists: inspect actual quarantine/orphan inventory and use the normal orphan
cleanup or scoped operator reconciliation. Do not invent an upload ID or absence.

### C. End the proof

Inspect real SQL/scan/queue/cleanup evidence, shared-plan memory/time behavior and
actual costs. Exercise denial/late/changed/blocked cases only through separately
reviewed real-service checks, never fabricated scan receipts. Stop intake, allow
normal work to drain, then close worker bindings/flags and SQL permission using
the existing operator gate; verify no live leases. Perform scoped early erasure below
before <=24h end. If checks/cleanup cannot finish, request **explicitly budgeted
continuation before the deadline**, not an assumed extension. Public/support gates
remain closed. No clock or deadline is backdated to make the proof appear complete.

## Bounded early erasure and support project closeout

This earlier **owner-authorized erasure** is within the approved maximum retention,
not a new retention period. Normal hourly cleanup, session expiry, day-27 preparation
and first-closure 30-day deadline remain unchanged. No SQL migration/table is added.
Use `sql/operator_early_cleanup.sql` as an operator-only SSMS reference, with inputs
edited in a private reviewed copy. Default approval bits are zero and phase Inspect
refuses execution. Web/worker roles receive no new grant; db_owner/dbo authority is
required. Each invocation is bounded to **one proof session/upload or one support
case**, with at most ten associated uploads before investigation is required.

1. **Review exact scope and drain work.** Use actual private receipts/request IDs,
   not a query by broad age or filename. Obtain consent/closeout authority and
   verify intake/worker gates are closed, no active leases, and actual non-deletion
   work is completed. Unfinished process/support work is never falsely acknowledged
   or purged. It must complete/reconcile through its normal workflow first.
2. **For support, finish handling first.** Helpdesk sends the actual delegated Gmail
   reply and supplies handling evidence. Database Admin uses RecordSupportReplyEvidence;
   Boards gets a subsequent valid closure where needed. Preserve the first observed
   closure and all deadline/reconciliation rules. Resolve actual BoardItemId, including
   ambiguous prior delivery; do not assume no item from an empty query. Early closeout
   requires an existing first closure and real Boards identity. Missing evidence is
   a blocker, not authority to backdate or extend anything. Normal deadline cleanup
   remains independent of this opt-in early path.
3. **SSMS Prepare.** Set OperatorApprovedEarlyErasure and WorkersQuiescedVerified
   only after real review. Select Scope=proof with exact SessionHash/UploadId, or
   Scope=support with exact RequestId; set Phase=Prepare. It locks/binds the scope,
   sets actual DeletionStartedAt only for support, and idempotently creates ordinary
   delete-blob/delete-board Outbox tasks from actual URI/ETag/BoardItemId. It does
   not mark a task complete, alter ExpiresAt/ClosedAt/ValidClosedAt, erase profiles
   or release a file. A proof session with no SQL upload is handled separately and
   still needs original-storage/orphan verification.
4. **Delete external data genuinely.** After authenticated owner CLI login, use
   `scripts/early_cleanup.py --execute --approval-file <private-approval>
   --report <new-private-report>`. The approval is fresh and operation=early-cleanup,
   exact actor/subscription, scope=proof or support, exact uploadId/sessionHash or
   requestId, sqlServer/sqlDatabase=emerald and one/two exact originalBlobEndpoints.
   Include real earlyErasureApproved, workersQuiescedVerified and orphanInventoryReviewed
   attestations. Support also names the actual Boards org/project/marker and, only
   after staff checks, gmailAndTrashVerified with an opaque mailEvidenceReference.
   Never include message content, signing secret, PAT, system key or personal data.
5. The executor uses Abdela's **explicit AzureCliCredential**, separate from runtime
   managed identities and not a credential fallback. It requires the signed-in
   object ID and selected subscription to match. It claims only prepared deletion
   tasks in that exact scope, renews normal leases, conditionally deletes each exact
   original-region blob/ETag and invokes the existing verified permanent Boards
   deletion adapter. Only genuine deletion/verified absence permits an ordinary
   acknowledgment. Permission, changed-file, network or generic errors keep work
   pending for retry. Busy leases are not success. Repeated runs respect existing
   genuine acknowledgments. It never creates a case or recreates an original file.
6. **Gmail/Trash is manual.** Staff verifies deletion of the exact case conversation
   and relevant attachments from the delegated mailbox and Trash. Preserve actual
   evidence privately. Only then may the executor record MailDeletionConfirmedAt
   using the existing SQL operation's actual recording time. It has no Gmail API and
   cannot verify staff assertions. If this step is missing, SQL erasure stays blocked.
7. **SSMS Finalize.** Review real deletion receipts, then run the same exact scope
   with Phase=Finalize. It requires completed file/Boards tasks and Gmail confirmation,
   with no live leases or unfinished work. It removes only scoped profiles/results,
   exact-file ScanInbox receipts, upload rows and the case (state events cascade).
   WorkerFailures lose scoped upload links, not their incident lifecycle. Completed
   consumed Outbox rows are removed only when safe. A session is erased only if no
   other upload/support case references it. Other sessions/data are untouched.
8. **Verify and finish.** Inspect actual scope absence, original/released storage,
   orphan inventory, Boards active/Recycle Bin and Gmail/Trash, in both accounts as
   needed. Empty SQL is not external deletion proof. An already-absent parent causes
   refusal and evidence review; it is never recreated to make a retry pass. Record
   provider backup/soft-delete responsibilities and residual cost, not a false purge.
   The executor report confirms only its external phase; Finalize confirms only SQL.

Repeat one reviewed case at a time for project closeout. Clear private proof files
and receipts under the owner's evidence policy after recording safe references.
Retain sanitized metrics, recording and resource list; do not export profile/message
contents as "evidence." If failure threatens credit/budget/day/deletion limits, notify
Abdela immediately for a bounded decision; contingency and extra time are not assumed.

## Live recording and resource-inventory procedure

Complete this while Azure is still deployed and after required release/security
verification. A proof harness run alone is not the professor's live deployment demo.

### Before recording

- Finish both regional stacks, manual SQL replication/listener, shared secret,
  global Front Door/custom WAF, monitoring and controlled-recovery checks. Preserve
  East worker/serving fences until the approved drill activates it. Confirm actual
  reviewed jobs/relevance/category/country, real optional salary and real aggregate
  counts; no sample postings or fabricated success. Accuracy evaluation remains
  deferred, but security/integration checks are not waived.
- Reforecast remaining recording/submission/cleanup time and cost. Schedule recording
  early enough to re-record and still meet November 20/22 working targets. Nothing
  in this repository schedules an Azure deletion or calendar job automatically.
- Use a consented real resume with identifying information removed where appropriate.
  Show normal user-facing outcomes, not its raw text, local private filename, contact
  details, cookies or support content. Hide portal account/email blades, keys, vault
  values, connection settings, token-bearing URLs and unsanitized logs. Do not weaken
  controls just to display a successful case.

### Export the actual created-resource list

Abdela runs `scripts/export_inventory.py --execute --approval-file <private-approval>
--output-directory <new-local-directory>` after explicit CLI login. Approval operation
is export-inventory with actual actor/subscription and fresh timestamps; optional
portalBudgetName selects the existing budget for metadata-only inclusion. Default
invocation is preparation only. The script performs **read-only** inventory calls.

It reads the three exact project groups, generic resource IDs and deployment-operation
targets (to include child/extension resources), then exports whitelisted **names,
types, groups, regions, SKUs and fixed purposes** as JSON and CSV. Group rows are
included. No app settings, vault values, blob/SQL content, log bodies, recipient email
addresses or identity tokens are exported. Secret/configuration targets are not read.
An unresolved GET/API/permission/purpose remains visibly unverified, never "absent."
No complete-architecture flag is set automatically. Output directories are new and
not overwritten. Use an ignored `.artifacts/` directory or a private owner location.

Compare the exported list against reviewed templates/deployment records. Confirm
both B1 plans and web/Functions apps, both SQL S0 databases and failover group, both
regional Storage/Queues/Defender/Event Grid/Read/Key Vault/network/monitoring stacks,
Front Door/WAF and global notification resources. Verify missing/inherited SKU fields
against actual parents; a blank SKU does not mean free. Verify child resources and
role/lock purposes; resolve every unknown before calling the list complete. Record
Entra's four groups and private Boards/delegated Gmail as separately managed external
dependencies, without exposing members, messages or email addresses.

### Record and validate

1. State date, deployed application revision and approved architecture. Show the
   live Front Door website and responsive navigation/banner. Identify resource
   groups/regions and actual B1/S0 SKUs using the sanitized inventory.
2. Demonstrate a genuine secured resume upload, actual scan/processing progress and
   SQL-confirmed results, or honestly show no qualifying matches if that is the real
   outcome. Explain salary is optional/informational and percentages follow 60/25/15;
   do not manufacture a five-match outcome. Show real active-job analytics and UTC
   retrieval time. Demonstrate safe unavailable/error/ownership behavior without
   exposing another person's data.
3. Show actual Contact Us/Boards workflow only after support is verified: real receipt,
   safe attachment handling and controlled staff lifecycle. Use actual consented
   requests only; show sanitized status/acknowledgment evidence, not messages/mail.
   If support is unavailable, state that limitation; do not claim completion.
4. Present measured recovery evidence or record an approved live controlled switch:
   source fencing, target checks, optional SQL promotion, session/result behavior,
   actual timing/data-loss observations and planned return. Do not fake an outage,
   secretly bypass readiness or describe Running state as recovery proof. Reforecast
   before extra drills/instances. Show the controlled manual decision, not secrets.
5. Save the recording locally, play it from start to finish, verify audio/readability,
   live workflow transitions, correct revision, inventory coverage and absence of
   secrets/personal content. Re-record if needed while services remain running.
   Save a second owner-controlled copy and file hash. Check that submission can play
   without depending on resources that will be deleted.
6. Submit the checked recording, created-resource inventory and required project
   material early (working target November 20; formal deadline December 12).
   Abdela verifies the upload/receipt and retains a local copy. Then perform the
   approved closeout and completed cleanup target November 22, before actual credit
   expiry and the 30-day maximum. Verify deletion and residual charges; no automatic
   success or automatic teardown is implied.

## Remaining live prerequisites

Current rates/credit/expiry/currency/tax and quotas; shared B1/Linux runtime/ODBC/
managed-identity feasibility in SCM and Functions; actual ARM/SQL execution and
permissions/concurrency; authentic scanning/Read/queue and denied paths; actual
Boards/Gmail closure/deletion; provider recoverable-copy handling; both-region
recovery/alerts; and an actual checked recording/inventory. These procedures are
implemented/prepared offline, not proof those services or assertions work live.


## Local preparation checks

231 automated tests pass, including the harness's real-form/CSRF transport and
refusal to treat an HTTP 200 unavailable page as completed results, scoped deletion
lease/permission/lost-response behavior, actual-mail attestation boundary, SQL
retention guards, inventory filtering and approved budget/date controls. Artificial
inputs/adapters exist only in isolated automated tests. No owner tool was run with
--execute. SQL checks are static; actual ODBC/SQL transactions, resource API shapes,
SCM managed identity and all external deletion/recording remain live prerequisites.


### Files authored or updated for this approved follow-up

New: config/deployment-controls.json; this document; scripts/operator_common.py;
scripts/central_proof.py; scripts/early_cleanup.py; scripts/export_inventory.py;
sql/operator_early_cleanup.sql; tests/test_operator_preparation.py.

Updated: .gitignore; README.md; docs/Azure_Runbook.md;
docs/Backend_Implementation.md; docs/Completion_and_Database_Review.md;
docs/Implementation_Plan.md; docs/Owner_Azure_Readiness_2026-10-26.md;
infra/build_templates.py; infra/budgets.json; scripts/azure-common.ps1;
scripts/deploy.ps1; scripts/publish.ps1; scripts/recovery.py; scripts/teardown.ps1;
tests/test_offline_corrections.py; tests/test_owner_readiness.py.

Other previously pending changes are preserved. Numbered migrations 001–013 and
Final Word sources remain unchanged. The complete worktree has 33 pending files;
this list distinguishes the current follow-up from the earlier readiness work.
The sandbox blocked temporary fixture-directory writes on one test invocation;
the final full suite passed with local test-file access allowed. No live operation
was used to resolve that test-environment limitation.


## Fresh recreation prerequisite before final teardown

Use [Fresh_Recreation.md](Fresh_Recreation.md) and scripts/recreation.py to prepare
and hash-verify the source/ARM/SQL/Web/Functions kit. Before final teardown, save the
finalized release record/commit and verified copies plus sanitized deployment
evidence outside the resources being deleted. Current pending work can only produce
a clearly marked candidate until finalization/commit is separately authorized.
Recordings and private proof/case receipts are never recreation inputs. No previous
application data, jobs/categories, backups, mail, secrets or populated parameters go
into the kit or Git. Future SQL is empty except required operational initialization;
all gates start closed. This does not authorize data recovery, extend retention or
renew the 2026 credit. External dependencies and later funding require fresh review.
