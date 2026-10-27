# Owner Azure implementation readiness

Review date: 26 October 2026; updated with the owner-approved controls and recording/closeout decisions. Branch `main`, starting commit
`1e91b64880609c502a46c27b459119b4d2401391`; working tree was clean before this task.
All changes from this review remain uncommitted. No account, live price, quota,
resource, permission or SQL catalog was queried. No dependencies were installed.
Only local code/templates/scripts/docs and isolated tests were used.

## Authority and source comparison

The following exact files were read, including embedded diagrams, without editing:

- `D:\GBP\WIP\Resume Scanner\Proposal\Final\Final-2\Emerald_Project_Proposal_Final4.docx`
  SHA-256 `cc51fb19cc572dc9de5ddd452d0c4812e8b190c211e348e45294196258e24c14`.
- `D:\GBP\WIP\Resume Scanner\Prof Ali\Final\Final-2\Emerald_Architecture_Final_Aligned4.docx`
  SHA-256 `32a462f661ae4ccae36ea502f5ed4285ff04eaf4917ac6b2a2a91f8777c60853`.

The proposal's architecture image and Aligned4's architecture image are byte-identical.
Both show two shared regional Linux B1 plans, S0 SQL/failover listener, independent
regional Storage/Queue/Read/scan services, Key Vault, outbound subnet/NSG, global
Front Door Standard/custom WAF and monitoring, and external Entra/Boards staff tools.
The proposal ER image shows **14 tables and eight solid SQL FK arrows**. Its dashed
SourceUploadId copy-to-original loop has no FK. This agrees with the executable
schema through 013 and the current inventory/ERD. Nothing requires an architecture
redesign. Representative-resume accuracy evaluation remains deferred; this does not
defer security, resource-bound or live integration verification.

**The owner's budget amendment in this task supersedes Final4's CAD 200 table and
old 180 teardown threshold.** Those Word sections are confirmed outdated funding
assumptions, not permission to alter the Final documents here. US$200 is the credit
denomination, not a second spending allowance. CA$283.31 is its currently displayed
equivalent, which can change. CA$100 out-of-pocket contingency is only for unexpected
costs, excluded from all planned spending. Notify the owner promptly if a forecast
or declining credit value indicates it might be needed. No CA$383.31 working budget.

## Discrepancies and boundaries

