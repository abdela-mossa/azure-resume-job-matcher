# Azure deployment recovery and retention preparation

Current operational baseline: **Final6, October 28, 2026**, with limited owner approval recorded **October 29, 2026**. Abdela authorises resuming **owner-led identity and resource-group setup only**, using the agreed metadata locations and tags below. Abdela will personally perform the Azure actions with Implementation Guidance, confirming each explained operation before performing it. This supersedes the implementation pause only for that limited setup stage. Later paid deployment stages retain all budget controls, readiness reviews and separate owner-approval requirements. No assistant or agent is authorised to access or operate the Azure account; assistant work remains offline preparation and guidance.

Emerald RSJM uses four resource groups, two Canadian SQL S0 databases with one logical schema of **14 tables including SchemaVersions and eight SQL foreign keys**, and the complete **migrations 001–013**. Both databases select **GRS backups, seven-day PITR and disabled LTR**, configured and verified independently. The [Final6 alignment record](Final6_Alignment.md), [SQL restore procedure](SQL_Restore.md) and [WAF pricing correction and Planning & Architecture handoff](WAF_Pricing_Review.md) accompany this runbook. The October 26 review is historical evidence of earlier local preparation, not the current design authority.

Planned funding remains **CA$283.31**; the October 27 provisional estimate remains **CA$227.95**, including the **CA$20 shared allowance**. The inclusive lifecycle closeout trigger is **CA$240**, leaving **CA$43.31** uncertainty reserve. Up to **CA$100** personal contingency covers unexpected costs only. Maximum deployment is **30 days**, with credit expiry **November 24, 2026** (exact cutoff still requires owner verification). Working targets remain **November 20 submission** and **November 22 cleanup**, subject to verification. See [proof, closeout and recording steps](Owner_Proof_Closeout_and_Recording.md).

## Resource organisation and identifier mapping

The resource-group location below is the Azure location for its **management metadata**, not a private-network boundary or a rule that moves the services. Record the actual location at creation. The Global group's metadata is placed in Canada East to avoid tying its management metadata to the primary application region. Front Door and the Global Action Group retain their own global service locations; regional services retain the locations in Final6. This choice does not guarantee management access during every regional outage.

| Intended resource group | Azure metadata location | `RegionalRole` tag | Intended contents |
|---|---|---|---|
| `rg-emerald-rsjm-global` | **Canada East** (`canadaeast`) | `Global` | Front Door Standard/custom WAF, shared Global Action Group, Service Health and active-origin alerts. |
| `rg-emerald-rsjm-canadacentral` | **Canada Central** (`canadacentral`) | `Primary` | Primary web/Functions/shared B1, SQL S0, independent Blob/Queue/scanning, Key Vault, network, Central workspace/Insights and primary Document Intelligence. |
| `rg-emerald-rsjm-canadaeast` | **Canada East** (`canadaeast`) | `WarmStandby` | Standby application/shared B1, SQL S0 replica, independent Blob/Queue/scanning, Key Vault, network and East workspace/Insights. No extraction account here. |
| `rg-emerald-rsjm-eastus` | **East US** (`eastus`) | `StandbyExtraction` | Standby S0 Document Intelligence only, used by Canada East Functions. |

Apply all five tag keys to **each** resource group, using the exact spelling and case below. The first four values are shared; the fifth value comes from the resource-group table.

| Required tag key | Required value |
|---|---|
| `Company` | `Emerald RSJM` |
| `Workload` | `emerald-rsjm` |
| `Environment` | `Project` |
| `Owner` | `Emerald-RSJM-Super-Admins` |
| `RegionalRole` | `Global`, `Primary`, `WarmStandby` or `StandbyExtraction`, as mapped above |

`Environment=Project` identifies this project's deployment; it does not label resources as a demonstration or change public-release requirements. The `Owner` tag names the responsible project group; it grants no permissions and does not change Abdela's responsibility for Azure operations. Group IDs and RBAC assignments must still be verified separately. Do not put secrets, personal contact details or resume/support information in tags.

Resource-group tags are **not automatically inherited by contained resources**. Apply the same five values explicitly to tag-supporting resources through the reviewed portal forms or deployment templates. Check actual resource tags in the inventory; do not claim automated inheritance or enforcement. Merge these tags with existing legitimate tags rather than overwriting unrelated entries. No new Azure Policy assignment or tagging service is introduced.

Before creation, check the selected subscription and whether the group already exists. Reuse mapped existing groups; do not delete, move or recreate them solely to match this metadata schedule. If an existing group's location differs, record its actual value and refer the difference to Planning & Architecture before further structural changes. Empty group creation does not authorise deployment of the services listed in it.

