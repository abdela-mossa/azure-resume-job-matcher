# Azure deployment recovery and retention preparation

Current alignment: 26 October 2026. [Owner readiness review](Owner_Azure_Readiness_2026-10-26.md)
compares both Final4 Word documents and diagrams with code/templates/scripts. It
supersedes historical budget/staging notes. Working ceiling: **CA$283.31**, current
displayed US$200 credit equivalent, expiring **24 November 2026** (exact time must
be verified). **CA$100 contingency is not planned funding**. Maximum 30 deployed
days remains separate. Cost controls are now **owner-approved**: actual CA$100/175/225, daily review CA$15,
inclusive lifecycle closeout CA$240. See [exact proof, closeout and recording steps](Owner_Proof_Closeout_and_Recording.md).


These are reviewed-source preparation steps, not executed commands or proof of a
working deployment. All scripts default to preparation-only output. Never run an
execution path without separate explicit approval, a current cost forecast and
reviewed private parameter/evidence files. No script installs dependencies or logs
in for you. Never put signing secrets, system keys or tokens in those files or Git.

## Files and deployment sequence

The project owner will personally create and configure Azure resources and execute
any reviewed deployment/recovery commands. The assistant's current authorization
is offline application readiness only: code, tests, SQL, configuration examples and
instructions. Do not execute Azure provisioning, configuration, deployment or live
service calls during this milestone. Script execution switches and approval-file
examples are preparation for the owner's later use, not authorization to run them.

`infra/build_templates.py` deterministically creates the checked-in ARM JSON. It
uses only the Python standard library, creates no resources and contacts no service.
The deployment templates contain no application seed data or signing-secret value.

| Artifact | Purpose |
|---|---|
| `operations.json` | Existing global email/mobile Action Group and Service Health, deployed independently for proof; no Front Door or standby dependency. |
| `global.json` | Standard Front Door/custom WAF, both origins disabled, HTTPS HEAD /health/ready every 30 seconds, sample 4/success 3, Central priority 1/East 2. Deploy later; Operations supplies the same Action Group. |
| `regional.json` | One Linux B1 instance shared by two apps, Always On/Python 3.13, closed gates, regional Storage/Queue/Defender/Event Grid/Read/Key Vault, outbound subnet/NSG, Entra-only SQL S0, monitoring and identity-role preparation. |
| `failover.json` | S0 failover group, stable listener and Manual policy. |
| `scan-subscription.json` | Post-code authenticated Functions delivery, exact type/path filtering, retries and identity-protected dead letters. Deploy only after the Function is indexed. |
| `attachment-access.json` | Conditional Helpdesk read only at released-container scope. No tag/write or quarantine/SQL grant. Audit every alternative grant/access path. |
| `monitoring.json` | Numeric operational alerts and a separate standby observation alert; enable only after expected telemetry is verified. |
| `origin-alert.json` | Health alert for the active origin only; update its dimension during recovery. |
| `budgets.json` | CA$283.31 with approved actual alerts 100/175/225 and informative calendar forecast notification. Reuse the portal budget; creation defaults false and refuses existing/unknown budget inventories. No automatic lifecycle closeout. |

1. Confirm actual subscription, currency/tax, region/SKU access, Read API availability,
   group IDs, private support project and alert receivers. Preserve the four staff
   groups and broad Database Admin Entra administration on BOTH SQL servers.
2. Prepare parameter files from each template's parameter declarations. Prefixes
   must be 3-12 lowercase letters/digits. Database Admin inputs are group IDs; use
   actual reviewed IDs, not placeholder values. `operatorCidrs` is an array of SCM
   restriction rule objects, not unrestricted internet access. SQL firewall inputs
   are explicit approved addresses. Never add the 0.0.0.0 Allow Azure services rule.
3. Run a separately approved validate/what-if for the intended stage. Regional API
   schemas, managed identity, role scopes and current product availability remain
   unverified. Deploy only Operations and the restricted Central proof first; defer
   paid Front Door/WAF, East and failover until their stage. With empty frontDoorId,
   the web ingress allow list is empty and default Deny remains. No operator web
   bypass is added; SCM operator access is separately restricted. See the proof plan.