| Finding/classification | Evidence | Correction or remaining requirement |
|---|---|---|
| Confirmed pre-scan contradiction | app.validate_format unzipped/XML-parsed DOCX; Backend.upload/contact called validate_document before quarantine. Final4 requires basic checks only first. | Replaced pre-scan parsing with validate_upload: 5 MB/type/basic signatures only. Deep resume checks remain after exact-file Clean claim; clean original support attachments now receive deep validation before copying. The copy still requires its own clean scan. |
| Confirmed old cost controls | Generator/actual budgets.json used 200 and 50/75/87.5% = 100/150/175; runbook matched 175, proposal said 180. azure-common/recovery enforced 200/180. | Approved working amount now 283.31 CAD. Approved actual alerts are 100/175/225, daily review 15 and inclusive lifecycle closeout 240. Explicit stage approval remains required; portal budget reuse is preferred. Execution guards require an inclusive forecast/cutoff and reject contingency as planned funding. |
| Confirmed staging inconsistency | Runbook said deploy global first but also defer global paid time. Regional actionGroupId was required but unused. | Operations deploys the same Action Group/Service Health separately, without Front Door. Global retains Front Door/WAF for its later stage. Removed unused regional parameter; empty frontDoorId produces no web allow rule, default Deny. |
| Confirmed stale migration guidance | Current runbook primary checklist linked through 009 and review resolution said through 010. | Fresh checklist is 001–013, including complete GO batches and prerequisites; 14 tables/eight FKs confirmed statically. No historical migration changed. |
| Historical licensing source note | Boards_Access still said the Final source needed the Basic amendment; Final4 already includes it. | Historical note corrected. Actual remaining free slots, process mapping and effective project/deletion permissions remain live release blockers. |
| Configuration/build prerequisite, not verified availability | ARM selects PYTHON\|3.13 for both apps, Functions ~4; pyodbc is pinned but package does not install Linux ODBC Driver 18. | Explicit Linux remote-build flag added for Functions; source-only allowlists retained. Verify both supported stacks, native wheels, ODBC/Entra auth and extension indexing before spending/activation. If B1/shared runtime cannot support them, stop for a separate decision; no added plan/VM/registry. |
| Configuration/security verification | Managed identities and scoped role assignments prepared; SQL users and exact firewall IPs require actual identities. Service endpoints/Route All/NSG, Defender publishing/Event Grid system-key delivery and Helpdesk network path are not proven. | Owner must validate each path and denial with real services. Keep Allow Azure services off and no 0.0.0.0 SQL rule. Do not loosen firewalls or set readiness flags to make a check pass. |
| Monitoring verification | Fixed numeric telemetry, host settings, console diagnostics, KQL and alerts are prepared, not delivered evidence. | Verify worker AppTraces/web Console ingestion, query schema, AAD telemetry support, no PII, email/mobile delivery and intentional standby expectations. Alert rules stay disabled until actual measurements exist. |
| Recovery verification | recovery.py uses fresh evidence, an East blob lease, disabled origins, SQL gate and optional SQL promotion; actual app/SQL checks are limited. | Real scan/Read/application probes and secret parity must supply fresh evidence. Management Running plus writable SQL alone does not prove recovery. Drill planned/forced/all-unhealthy/failback; no RTO/RPO guarantee. |
| Prepared closeout requiring live verification | Automatic support erasure starts day 27; a new session expires 24h after its own creation. Neither is tied to proof/teardown clock. | Operator-only central_proof.py, early_cleanup.py and operator_early_cleanup.sql now prepare the bounded path. Rehearse genuine external deletion/SQL finalization before opening support; deadlines are unchanged. Never extend deadlines or invent acknowledgments. |

Optional salary, current Jobs authority, historical Results.Payload, exact scoring
60/25/15, pre-rounding 60% qualification, skills/ascending stable-ID ties, five-result
maximum and reviewed relevance rules are unchanged. No artificial records, simulated
receipt, external AI connection or public UI change was added. Azure SQL remains the
only runtime job database; 30–50 reviewed launch postings, uncapped collection and
all 128 collected records remain the data-preparation plan. Complex requirements
stay inactive until reviewed; the 20-category catalogue remains inactive.

## Approved cost controls

| Control | Approved CAD value | Meaning |
|---|---:|---|
| Actual-cost alerts | 100 / 175 / 225 | Early awareness, reforecast, then urgent headroom review. Not either old 100/150/175 or 100/150/180 set. |
| Daily review threshold | 15 | Review both reported daily spend and expected unbilled burn; notify owner, inspect metered usage and recompute lifecycle. Not a daily budget reset or automatic cap. |
| Inclusive lifecycle-forecast trigger | 240 | Start controlled closeout/teardown when the best available total forecast reaches this amount, including incurred/unbilled costs, remaining stages, drills, tax and cleanup. |
| Reserve below working ceiling | 43.31 | Extra uncertainty/delayed-charge margin after the forecast already includes normal tax and cleanup. Contingency is not this reserve. |

**These control values are now owner-approved.** Their source is
`config/deployment-controls.json`. The budget generator encodes actual CAD 100/175/225
and calendar forecast notification at the percentage corresponding to 240; the
calendar forecast does not replace the separate inclusive lifecycle calculation.
The budget period can include earlier/unrelated spend; verify currency, scope and
period in the existing portal budget before any creation. Stage Budget with
budgetAction=Reuse makes no change. Explicit Create requires reviewed creation
parameters and a complete live subscription-budget inventory with no existing
budgets; otherwise it refuses to duplicate the owner-created budget. ARM defaults
ownerRequestsBudgetCreation=false. No notification automatically tears resources down.

