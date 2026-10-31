# Project Handover Summary
**New chat: `Emerald -- Azure Portal Setup`**  
**Handover date: October 29, 2026**

## 1. Purpose and working responsibilities

**Emerald RSJM** is an individual student Work Integrated Project by **Abdela Ahmed Mossa** for the Cloud Computing Technologies program at George Brown Polytechnic.

The application accepts resumes and matches them against reviewed job postings using Azure services. **Learning is the main objective.**

Responsibilities:

| Participant | Responsibility |
|---|---|
| **Abdela** | Personally creates, configures, deploys and deletes Azure resources |
| **Azure Portal Setup / Implementation Guidance** | Explains concepts, guides portal actions and helps verify results |
| **Codex in VS Code** | Maintains code, templates, scripts, tests and technical runbooks |
| **Planning & Architecture** | Owns design decisions, proposal and architecture documents |

**No agent is authorized to access or operate Abdela’s Azure account.** Owner-executed scripts are permitted when explained, reviewed and approved.

For every task: **explain what it does, why our design needs it, and the expected result before giving instructions.** Proceed one subtask at a time. Use plain language and avoid unnecessary jargon. Request screenshots only when something is unclear.

Do not repeat work completed by the other chat windows. Prepare focused prompts when their input is needed.

## 2. Authoritative documents and repository

The approved design is the **latest Final6 proposal and matching architecture**, including the subsequent approved SQL-backup and Front Door diagnostics decisions.

Current operational references:

- `docs/Azure_Runbook.md` — latest uploaded copy was `Azure_Runbook(3).md`.
- `docs/Final6_Alignment.md`
- `docs/SQL_Restore.md`
- `docs/WAF_Pricing_Review.md`
- `docs/Owner_Proof_Closeout_and_Recording.md`
- `docs/Fresh_Recreation.md`
- `docs/Completion_and_Database_Review.md`

Upload suffixes such as `(3)` or `(4)` **are not design-version numbers**.

Repository: **`abdelaCU/azure-resume-job-matcher`**  
Application: **Python/Flask**, HTML, CSS and minimal JavaScript.

Codex reports Final6 alignment completed locally, with **249 tests passing**, followed by documentation and UI updates with focused checks. These results **do not establish live Azure readiness**.

**The latest release commit and push status must be obtained from Codex before deploying.** Do not assume an older commit is current.

The owner has now verified the completed UI on desktop and mobile, including logo placement. **Do not reopen UI redesign work.**

## 3. Completed Azure progress

| Item | Confirmed status |
|---|---|
| Subscription | **`Emerald-RSJM-Project-Subscription`** |
| Available promotional credit | Last confirmed **CA$283.31**; refresh current balance before paid creation |
| Credit expiry | **November 24, 2026**; exact cutoff time not established |
| Owner’s subscription access | **Owner**, at subscription scope |
| Owner’s directory access | **Global Administrator** in the project’s Default Directory |
| Security defaults | **Enabled** |
| Fresh sign-in method | **Passkey unlocked with fingerprint**; no separate phone prompt |
| MFA sign-in-log evidence | Not obtained; no matching sign-in record was found during inspection |
| Subscription budget | Created |
| Daily and weekly cost summaries | Configured; owner reports receiving an email |

The personal Microsoft account associated with the owner’s Gmail address is used for the project. **Avoid accidentally switching to the college account.**

The generic My Sign-ins security-information link produced a **“Microsoft Services” directory mismatch**. Do not repeat that route or invite the owner again merely to resolve it.

The per-user MFA page showed **Disabled**. That does not establish that MFA is off when Security defaults manages it. Do not enable legacy per-user MFA simply to change that label.

**No application infrastructure, resource groups, databases or administrator groups have been confirmed created.** The last Groups screenshot showed zero groups; creation of the first group was discussed but never confirmed.

## 4. Budget and spending controls

### Existing budget—reuse it

| Setting | Value |
|---|---|
| Name | `Emerald-RSJM-Project-Budget` |
| Amount | **CA$283.31** |
| Period | **Quarterly** |
| Start | **October 1, 2026** |
| Expiration | **December 31, 2026** |
| Actual-cost alerts | **35.29%, 61.76%, 79.41%**—approximately CA$100/175/225 |
| Forecast alert | **84.71%**—approximately CA$240 |
| Notification method | Direct email recipients |
| Action Group | **None** for budget emails |