4. `scripts/deploy.ps1` prepares explicit Operations/Global/Primary/Standby/Failover/Monitoring/
   Budget/ScanSubscription/AttachmentAccess/OriginAlert stages. Approval records bind
   operation, subscription, parameter SHA-256, forecast, expiry and lifecycle limits.
   Use the correct `-Region` for regional post-deployment stages. No generic all-resource
   deployment or automatic gate opening occurs.
5. Obtain actual web/Functions outbound addresses, configure permitted addresses on
   both SQL servers and service firewalls, then follow the complete fresh/upgrade
   [SQL checklist through 013](Database_Corrections.md), including updated 002–004,
   prerequisites, version tracking and every GO batch, followed in order by 010,
   011 (Jobs-only rename/salary), 012 (guarded authority/JobSkills removal), and 013
   (file authority). Final result: 14 tables including SchemaVersions, eight SQL FKs.
   Operator-only SQL is not a migration; never skip data/dependency refusal guards.
   Configure managed-identity SQL users/roles separately on both servers as needed.
   No migration or job population runs at web startup. Database Admins maintain real
   reviewed postings using SSMS; there is no Excel/Drive runtime dependency.
6. Set the SAME strong signing secret in both vaults through an authorized secured
   operator step. It is a Key Vault reference in application configuration. Verify
   the value matches without displaying/exporting it. No script supplies a fake key.
7. Build reviewed packages using `scripts/package.ps1 -Build` only when requested.
   Web and Functions packages have explicit allowlists; no tests, sources, credentials
   or uploads. Verify Linux dependencies, ODBC Driver 18, native wheels and Functions
   extension indexing before deployment. `pyodbc` alone does not install the driver.
   Review memory/timeouts for both apps sharing B1; do not add a paid registry, VM or
   separate Functions plan to solve a startup issue without a decision.
8. Deploy each package with `scripts/publish.ps1` and its approved Azure CLI zip-deployment procedure after
   checking its hash. Then deploy the Event Grid subscription. Verify system-key
   authentication and reject unauthenticated/forged bodies; no public scan callback
   or permissive local bypass exists. Exercise true early, duplicate, late, changed,
   blocked and unscanned cases. Never replay arbitrary JSON directly into SQL.
9. Backend/serving/workers/support and release-access flags all start false. Configure
   resume dependencies independently. Open the SQL region gate and only the necessary
   worker/web flags during the restricted proof. A verification flag is an attestation
   of completed checks, never a substitute for them. Keep support off until Boards
   licensing, state mappings, ABAC and retention responsibilities are verified.
10. Add East and SQL replication only after the primary proof. Keep East worker
    bindings and serving gate disabled. Complete controlled-recovery drills before
    public release. No automatic SQL failover, autoscale or automatic failback.

The prepared NSG allows DNS, SQL Proxy on 1433 and outbound HTTPS, then denies other
outbound traffic. HTTPS is port-limited, not an application-domain allowlist. Verify
Route All, service endpoints, Storage/Key Vault rules, trusted scanner access and
NSG effects on every dependency. The default private Storage rules intentionally
deny unconfigured external Helpdesk access; supply narrowly approved staff access
paths and prove ABAC denials rather than broadening storage to everyone. The design
continues to use restricted public service endpoints, not private endpoints.

## Monitoring and privacy

Functions emit only fixed measurement names and nonnegative numeric values. Web
request measurements contain duration only, never URL/query/header/body/cookie.
Azure Functions' host telemetry and web console diagnostics require verification
that platform logs do not capture personal content. Gunicorn access logs remain off.
Keep personal content and secrets out of exception/SDK logs and sanitised exports.

Verify processing duration/completion/failure, queue delay, aged waiting work,
outbox retry exhaustion, poison incidents, cleanup failures, day-29 retention risk
and reopened-case flags. Poison work is stored before acknowledgment; if SQL is down,
the handler fails for retry. Monitor the poison queue AND any nested poison queue
created during an extended failure; do not silently drain either. IT must acknowledge
durable incidents after investigation; logging a message is not alert-delivery proof.