Execution approval records for deploy/publish require CAD totalBudget=283.31,
maximumDeployedDays=30, costControlsAgreed, creditExpiryVerified, billingCurrencyVerified,
currentCreditValueVerified,
forecastIncludesTaxAndCleanup, forecastTeardownCad=240 and current
predictedLifecycleCost, lifecycleStartedUtc, lifecycleCompletionUtc, creditStopUtc,
expiry and verified prerequisites. PrimaryProof additionally binds proofStartedUtc/
proofEndsUtc to <=24 hours. FullDeployment needs budgetedContinuationApproved.
Recovery requires agreed inclusive forecasting/continuation and fresh technical
evidence too. These are attestations requiring actual owner checks, not flags to
set automatically. No credentials belong in evidence files.

The credit expires **November 24, 2026**; exact time/timezone and eligible tax/charges
must be verified by the owner. Until then, scripts refuse a creditStopUtc later
than **November 24 00:00 UTC**, a conservative boundary, not a claim of actual expiry.
Working targets are **November 20 submission** and **November 22 completed cleanup**,
subject to actual progress and verification; agree exact operational UTC times with
Guidance. The formal deadline is **December 12**, and early submission is acceptable.
Record the live demonstration and actual resource list while Azure runs, check both,
submit early, then complete verified cleanup. These targets replace the earlier
December 13 cleanup intention; no teardown is automatically scheduled.
The earlier limit applies. Pausing/stopping an app neither stops
its plan bill nor restarts a lifecycle clock. Do not count on tax being credit-covered;
if predictable tax must be paid separately, resolve funding before deployment rather
than treating it as unexpected contingency.

### One lifecycle estimate, not separate proof and deployment budgets

Final4's old planning table gives CAD 138.28 before tax for 21 dual-region days:
B1 plans 25.70, SQL S0 31.66, Front Door 34.71, Defender 19.15, scanning 1.06,
Read/storage/logs/secrets/traffic allowance 25 and additional scanning/Event Grid 1.
These are **historical document inputs, not refreshed prices or availability**.

An arithmetic-only example using those rates: one Central proof day without Front
Door adds about 1.82 fixed cost; 21 dual-region days **including recovery exercises**
use 138.28; two conservative cleanup days with fixed resources retained add 10.59.
Total about **150.69 before tax / 170.28 with illustrative 13% tax**, leaving 113.03
from 283.31 before unpriced differences and earlier spending. The 25/1/1.06 usage
allowances are pooled once for the entire lifecycle, not silently renewed per stage;
proof/retries/copies must consume the same caps. Operations monitoring is inside
the unitemized allowance, not a verified free item. Recreating resources may impose
minimum/nonprorated charges that this arithmetic does not establish.

This 1+21+2 example is **24 calendar days** and must be shortened if its actual start
would cross the credit cutoff. It is a feasibility illustration, not approval to
run for 24 days. Original Final4's 30-day comparison is not a scheduling entitlement
and excludes several uncertainties. Conditional arithmetic fits the working ceiling;
an owner-verified lifecycle estimate is still a prerequisite. If the full architecture
cannot fit after verified rates/eligibility, request a duration/funding decision.
Do not remove services, weaken controls or use contingency to make it appear feasible.

Refresh these inputs before creating paid resources:

- Current remaining/displayed credit, billing currency, actual expiry instant,
  already-incurred/unbilled spending and unrelated subscription commitments.
- CAD regional B1/S0 prices and billing granularity, Front Door minimum/base and
  requests/egress/custom WAF charges, Defender account/operation/minimum charges,
  scan quotas and repeat scans, Read model/region/page charges and retries.
- Both regional hours by stage; any approved brief second instance; SQL replica
  hours; cross-region SQL traffic, backups and deleted-database retention charges.
- Storage capacity/operations/queue/leases/dead letters, Event Grid delivery/retries,
  Key Vault calls/recoverable secrets, logs/retention/alert-rule/notification costs,
  VNet/service endpoint costs if applicable, and all traffic/monitoring allowances.
- Actual usage mix (up to 400 resumes, 100 cases, 1,000 Read pages and 5 GB scanning
  across all stages/copies/retries), initial pricing eligibility and tax treatment.
- Proof start/end, regional/global activation dates, drill hours, intake closure,
  deletion retry margin and residual backup/soft-delete costs after teardown.

## Staged owner checklist