Microsoft guidance: [resource-group locations](https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/manage-resource-groups-portal) and [tag inheritance and safe tag content](https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/tag-resources).

Use Emerald RSJM for project/company labels and service-valid `emerald-rsjm` or `emeraldrsjm` identifiers. Inventory actual full IDs before any later execution. Existing legacy identifiers must be explicitly mapped to these roles; do not rename, move or recreate resources for consistency. Script defaults are fresh-creation preparation and must not create replacements for mapped existing resources. Keep technical contracts such as database `emerald`, environment-variable names and SQL lock names unchanged unless separately reviewed. The historical identifier candidates are listed in Final6_Alignment.md, outside this current naming schedule.

These are reviewed-source preparation steps, not executed commands or proof of a
working deployment. All scripts default to preparation-only output. Never run an
execution path without separate explicit approval, a current cost forecast and
reviewed private parameter/evidence files. No script installs dependencies or logs
in for you. Never put signing secrets, system keys or tokens in those files or Git.

## Network address review before creation

Adopted October 31, 2026 for offline preparation. `infra/build_templates.py` and
its generated `infra/regional.json` select addresses by the `region` parameter.

| Setting | Canada Central | Canada East |
|---|---|---|
| VNet name | `<prefix>-cc-vnet` | `<prefix>-ce-vnet` |
| VNet address space | `10.60.0.0/24` | `10.61.0.0/24` |
| Integration subnet name | `integration` | `integration` |
| Integration subnet range | `10.60.0.0/26` | `10.61.0.0/26` |
| Delegation | `Microsoft.Web/serverFarms` | `Microsoft.Web/serverFarms` |

Use matching `region` / `code` pairs: `canadacentral` / `cc` and `canadaeast` / `ce`.
VNet naming remains `<prefix>-<code>-vnet`. Both apps' integration IDs, NSG attachment
and Storage/Key Vault network rules continue to reference the `integration` subnet.
The regional VNet ranges do not overlap, and each subnet fits within its VNet.
The recreation input example records the same design. These replace the former
shared address defaults. No connected-network ranges are documented in the repository;
absence of documentation does not establish live compatibility.

Portal Setup must have Abdela confirm existing Azure VNet address spaces and subnet
ranges in the intended subscription and any connected networks, including peered
VNets, VPN/ExpressRoute and on-premises routes, **before VNet creation**. Record the
actual names/IDs, ranges and overlap review in the owner-maintained inventory. If
there are no connections, explicitly record that verification. Resolve any overlap
before creation; do not assume an empty resource-group inventory proves this check.

Do not rename or recreate existing resources merely to match this address schedule.
Address-plan adoption changes no services, NSG rules, service endpoints, firewalls,
Route All, delegation, closed gates or staged deployment approvals; Canada East
remains deferred until its approved stage. No Azure operations were performed.

## Files and deployment sequence

The project owner will personally create and configure Azure resources and execute
any reviewed deployment/recovery commands. The assistant's current authorization
is offline application readiness only: code, tests, SQL, configuration examples and
instructions and guidance for the approved owner-led setup. Assistants and agents
must not execute Azure provisioning, configuration, deployment or live service calls. Script execution switches and approval-file
examples are preparation for the owner's later use, not authorization to run them.

Owner approval recorded October 29, 2026 permits Abdela to resume identity and
resource-group setup only, using the metadata locations and tags above. Abdela
personally performs these Azure actions with guidance; no agent is authorised to
operate the Azure account. This limited approval is not script-execution approval
or evidence that setup has been completed. Empty resource-group creation does not
approve paid service creation, application deployment, public access, live tests,
recovery or deletion; each retains its applicable budget, readiness and separate
owner-approval gates. All existing budget controls and deployment safeguards remain
in force.

`infra/build_templates.py` deterministically creates the checked-in ARM JSON. It
uses only the Python standard library, creates no resources and contacts no service.
The deployment templates contain no application seed data or signing-secret value.