Standby observations query SQL/Queue metadata only; no paid Read or malware scan is
run per readiness probe. Intentional readiness 503 is not a standby dependency alarm.
Enable standby liveness expectations only after its backend metadata checks work.
The 0.1 GB/day log cap and chosen retention need cost review; ingestion limits can
also impair alerting. Test actual Action Group email AND Azure mobile push delivery.

## Controlled recovery and failback

`scripts/recovery.py recover` and `failback` print offline preparation by default.
Execution requires a fresh explicit evidence file from Abdela or Michael; their
signed-in Entra object ID must match. Evidence must identify the actual apps,
subscription, failover group and existing Canada East storage account, with real
verification of identity, signing-secret parity, storage, scan gate, extraction,
SQL permissions, target application and unfinished-work handling. Evidence flags
are NOT generated by the script and must never be set without those actual tests.

The lock is an indefinite lease on `ops-locks/recovery.lock` in the designated
existing East account, shared by BOTH recovery directions. This remains independent
of SQL failover; a SQL-only application lock would not fence the switch reliably.
Grant authorized operators access to this container. A crash leaves the lease held:
investigate and explicitly approve a manual break only after excluding a running
operation. There is no automatic lease expiry or unattended concurrent recovery.

The prepared sequence disables both origins, closes app/worker gates, switches SQL only when required, then fences serving
in the reachable writable SQL listener, checks target app state and writable listener,
then opens only the target gates/origin. The other origin stays disabled. A website-only
incident may retain healthy Central SQL through the listener. Forced SQL promotion
requires explicit possible-data-loss acceptance. Failback requires synchronization
evidence and a planned switch; forced failback is rejected. Reconfirm target readiness
from a protected operator session before activation; the evidence and command sequence
must be validated together in Azure, not treated as a tested recovery script.

Update the active-origin alert dimension and standby expectations during the drill.
Measure operator response, probe behavior, RTO/RPO, session continuity, lost writes,
all-origins-unhealthy behavior and controlled return. The 60-minute/five-minute targets
remain objectives, not guarantees. On errors keep gates closed and investigate; no
script automatically reopens Central.

Files and queues are regional and not replicated. SQL records can reference the old
region after recovery. Do not process, publish or acknowledge deletion against a new
account merely because a file name matches. Failed in-flight work may need resubmission.
Original-region deletion/reconciliation is an explicit operator responsibility when
that region becomes reachable; preserve its URI and pending cleanup record meanwhile.

## Support retention and staff procedure

Poll state history every five minutes. Configure actual process/state mappings;
Resolved maps to In progress under the approved rule. Preserve the first observed
Closed time even when evidence is absent, flag review and continue unrelated work.
Follow [Support reconciliation](Support_Reconciliation.md) for migration 008,
Helpdesk-to-Database-Admin SSMS evidence handoff and a subsequent valid closure.
Later evidence never validates an earlier closure; reopening cannot reset retention.
The separate history cursor keeps unmapped events retryable. Missing/conflicting
history requires operator review, never a guessed state or a new retention date.
`retention_holds` includes reconciliation attention flags; it does not stop deletion.
Verify the existing boards_sync_failed/retention alerts and staff response.

Begin original-case cleanup on day 27. Retries continue; day-29 outstanding cases
require urgent investigation before day 30. Destroy Boards items permanently, delete
both quarantine originals and released copies, then remove SQL personal fields only
after external acknowledgments and Gmail confirmation. Reopening flags Helpdesk to
create a NEW linked case with no automatic content/attachment copy; the old deadline
still applies. A suitable staff notice is: "This case remains scheduled for deletion
by [first closure + 30 days]. Please use a new linked case for follow-up work."