### 0. Before any paid resource

Record the approved controls and verify actual portal currency/credit, exact proof window and lifecycle estimate/cutoff. Owner
checks subscription eligibility, providers/quotas, region/SKU/API/runtime availability
and existing resource usage; this review did not. Identify the four staff groups,
MFA/operator identities, Database Admin group on both servers, notification recipients
and narrow operator IPs. Review parameter declarations and private hashes; no broad
SQL firewall entry or public operator bypass. Review Linux package/ODBC path before
funding a test that cannot start. Review [the exact owner proof/closeout/recording procedure](Owner_Proof_Closeout_and_Recording.md)
and its scoped scripts before starting. Completion: signed owner stage approval, actual prerequisites and budgeted
<=24h window. Otherwise remain offline.

### 1. Restricted Canada Central proof, at most 24 hours

Create only the selected regional proof dependencies in the Central group: **one
Linux B1 shared by Flask App Service and Functions**, one Entra-only SQL logical
server/S0 database (direct server hostname for proof), one LRS Storage account with
quarantine/released/scan-deadletters/ops-locks containers and resumes queue, Defender
on-upload scanning, Event Grid topic/subscription, S0 Document Intelligence Read,
Key Vault/signing secret, outbound VNet/delegated subnet/NSG, regional workspace/
Application Insights/console diagnostics, role assignments and SQL delete lock.
Operations creates the same global Action Group/Service Health without Front Door.
Monitoring rules follow only after actual telemetry/query validation; Budget requires
agreed thresholds. Released container exists but no Helpdesk release/support is open.

No East plan/server/database, failover group, Front Door or WAF is required for this
private proof. An empty frontDoorId leaves web ingress entirely denied. Public web
and support settings remain false; SCM is restricted to reviewed operator CIDRs.
No temporary public allow rule, new endpoint, separate demo backend or scan bypass.
The prepared operator-only scripts/central_proof.py uses the same production app
through a private in-process HTTPS client with real dependencies and normal security
checks. Any serving flag is process-local and never changes the deployed site gate.
No separate public preview workflow is introduced. Only necessary worker/SQL serving
region permission may be activated after its dependencies are proven.

Apply migrations as listed below, configure each actual managed identity/SQL role,
set the vault secret securely and build/publish source-only packages. Confirm Driver
18 exists in both Linux runtimes; installed pyodbc alone is not sufficient. Confirm
FUNCTIONS_WORKER_RUNTIME=python, FUNCTIONS_EXTENSION_VERSION=~4, Python 3.13 support,
Always On, identity host/binding settings, Linux remote build and trigger indexing.
Host/queue storage RBAC and firewall propagation must actually work. Do not install
a separate VM/plan/registry or silently change the selected runtime architecture.

Verify bounded signatures before scan; real authenticated exact-URI/ETag scan and
signed lifecycle, early/duplicate/late/changed/blocked/unscanned behavior; queue
reference/claim/lease; post-clean PDF/DOCX structure/resource limits; Read extraction;
profile/result receipt and source/raw-text cleanup. Use only consented owner data
for real-service checks, never public sample jobs/profiles or invented scores.
No reviewed jobs means a normal no-jobs state, not seeded matches. Measure shared
B1 memory/time limits; conditional ODBC SQL writes, trigger OUTPUT INTO, RCSI and
transaction/concurrency behavior require actual SQL execution by the owner.

Completion: evidence of security denials, durable states, original/released-copy
isolation where tested, actual cleanup and cost. Stop/erase/teardown by the proof
end unless **budgeted continuation is explicitly approved**. Session expiry alone
will not complete cleanup for files uploaded after proof start; do not fake expiry.

### 2. Complete the regional/global architecture just in time

Only after proof acceptance/forecast approval, create East's selected regional stack
as a warm standby. Set primaryDatabaseId to the actual Central database for replica
creation; configure the manual failover group/listener; use that listener in both
apps after verification. Entra server administration, firewall rules and identity
resolution must be configured/verified on **both** logical servers; SQL data replication
does not provision those server objects. Verify both regional app/worker principals
in SQL, role membership, broad Database Admin authority and denied evidence writes.