The quarterly period keeps October and November spending together. It **does not extend promotional credit**.

Daily summary: **9 a.m. local time, October 28–December 1**. Weekly summary is configured, but its exact day/time should be recorded when convenient.

**CA$15 is a manual daily investigation threshold**, supported by summary emails. No automatic CA$15 threshold monitor was implemented. **Do not introduce a custom Functions cost monitor.**

### Financial limits

- Planned funding: **CA$283.31**.
- Inclusive lifecycle forecast of **CA$240 triggers controlled closeout**.
- Remaining uncertainty reserve: **CA$43.31**.
- Personal contingency up to **CA$100** is unexpected-cost funding only.
- Maximum **30 deployed days**.
- Working targets: **November 20 submission; November 22 cleanup**.
- Formal submission deadline: **December 12, 2026**.

Azure’s quarterly forecast is different from the project’s lifecycle forecast, which includes remaining work, delayed charges, tax and cleanup.

### Pricing reference

Calculator export: `Emerald_Azure_Cost_Estimate_2026-10-27.xlsx`.

| Component | CAD |
|---|---:|
| Exported calculator subtotal | 122.89 |
| Approximate Canada East infrastructure addition | 58.84 |
| Combined services | 181.73 |
| Shared allowance: transfers, backups, diagnostics and cleanup | 20.00 |
| Before illustrative tax | 201.73 |
| Illustrative 13% tax | 26.22 |
| **Provisional full-month comparison** | **227.95** |

This is **not a verified quote**. Do not repeat the entire pricing exercise unnecessarily.

Verified correction in Codex’s pricing review: **Front Door Standard custom WAF policy/rules/WAF-specific processing have no additional surcharge**; ordinary Front Door charges still apply. An earlier contrary Codex statement was corrected.

Remaining specific pricing checks: East US extraction quantity and any temporary restore database. The export displayed zero Read-page units despite a CA$0.42 charge; preserve the historical export and reconcile separately.

## 5. Ten-day implementation sequence

**Timeline clarification:** this thread previously produced a seven-day reference plan. A separately approved ten-day calendar was not established. The following is a **proposed ten-day allocation of the approved work**, not a claim of earlier agreement. Days are working stages, not automatic creation dates.

| Day | Planned work |
|---|---|
| **1 — Completed foundation** | Credit, pricing export, budget alerts and scheduled cost summaries |
| **2 — Identity and organization** | Finish administrator groups, staff-account plan, four resource groups, naming and tags |
| **3 — Network and operations** | Canadian network foundations; Global Action Group and Service Health; prepare private support tools |
| **4 — Restricted Central resources** | Primary B1 hosting, SQL S0, Storage, Key Vault, Document Intelligence, scanning/events and monitoring |
| **5 — Primary deployment and proof** | Database migrations, permissions, packages and bounded real-service checks; private proof lasts at most 24 hours |
| **6 — Standby foundation** | Canada East resources, second SQL S0 and failover group; East US extraction and permissions |
| **7 — Public entry and diagnostics** | Front Door Standard, custom WAF, origin restrictions, masking verification and selected diagnostics |
| **8 — Integrated acceptance** | Reviewed jobs, matching, support workflow, ownership, retention and notification checks |
| **9 — Recovery and demonstration preparation** | Controlled regional recovery/return, safe restore testing where feasible and priced, recording rehearsal |
| **10 — Demonstration and handover** | Record live demonstration and inventory, finalize recreation artifacts, submit and begin approved closeout |

If a stage fails, investigate before starting dependent stages. Do not leave a restricted proof running past its limit without owner-approved continuation.

**Cleanup remains a separate obligation:** close intake, reconcile support and external deletion, then let Abdela remove resources with guidance before the approved deadlines.

## 6. Active next step

**Resume Day 2 with administrator security groups.**

First confirm whether `Emerald-RSJM-Super-Admins` was created. If not, create it, then the other three:

- `Emerald-RSJM-Super-Admins`
- `Emerald-RSJM-IT-Admins`
- `Emerald-RSJM-Database-Admins`
- `Emerald-RSJM-Helpdesk-Admins`

Previously explained settings:

- Type: **Security**
- Membership: **Assigned**
- “Microsoft Entra roles can be assigned to the group”: **No**
- Owner: Abdela’s account where appropriate
- Do not grant permissions merely from the group’s name.

Then establish the actual staff-account membership and approved access assignments. Preserve existing owner access.

## 7. Resources still to build

| Service | Selected configuration |
|---|---|
| **Resource groups** | Global, Canada Central, Canada East and East US |
| **App Service plans** | **Linux Basic B1**, one per Canadian region, normally one instance |
| **Web apps / Functions** | Share each region’s B1 plan; **Always On**; no separate Consumption/Flex plan |
| **Azure SQL** | **Two Standard S0 databases, 10 DTUs each** |
| **SQL recovery** | Failover group with stable read/write listener; operator-approved switching |
| **SQL backups** | **GRS, seven-day PITR, LTR disabled**, independently configured/verified |
| **Storage** | Regional Standard GPv2, Hot Blob and Queue, **LRS**; independent regional data |
| **Defender for Storage** | Protection and on-upload malware scanning in both Canadian regions |
| **Event Grid** | Regional scan-result delivery with authenticated handling |
| **Document Intelligence** | **S0 `prebuilt-read`**: Central primary, **East US recovery** |
| **Key Vault** | Regional Standard vaults; no Managed HSM |
| **Networking** | Canadian virtual networks, outbound integration subnets and NSGs |
| **Monitoring** | Separate Canadian Log Analytics/workspace-based Application Insights pairs |
| **Global notifications** | Global Action Group, Service Health and active-origin alert |
| **Front Door** | **Standard**, priority routing and custom rate/IP WAF rules |
| **Support tools** | Private Azure Boards project and delegated Gmail mailbox |

East US contains **only standby extraction**, not another application/database stack.

## 8. Naming and connection settings

Resource groups:

```text
rg-emerald-rsjm-global
rg-emerald-rsjm-canadacentral
rg-emerald-rsjm-canadaeast
rg-emerald-rsjm-eastus
```

Use **Emerald RSJM** for labels. Technical names use `emerald-rsjm` or `emeraldrsjm`, subject to service rules and uniqueness.

Generator prefixes are documented as **3–12 lowercase letters/digits**; `emeraldrsjm` fits. Do not insert hyphens into a parameter that disallows them.

Do not casually rename existing technical contracts such as:

- SQL database identifier `emerald`
- Environment-variable names
- Existing SQL lock names
- Signing-secret references

Before deployment, record actual resource names/IDs, identities, endpoints, workspace IDs, Front Door ID and SQL listener. Do not use placeholders as live configuration.

Known application controls include:

```text
EMERALD_SERVING_ENABLED
EMERALD_WORKERS_ENABLED
```

Other backend, support, queue-binding and attachment-release controls are defined in the repository. **Obtain exact names and values from current templates and `config/azure.env.example`; do not invent them.** All serving/processing gates initially remain closed.

Other requirements:

- `standbyReadEndpoint` must identify the actual **East US custom endpoint**.
- Prepared Document Intelligence SDK: **`azure-ai-documentintelligence==1.0.2`**, API **`2024-11-30`**; live compatibility remains to be checked.
- Prepared runtime: **Python 3.13**, with Linux/native dependency feasibility checked early.
- **ODBC Driver 18** is required; installing `pyodbc` alone does not install it.
- Both vaults need the **same securely configured session-signing secret**.
- SQL permissions and server settings require separate regional configuration.

### Network preflight before creation

The adopted October 31 address plan is aligned in the template generator,
generated regional template and recreation input example:

| Region | VNet name | VNet range | `integration` subnet |
|---|---|---|---|
| Canada Central | `<prefix>-cc-vnet` | `10.60.0.0/24` | `10.60.0.0/26` |
| Canada East | `<prefix>-ce-vnet` | `10.61.0.0/24` | `10.61.0.0/26` |