Helpdesk uses individual delegated Gmail access. Delete the case's emails and empty
Trash before the deadline. An authorized operator records `MailDeletionConfirmedAt`
only after evidence; no code claims Gmail was deleted automatically. Backup, SQL PITR,
Blob versions/soft delete and provider metadata may retain recoverable copies. Record
actual configured periods; restores must preserve original expiry/deletion timestamps.
No file scan guarantees harmlessness or immediate erasure of backup copies.

## Teardown

Export only sanitized evidence. Close gates and stop workers first; reconcile support
cases, attachments and Gmail before losing their records. `scripts/teardown.ps1` requires
specific approval, subscription and inventoried resource IDs. It rejects unrelated
resources and unexpected locks, removes only the named project SQL delete lock, and
deletes only the three exact project groups. Verify actual group deletion afterward.

Subscription budgets, Entra test accounts/role assignments, private Boards cases and
delegated Gmail need separately scoped cleanup. Never delete the tenant or a shared
Boards organization. Record soft-deleted vaults, recoverable files/backups and residual
charges. Stopping an app is not teardown of its billable plan. Finish within the
CA$283.31 working ceiling, the 30-day maximum and the earlier credit cutoff.
Approved inclusive lifecycle-forecast trigger: CA$240 including tax, unbilled usage, recovery
and cleanup, leaving CA$43.31 uncertainty reserve.
Approved actual alerts: CA$100/175/225; daily review: CA$15. Notify the owner promptly
if credit value falls or the forecast indicates contingency may be needed. Contingency
never authorizes planned spending of CA$383.31. See the dated review for inputs.
Teardown now requires explicit cleanup evidence, skips groups never created, and
removes regional groups before global monitoring. It remains possible after budget/
time limits, but unresolved external deletion blocks blind destructive teardown.

## Operator maintenance and original-region reconciliation

Before support activation, follow the [Boards access amendment](Boards_Access.md).
Both identities' free Basic availability and effective private-project permissions
remain release blockers; Basic access alone does not authorize permanent deletion.

`scripts/maintenance.py` is plan-only by default. Its execution paths use the
explicit signed-in operator identity and real Azure SQL/Blob clients, never a local
substitute database. A private approval record must bind the subscription, operator
object ID, expiry and exact operation. `confirm-mail-deletion` additionally requires
the exact request ID and real Gmail/Trash evidence. `cleanup-original-region` binds
the original storage endpoint and verified original-region availability. It claims
only that account's blob-deletion outbox entries, uses current lease tokens and exact
ETags, and never processes resumes, releases files or creates support cases. This
permits privacy cleanup while the old public origin and normal workers stay closed.
Actual role/firewall access still needs verification; failures are not acknowledged.

The SQL lifecycle scan allowance is 5,000,000,000 bytes across regions/copies, distinct
from the existing 5 MiB file limit. Read POST SDK retries are disabled; paid attempts
are retried by the bounded worker with another page reservation. Verify provider
meters and reconcile counters after any accepted SQL data loss or restore. The
Defender per-account monthly cap alone is not a combined lifecycle budget. Host,
lock and dead-letter storage operations also require cost accounting and appropriate
scan filters; no scanning/telemetry trial allowance is relied upon.

Review `Microsoft.Security/defenderForStorageSettings` and diagnostic/alert API
schemas in Azure validate/what-if. Confirm the Defender-created scanner identity's
read and Event Grid publishing rights. Disable topic local-key authorization and
exclude unintended publishers. Test actual telemetry table/metric dimensions, the
log quota and both alert delivery channels before depending on the prepared queries.
Prepared Helpdesk links are private blob references: staff must use authorized Azure
tools; they are not anonymous downloads or public SAS URLs.

For the first controlled activation, `sql/operator_serving_gate.sql` is an SSMS
operator reference, not a migration. Its approval flag defaults to zero and it
refuses to run unchanged. After actual verification, explicitly set only the approved
region/enable values and coordinate the web/worker environment gates separately.
Do not include this file in a wildcard migration runner. The scan inbox and upload
state changes remain worker-only; the web identity has no added Clean-setting grant.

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

## Database corrections and final schema — 22 October 2026