Set the same signing-secret value securely in both vaults and verify parity without
printing it; configure session/CSRF compatibility. No automatic Key Vault sync.
Deploy Front Door Standard/custom WAF with origins disabled; update Central/East
web restrictions to its exact instance ID and service tag. Confirm HTTPS HEAD
/health/ready every 30s, 3 of 4 success, Central priority 1/East 2, request-time
serving gate and all-origins-unhealthy behavior. Keep East serving/queue/poison
consumers disabled; host/metadata standby observations must not run paid Read/scan
on probes. Confirm monitoring scope/active-origin dimension and global notifications.

Review SQL Proxy port 1433, outbound HTTPS/DNS, Route All and endpoint/firewall rules
for Storage/Queue/Key Vault/Read. No private endpoints added. Helpdesk read path must
pass both network checks and released-container ABAC, with no alternate quarantine,
resume, tag/write or SQL access. Basic slots for two Functions identities plus three
staff remain subject to actual free availability; no purchase is authorized.

Completion: final resources present, replication/listener healthy, compatible secrets,
both servers/identity paths tested, active/standby gates and alerts verified; no claim
that a management resource in Running state establishes application health.

### 3. Controlled recovery, reviewed data and release decision

Measure planned and explicitly accepted forced SQL switches, website-only recovery
retaining healthy SQL, unavailable source, both origins unhealthy and planned return
to Central. Use the existing East ops-lock lease for one operator, fence both origins,
close source/target workers, set the writable SQL region gate, verify target dependencies
and open only the ready target. No automatic failback or new recovery controller.
Forced failback is rejected; verify synchronization and unfinished work before return.
Record actual response/RTO/RPO against 60min/5min objectives, not guaranteed outcomes.
Files/queues do not replicate; resubmission and original-region cleanup may be needed.

Review/activate 30–50 real currently available jobs, salary evidence, controlled
category/country and per-job relevance rules. No workbook runtime or catalogue
activation. Confirm real SQL analytics/unavailable/zero states and five concurrent
sessions; a short two-instance test needs updated cost approval and prompt scale-down.

Before support opens: confirm process/state mappings, Basic capacity, marker field,
effective create/edit/permanent-delete permissions, independent released scan/access,
durable receipt/retries, evidence procedure and actual Gmail/Trash responsibilities.
Confirm the manual follow-up relationship name/direction. Do not equate Boards
delivery/Resolved with a Gmail reply. Support remains closed if before-teardown
cleanup below cannot be completed safely. Broader resume accuracy evaluation is not
a deployment prerequisite; live security/integration checks still are.

### 4. Close intake, complete erasure, then infrastructure teardown

Stop accepting new work early enough for staff response, evidence, external deletion
and retries. Stop ordinary processing only after its pending work has drained;
keep required cleanup/reconciliation access and monitoring available. Helpdesk replies
via delegated Gmail and supplies actual handling evidence; Database Admin records it.
First closure never resets; later evidence cannot backdate a valid closure.

Inventory every case and original/released blob in both accounts, pending Outbox work,
Boards active/Recycle Bin items and delegated Gmail/Trash. Current normal cleanup
starts on day 27, so **new cases cannot rely on the timer for earlier project closure**.
The bounded operator procedure is now prepared: SSMS operator_early_cleanup.sql
Prepare, scripts/early_cleanup.py for genuine external deletion, then exact-scope
SSMS Finalize. It never rewrites the within-30-day deadline or manufactures receipts.
It is owner-executed only; live verification remains a prerequisite.
If it is not ready, do not enable support. A 30-day retention maximum is not permission
to leave infrastructure/deletion responsibilities beyond the deployment budget.

Verify conditional blob absence/deletion for each exact file; permanent Boards absence
using supported active/Recycle Bin and permission semantics; Gmail **and Trash** erased
by responsible staff; database records purged only after required confirmations. Lost
responses, 401/403 and generic errors are not proof of deletion. Preserve unresolved
receipts for retry, alert the owner promptly if cleanup risks budget/credit/day limits,
and seek a specific decision; never silently extend retention or use contingency.