| Artifact | Purpose |
|---|---|
| `operations.json` | Existing global email/mobile Action Group and Service Health, deployed independently for proof; no Front Door or standby dependency. |
| `global.json` | Standard Front Door/custom WAF, both origins disabled, HTTPS HEAD /health/ready every 30 seconds, sample 4/success 3, Central priority 1/East 2. Deploy later; Operations supplies the same Action Group. |
| `regional.json` | One Linux B1 instance shared by two apps, Always On/Python 3.13, closed gates, regional Storage/Queue/Defender/Event Grid/Key Vault, Central-only Read, outbound subnet/NSG, Entra-only SQL S0, monitoring and identity-role preparation. |
| `failover.json` | S0 failover group, stable listener and Manual policy. |
| `scan-subscription.json` | Post-code authenticated Functions delivery, exact type/path filtering, retries and identity-protected dead letters. Deploy only after the Function is indexed. |
| `attachment-access.json` | Conditional Helpdesk read only at released-container scope. No tag/write or quarantine/SQL grant. Audit every alternative grant/access path. |
| `monitoring.json` | Numeric operational alerts and a separate standby observation alert; enable only after expected telemetry is verified. |
| `origin-alert.json` | Health alert for the active origin only; update its dimension during recovery. |
| `extraction-standby.json` | East US S0 Read only; scoped Canada East worker identity. |
| `frontdoor-diagnostics.json` | Existing Canada East workspace; WAF logs gated by masking proof, detailed access/probe logs off. |
| `budgets.json` | Existing Emerald-RSJM-Project-Budget, quarterly October–December 2026, CA$283.31; actual 35.29/61.76/79.41%, forecast 84.71%. Reuse the portal budget; creation defaults false and refuses existing/unknown budget inventories. No automatic lifecycle closeout. |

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
   Budget/ScanSubscription/AttachmentAccess/OriginAlert/ExtractionStandby/FrontDoorDiagnostics stages. Approval records bind
   operation, subscription, parameter SHA-256, forecast, expiry and lifecycle limits.
   Use the correct `-Region` for regional post-deployment stages. No generic all-resource
   deployment or automatic gate opening occurs.
5. Obtain actual web/Functions outbound addresses and configure permitted SQL/service
   firewall addresses. Follow the [complete database checklist](Database_Corrections.md)
   in order: **001, 002, 003, 004, 005, 006, 007, 008, 009, 010, 011, 012, 013**.
   Include all prerequisites, refusal guards and GO batches. Verify actual objects,
   permissions and definitions, not SchemaVersions alone. Final schema: **14 tables
   including SchemaVersions, eight SQL foreign keys**, identical on the two S0 databases.
   Configure server identities, Entra users/roles and firewalls separately as needed.
   Do not reapply historical procedure definitions after their replacements. Operator
   SQL is not a migration; no migration or job population runs at application startup.
   Database Admins maintain reviewed jobs through SSMS; no Excel/Drive runtime dependency.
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
10. Add Canada East and SQL replication only after the primary proof and separately
    approved continuation. Create the East worker identity before assigning it scoped
    Cognitive Services User access to East US extraction. Use the actual East US custom
    endpoint as `standbyReadEndpoint`; verify subscription eligibility, S0 prebuilt-read
    API 2024-11-30/SDK compatibility, network paths and analyze/read/delete permissions.
    Keep East worker bindings and serving gate disabled. Complete controlled-recovery drills before
    public release. No automatic SQL failover, autoscale or automatic failback.

The prepared NSG allows DNS, SQL Proxy on 1433 and outbound HTTPS, then denies other
outbound traffic. HTTPS is port-limited, not an application-domain allowlist. Verify
Route All, service endpoints, Storage/Key Vault rules, trusted scanner access and
NSG effects on every dependency. The default private Storage rules intentionally
deny unconfigured external Helpdesk access; supply narrowly approved staff access
paths and prove ABAC denials rather than broadening storage to everyone. The design
continues to use restricted public service endpoints, not private endpoints.

## SQL backup configuration and restricted restoration

For **each** S0 database, configure GRS (`requestedBackupStorageRedundancy=Geo`),
seven-day PITR and disabled weekly/monthly/yearly LTR. Independently read back requested
and effective redundancy, PITR retention, earliest usable restore point, LTR policy and
any previously retained copies. Replication does not copy all settings or establish an
independently usable standby backup history. Record evidence separately for Central and
East; an unresolved policy or unsupported setting blocks release and requires coordination.

The failover group is the main regional recovery method. Backup restoration is a separate
fallback with separately verified timing/data-loss characteristics. Follow [SQL_Restore.md](SQL_Restore.md):
price the temporary target before creation (including S3 or greater if required), use a
separate restricted database name, and keep both origins/apps/workers blocked through
controls outside that database. Reconcile original resume/session expiry, first-closure
history, deletion confirmations, both extraction endpoints and restored pending work before
operator-approved reopening. Uncertain work remains blocked; previously deleted files or
cases must not be recreated. Run the expired-resume/post-restore-point support-closure test.
Seven-day PITR is not a physical-erasure guarantee for every backup copy.