The complete authoritative repository checklist is [Database_Corrections.md](Database_Corrections.md).
Use it instead of older partial migration sequences. Final schema after 009 is 14
application/operational tables plus SchemaVersions (15 total), replicated across
both S0 databases. SQL execution is unverified. Review retention risks, manual
Boards follow-up relationship and inactive-by-default job maintenance before release.

## Current final Jobs schema — 24 October 2026

Follow the migration checklist through **011**, including 010's receipt safeguard.
011 must precede this app version: Jobs now uses JobDetails and optional salary
columns. Only historical pre-011 scripts use Jobs.Payload. Follow
[Jobs_and_Salary.md](Jobs_and_Salary.md) for byte-preservation and maintenance checks;
no salary values, job activation or other application data are seeded. Do not
reinstall historical procedure 003 after 011. No live execution is claimed.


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
controlled recovery, amended CA$283.31 lifecycle ceiling and 30-day maximum apply.


## Restricted proof and closeout boundaries

No public/support gates open during the <=24-hour Canada Central proof. Only a
verified worker/SQL region gate may run controlled real-service checks, with normal
security checks, closed web ingress, operator-only SCM and no public sample records.
Pre-scan handling now checks bytes/types/signatures only. Deep PDF/DOCX/image
inspection follows authenticated exact-file Clean evidence; support originals are
validated before preparing the independently scanned released copy.

The proof clock, each 24-hour session expiry and support first-closure clock differ.
A proof upload late in the window will not expire by the proof end automatically.
Plan verified operator erasure of consented proof data or obtain explicitly budgeted
continuation before the 24-hour proof limit. Do not fabricate expiry/deletion receipts.
Similarly, automatic support cleanup starts on day 27; it cannot finish newly closed
cases inside an earlier infrastructure teardown. Support activation requires live rehearsal of
the prepared operator_early_cleanup.sql / early_cleanup.py closeout procedure (within, never extending, the
30-day deadline), staff Gmail/Trash confirmation and permanent Boards deletion.
If that is unavailable, keep support closed and flag the owner decision. Do not
claim that deleting a resource group completed external or recoverable-copy deletion.


## Owner-approved submission and operator preparation

Abdela personally performs live operations with Implementation Guidance. Formal
submission is December 12; working targets are November 20 early submission and
November 22 completed cleanup, before actual credit expiry and within 30 deployed
days. These supersede the December 13 cleanup intention and schedule nothing.
Record the live deployment and export/check the actual resource list before cleanup.
See Owner_Proof_Closeout_and_Recording.md for exact commands, approval fields,
recording privacy/checks and all closeout phases. New owner-only files are
scripts/central_proof.py, scripts/operator_common.py, scripts/early_cleanup.py,
scripts/export_inventory.py and sql/operator_early_cleanup.sql. The SQL reference
adds no migration/table and is refusal-by-default. Production package allowlists
exclude these scripts and private evidence. Budget values are shared in
config/deployment-controls.json; account currency/current credit/exact expiry still
require actual owner verification, and every stage still needs explicit approval.


## Fresh recreation before final teardown

[Fresh_Recreation.md](Fresh_Recreation.md) is the complete reusable setup procedure.
Prepare and save the allowlisted recreation kit/source and independently verified
release record outside all resources being deleted. scripts/recreation.py builds a
local candidate now; finalization later requires a clean exact approved release
commit and records bundle/Web/Functions/source hashes. It never commits or calls Azure.
Candidate != finalized release and a verified ZIP != successful live recreation.

Future deployment creates a new empty SQL database and applies 001–013 manually,
retaining only SchemaVersions and the disabled initial RecoveryControl row. Use
operator_fresh_database_check.sql before proof/intake. No previous job/category,
resume/session/profile/result/support/receipt/counter data is exported, seeded or
restored. Old secrets/private parameters are excluded; fresh identities/endpoints
and a new shared signing secret are configured securely. Public, worker/support and
release-access gates initially remain closed. Read the external Entra/Boards/Gmail
reuse-versus-fresh checklist and expired-funding prerequisites before future setup.