Export sanitized evidence without content/secrets. Record provider backup/soft-delete
durations, residual charges and responsible owner; do not assert recoverable copies
were purged. Teardown requires actual supportCleanupVerified, zero
pendingExternalDeletionCount and backupAndSoftDeleteResponsibilitiesRecorded, not
invented success flags. Existing groups only are inventoried against approved IDs;
remove only the approved SQL lock; regional groups precede global monitoring. Budget/
Entra assignments/Boards/Gmail cleanup is separately scoped; never delete a shared
tenant or organization. Confirm completion and residual costs manually afterward.

## Fresh database and operator scripts

Apply in this exact order to the current writable server/listener, with serving/
workers closed and reviewed backups/retention. Never run at application startup:

`001_initial.sql` → `002_permissions.sql` → `003_save_reviewed_job.sql` →
`004_attachment_constraints.sql` → `005_offline_corrections.sql` →
`006_approved_support_stages.sql` → `007_job_analytics.sql` →
`008_support_reconciliation.sql` → `009_database_completion.sql` →
`010_scan_lifecycle.sql` → `011_jobs_details_salary.sql` →
`012_job_authority.sql` → `013_file_authority.sql`.

Read complete scripts, including every GO batch. Verify RCSI before 007 and objects/
effective permissions as well as SchemaVersions. 009 refuses nonempty/dependent
ScanEvents; 010 refuses unknown receipt lifecycle; 011 preserves Jobs JSON during
rename; 012 refuses conflicting metadata/salary/unique JobSkills/dependencies before
consolidation; 013 refuses mismatched blob/release identity before retiring duplicates.
Do not manually clear records or mark refused versions applied. Upgrade databases
require inspecting actual applied objects/versions; do not blindly rerun 001 or old
003 over the latest procedure. Do not put database migration execution into packaging.

Result: **13 application/operational tables + SchemaVersions = 14**, eight SQL FKs.
Secondary replicates the same schema/data. `analytics_counts.sql` is query reference;
`operator_serving_gate.sql`, `operator_support_reply_evidence.sql` and
`operator_early_cleanup.sql` are refusal-by-default operator references, not numbered migrations. They do not add
tables/versions. See Database_Corrections.md for full permissions/upgrade checklist.

## Exact handoff files for Implementation Guidance

Supply the two Final4 Word paths above plus this document and:

1. `docs/Azure_Runbook.md`, `docs/Completion_and_Database_Review.md`,
   `docs/Database_Corrections.md`, `docs/Database_Redundancy.md`,
   `docs/Boards_Access.md`, `docs/Support_Reconciliation.md`.
2. `infra/build_templates.py`, `infra/operations.json`, `infra/regional.json`,
   `infra/global.json`, `infra/failover.json`, `infra/scan-subscription.json`,
   `infra/attachment-access.json`, `infra/monitoring.json`, `infra/origin-alert.json`,
   `infra/budgets.json`.
3. `scripts/azure-common.ps1`, `scripts/deploy.ps1`, `scripts/package.ps1`,
   `scripts/publish.ps1`, `scripts/recovery.py`, `scripts/teardown.ps1`,
   `scripts/maintenance.py`; `config/azure.env.example`, `requirements.txt`,
   `gunicorn.azure.conf.py`, `host.json`, `function_app.py`,
   `azure_functions/function_app.py`, `emerald/config.py`, `emerald/runtime.py`.
4. `config/deployment-controls.json`, `docs/Owner_Proof_Closeout_and_Recording.md`,
   `scripts/operator_common.py`, `scripts/central_proof.py`, `scripts/early_cleanup.py`,
   `scripts/export_inventory.py`, `sql/operator_early_cleanup.sql`, and
   `tests/test_operator_preparation.py`. These are owner tools, excluded from public packages.
5. All numbered `sql/001_*.sql` through `sql/013_*.sql`, plus the four query/operator
   scripts named above. Runtime security/data contracts: `emerald/documents.py`,
   `emerald/scan.py`, `emerald/azure_adapters.py`, `emerald/repository.py`,
   `emerald/service.py`, and `tests/test_owner_readiness.py` with the existing suite.