## Existing budget and cost communications

**Reuse** `Emerald-RSJM-Project-Budget`: CA$283.31, quarterly October 1–December 31, 2026,
actual thresholds **35.29%, 61.76%, 79.41%** (approximately CA$100/175/225), forecast
**84.71%** (approximately CA$240), direct email recipients, **Action Group=None**.
Creation stays disabled by default; the existing-budget inventory guard remains. No new
budget or portal-setting change is requested. Global Action Group notifications serve
operational/outage alerts, separately from budget emails.

Daily cost summaries are scheduled for **9 a.m. local time October 28–December 1**.
The weekly summary is configured; exact day/time/timezone/end date and recipients still
need operational evidence. Preserve both. Scheduled summaries arrive independently of
threshold breaches and are not threshold alerts. One received email verifies only its
identified delivery, not every schedule, alert type or mobile channel. **CA$15** remains
manual daily investigation and owner notification; no custom daily-cost Functions monitor.
Azure's quarterly forecast does not replace the lifecycle forecast including incurred and
unreported costs, remaining work, tax and cleanup. No email or budget stops billing.

Front Door Standard custom WAF policy, custom rules and WAF-specific request processing
have **no additional charge**. Ordinary Standard base, request and traffic meters still
apply, including requests blocked by WAF. See the dated [pricing review](WAF_Pricing_Review.md)
for exact meters, current public rates and the correction to the earlier alignment report.
Keep Standard, the existing historical estimate/export, funding and architecture unchanged.
Direct Front Door diagnostics delivery has no separate export fee; ingestion/extra alerts
can add usage within the existing CA$20 shared allowance and CA$240 lifecycle forecast.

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
Each regional workspace keeps 30-day retention without archive, including applicable
table-level settings. The existing 0.1 GB/day cap per workspace needs measured cost/visibility review; ingestion limits can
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

Recovery/failback updates the active-origin alert dimension before enabling the target,
and disables standby-observation expectations during transition. Keep operational failure
alerts in both workspaces. Re-enable source standby observation only after its real dependency
checks succeed. Supply actual origin/alert IDs in fresh evidence; verify email/mobile delivery
with Central application and log paths unavailable. Do not treat intentional 503 as an outage.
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
deletes only the **four mapped project groups** listed above. Reconcile both extraction
endpoints and both account journals first (`extractionCleanupVerified`), then remove
Canadian groups/East US extraction with Global notifications last. Verify each actual
group deletion afterward; skip groups never created. Resolve legacy mappings before execution.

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

## Current application and database contracts

Public analytics is job-posting-only. Counts use the approved category/country/Unknown,
duplicate-vacancy and UTC retrieval conventions, with actual metadata/live SQL verification
still required. Preserve 30–50 reviewed launch jobs, uncapped collection and all 128 collected
records; no automatic posting activation or seeding. See [Job_Analytics.md](Job_Analytics.md).

Apply the full 001–013 sequence before this application version. Migration 011 supplies
Jobs.JobDetails/optional salary, 012 removes obsolete JobSkills authority, and 013 consolidates
file identity. Final inventory is **14 tables including SchemaVersions and eight SQL foreign
keys**. Jobs columns own current posting metadata/salary; JobDetails owns requirements and
nonduplicated details. Results snapshots and deletion-task snapshots remain intentional.
Released copies have independent exact-file scan identities and application-only SourceUploadId
links; Blob names are derived from full BlobUri. Do not reinstall old SaveReviewedJob definitions.
See [Database_Corrections.md](Database_Corrections.md), [Database_Redundancy.md](Database_Redundancy.md)
and [Jobs_and_Salary.md](Jobs_and_Salary.md).

Support stages are New, In progress, Waiting for requester and Closed, with actual Boards
mapping verified separately. Resolved maps to In progress. Closed needs verified delegated
Gmail reply and completed handling; later evidence cannot validate an earlier closure.
Migrations 006/008 are steps within 001–013, not an alternative partial deployment sequence.
The operator evidence reference is never a migration. Preserve original first-closure deadlines.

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

## Historical preparation records

The October 21–26 policy, analytics, database and readiness reviews document intermediate
implementation states only. Older table counts, partial migration endpoints and Final4
comparisons must not be used as current deployment instructions. Historical scripts 001–013
remain part of the ordered migration history and are not edited or skipped. Consult dated
records only for provenance; this Final6 runbook supplies the current operational baseline.