Use matching region/code pairs (`canadacentral`/`cc`, `canadaeast`/`ce`). Delegation
remains `Microsoft.Web/serverFarms`; integration, NSG and service-firewall references
remain unchanged. Each subnet fits its VNet and the regional ranges do not overlap.
See [the runbook network review](Azure_Runbook.md#network-address-review-before-creation).

Before any VNet creation, Portal Setup must guide Abdela to confirm existing Azure
VNet/subnet ranges and any connected-network ranges (peering, VPN, ExpressRoute,
on-premises), record the evidence and check for overlap. No connected-network ranges
are documented in the repository; this is not proof that none exist. Complete the owner range review before creation. Preserve the approved services, security controls
and staged deployment; this preflight does not authorize Azure operations by agents
or early Canada East creation.

## 9. Security and access requirements

- Job seekers remain anonymous; **no staff dashboard or public administrator login**.
- Four staff groups use individual accounts and MFA.
- Database Admins administer **both SQL servers**, with broad database access, including temporary profiles/results when needed. Earlier job-table-only restrictions are superseded.
- Helpdesk uses Boards/Gmail and released support attachments; no resume, quarantine or SQL access.
- Application identities use managed identities and scoped permissions.
- Canada East worker receives extraction access at the **East US resource scope**.
- SQL uses **Entra-only authentication**, restricted public endpoints and approved addresses.
- **“Allow Azure services” remains off.**
- **Private endpoints are outside Final6.**
- Web ingress is restricted to the project’s Front Door instance.
- Outbound network integration does not place managed services inside the subnet.
- Do not expose passwords, keys, tokens or personal content in Git, logs, screenshots or recreation packages.

## 10. Application, data and recovery rules

- Database: **14 tables including SchemaVersions; eight SQL foreign keys**.
- Apply migrations **001–013 in order**; operator scripts are not migrations.
- Azure SQL is the sole runtime job database.
- Launch with **30–50 reviewed active Canadian/US jobs**; collection remains uncapped.
- Skills/experience/education weights: **60/25/15**.
- Qualifying threshold: **60% before rounding**, maximum five matches.
- Salary is optional and informational.
- Preserve missing-value rules, per-job relevance review and historical result snapshots.
- No artificial public records or simulated successful processing.

Files require an authenticated **clean scan for the exact file/version** before deep processing or staff release. Released support copies require their own clean scan.

Resume/session access expires after **24 hours**. Raw text is discarded after parsing. Support deletion is due within **30 days of first observed closure**, with cleanup beginning on day 27. Reopening and retries do not reset deadlines.

Cleanup includes Blob files, Boards/Recycle Bin, Gmail/Trash and Document Intelligence submissions/results. Unknown or failed deletion remains pending; do not claim success.

Recovery is owner-approved. Canada East must demonstrate the complete upload → scan → East US extraction → matching → results workflow before opening. Regional files and queues are not replicated; some uploads may need resubmission.

Targets remain **60-minute recovery and five-minute SQL data loss**, subject to measurement—not guarantees.

Backups restore to a **separate restricted database**. Keep web/workers blocked outside that database; reconcile original deadlines and later closure/deletion history before owner-approved reopening. Price temporary restore resources first.

## 11. Monitoring and deployment boundaries

Preserve **three monitoring boxes**, backed by two regional workspaces/Insights pairs and shared Global notifications.

- WAF logs go to **Canada East** after masking tests.
- Detailed access/probe logs remain off normally.
- Mask sensitive fields at source and test with purpose-written requests.
- Retention: **30 days, no archive**.
- Keep WAF, metrics, probes and outage alerts working independently.
- Existing **0.1 GB/day workspace caps** need measured review because reaching a cap can hide failures.
- Recovery must retarget active-origin alerts and standby expectations.

Deploy **Operations and restricted Central proof first**. Defer Front Door, standby and other paid additions until their stage. Verify runtime, scanning, SQL, extraction deletion and permissions before public access.

Before final deletion, save the verified demonstration, sanitized inventory and **fresh-recreation package outside Azure**. Recreation starts with empty application databases; **do not preserve old jobs, personal data or secrets**.

**Current resume point:** administrator-group creation, followed by resource organization and permissions. UI work is accepted. Cloud implementation must proceed through Abdela’s manual actions with explanation and verification at each step.