Owner supplies privately: agreed thresholds/expiry/tax/cost evidence, stage timings,
region/runtime/ODBC checks, actual group/principal IDs and narrowly approved IPs,
parameter/evidence hashes, notification receivers, controlled proof-data erasure and
support closeout plan. Never send secret values, tokens, system keys or personal
resume/support content into the planning chat. These are inputs still needed, not
evidence this review inspected the account. The companion named by Final4 was not
supplied in these two directories; the repository inventory/ERD was checked directly.


## Local checks completed

- **231 automated tests passed**, including new pre/post-scan boundary, cost-policy,
  expiry/contingency refusal, proof ingress, Operations staging and closeout guards.
  Existing upload size/stream cleanup, scoring, salary, saved-result, scan/lease,
  retention/reconciliation and recovery regressions pass.
- Checked-in ARM JSON equals the standard-library generator, including Operations.
  JSON consistency is not Azure Resource Manager schema validation or what-if.
- Every PowerShell file parses. Operations/Primary deployment, teardown and recovery
  default paths print preparation only; no Azure command was run. Web/Functions
  packaging previews were checked before local source-only ZIP construction.
- Built ignored `.artifacts/Web.zip` (52 entries) and `.artifacts/Functions.zip`
  (28 entries); inspected allowlists and exclusion of tests/uploads/secrets/source
  documents. No dependencies were installed or bundled. Linux Oryx build, ODBC,
  native wheel compatibility and actual startup remain unverified.
- `pip check` and `git diff --check` pass. Numbered SQL files are byte-unchanged from
  starting HEAD; static inventory confirms 14 tables/eight FKs. No SQL was executed.
- Final4 Word SHA-256 values remain unchanged. Diagram inspection used extracted
  temporary images outside the repository; no Final document or diagram was edited.

No representative-resume study, live pricing/quotas, permissions, SDK delivery,
production browser session, Azure deployment or recovery drill was performed.
No commit/push or subscription change. These checks establish local preparation,
not readiness to open public/support gates without the owner prerequisites above.


## Approved follow-up completion

Budget values are approved; only actual currency/credit/expiry verification and stage
execution approvals remain. The formal deadline/November 20 submission/November 22
cleanup targets and professor's live-recording/resource-list requirements are recorded
in Owner_Proof_Closeout_and_Recording.md. The exact proof harness, bounded early
external-deletion executor/SSMS phases and read-only metadata inventory exporter are
prepared; none has contacted a service. No automatic deletion schedule exists.
The latest 231-test suite includes isolated operator approval, proof gating, genuine
acknowledgment/failure, mail attestation, SQL-scope/retention and inventory privacy
checks. SQL assertions remain static, not a live procedure/concurrency test.


## Fresh recreation readiness

[Fresh_Recreation.md](Fresh_Recreation.md) now gives the ordered owner-only recreation
procedure, empty-database verification, external Entra/Boards/Gmail setup/reuse,
new-input parameter guide and mandatory off-Azure artifact checklist. New files:
scripts/recreation.py, config/recreation-inputs.example.json,
sql/operator_fresh_database_check.sql and tests/test_recreation.py. The latter SQL
file is read-only/refusal-by-default, not migration 014; final schema remains 14/eight.

No old application data or credentials are preserved. Application/infrastructure
source, selected docs, fixed static assets, exact migration history, empty examples
and generated parameter examples are allowlisted. Candidate artifacts explicitly
have no releaseCommit; a later authorized clean release records the exact full
commit and actual deployment/bundle/manifest/source hashes. Finalization never
commits/pushes automatically. Source ZIP verification and packaging checks are local,
not proof of live reconstruction. Save verified release artifacts and sanitized
nonpersonal evidence outside all deleted resources before final teardown. The
2026 funding/expiry is historical for any later run and requires new approval;
never bypass expired execution guards or restore previous job/category records.

Local fresh-recreation checks: 239 tests pass; candidate source/deployment packages
and manifests can be built/verified without account access. Exact release commit
capture remains pending a separately authorized clean release. No previous app
data/secret was exported and no fresh live deployment/migration was attempted.
