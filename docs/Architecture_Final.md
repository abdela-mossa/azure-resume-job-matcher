# Emerald Final architecture reference

Reconciled 20 October 2026. Status: approved target design; Azure provisioning paused.
This is a repository reference, not evidence of deployed or tested Azure services.

## Source authority

Read the supplied `Emerald_Project_Proposal_Final.docx` (October 2026), including
its body text, tables and delivery criteria, and both pages of
`Emerald_Professor_Submission_Final.pdf` and matching Final DOCX (diagram and architecture description).
Source locations supplied by the user, outside this repository:

- `D:/GBP/WIP/Resume Scanner/Proposal/Final/Emerald_Project_Proposal_Final.docx`
- `D:/GBP/WIP/Resume Scanner/Prof Ali/Final/Emerald_Professor_Submission_Final.pdf`

These Final sources supersede v06, older proposals and conflicting UI/prototype
notes. Their operational instructions describe future requirements, not permission
to execute them. No services are added or architecture redesigned in this record.
The source files are unchanged and are not bundled into this repository.

## Selected topology

| Scope | Final selection |
|---|---|
| Global resource group | `rg-emerald-resume-job-matcher-global`: Front Door Standard, custom WAF policy, Azure Monitor Service Health/Front Door alerts, Global Action Group; subscription Cost Management budgets |
| Primary resource group | `rg-emerald-resume-job-matcher-canadacentral`, Canada Central; emerald-green primary diagram route, priority 1 |
| Standby resource group | `rg-emerald-resume-job-matcher-canadaeast`, Canada East warm standby; blue diagram route, priority 2 |
| Compute in each region | One Linux B1 App Service plan shared by Flask App Service and Azure Functions; Always On; normally one instance per plan |
| SQL | Two S0 databases on regional logical servers; asynchronous geo-replication and stable failover-group read/write listener |
| Regional dependencies | Independent private Blob/Queue Storage, Defender for Storage, Event Grid scan results, Document Intelligence Read, Key Vault, outbound VNet integration subnet with NSG, Application Insights/Log Analytics and alert rules |
| External staff services | Entra tenant and private Azure Boards organisation outside the resource groups; delegated Gmail support mailbox |

IT Admins may manually increase instance count after measuring need and revising
costs. Automatic scaling is not enabled. No customer-managed VM, private endpoints,
managed OWASP WAF rules or separate Functions Consumption plan are selected.
Resource groups are organisational boundaries. Outbound integration does not put
SQL, Storage, Key Vault or extraction services inside the subnet.

SQL uses Entra-only authentication, restricted public endpoints, application
outbound addresses and temporarily approved Database Admin addresses. Broad Allow
Azure services stays off. Configure identity/firewall settings separately on both
logical servers; database replication does not copy them. Managed identities need
explicit service permissions. Both vaults receive the same strong session-signing
secret through a secured deployment/rotation step; vaults do not synchronise themselves.
Secrets stay out of source, committed templates and telemetry.

## Public workflow and clean-file gate

Job seekers have no accounts. Planned pages cover upload, processing status,
results, aggregate analytics, About Us, Contact Us and privacy. There is no website
staff sign-in or administrator dashboard.

Validate PDF/DOCX requests, extension, signature and structure before private
quarantine. Initial limits: 5 MB per resume, five PDF pages or 15,000 DOCX text
characters. Reject encrypted/unsafe structures and bound decompression. Image-only
Word resumes need PDF because Read does not extract embedded DOCX images.

Defender scans resumes and support attachments. Functions accepts an authenticated
Event Grid scan result correlated to the exact immutable upload identity/version.
Only Clean releases that same file. Pending, malicious, failed, timed-out and
unscanned files remain blocked; editable blob tags alone cannot release a file.
The ten-minute application wait deadline expires the attempt; late results cannot
reopen it. Refuse new work before scan quotas run out. Bound retries and clean up
unresolved files. A clean scan is not a guarantee of harmless content.

Queue messages contain IDs/references, never resume contents. A queue-triggered
Function reads the clean resume, calls Read, parses skills/relevant experience/
completed education and writes profiles/matches to SQL; no separate HTTP matching
call. Processing IDs, unique result keys and checked status transitions prevent
duplicates. Bound retries, send repeated failures to a poison queue and alert IT.
The browser polls with increasing intervals. Delete source resumes after extraction
and profile storage; discard raw text after parsing.

Matching uses 60% skills, 25% relevant completed experience and 15% completed
education. Missing job requirements remove that component and renormalise weights;
unknown candidate values score zero for required components and are flagged.
Explicitly no experience required scores 100; avoid overlapping-date double counts
and invented experience. Exclude jobs without scorable requirements. Apply the
initial 60% threshold to raw scores; sort by overall score, skills score, then Job
ID; show at most five real qualifying vacancies. Scores explain alignment, not
hiring probability. Maintain 30-50 reviewed initial Canadian/US job postings with
source links and consistent record IDs; Database Admins maintain them in SSMS.

## Four staff groups

Individual Entra ID Free accounts use MFA; security groups are manually maintained.
Membership uses Entra admin center, resource permissions Azure Portal, operations
Azure tools/Cloud Shell/CLI, SQL work SSMS and support work private Azure Boards.

| Group | Final responsibilities and permissions |
|---|---|
| Super Admins | Staff accounts, membership, permissions, spending and recovery approval; Abdela is primary recovery operator |
| IT Admins | Deployment, monitoring, incident investigation and authorised recovery; Michael is designated backup approver/operator when Abdela is unavailable |
| Database Admins | Entra administrator group on both regional SQL servers; maintain jobs, manage database permissions, monitor performance and support recovery; broad access to all database data, including temporary profiles/results, for administration |
| Helpdesk Admins | Track support cases, communicate with users and assign technical work; access only released support attachments, never resumes, quarantine or SQL data |

Do not retain the older Jobs/JobSkills-only Database Admin restriction or promise
that all administrators cannot access profiles. Exact implementation assignments
and positive/negative access tests still need evidence; group names confer no
permissions by themselves.

## Support and privacy

Contact Us is a submitted website form, not a visitor mailto link. Required fields:
email, category, subject and message; name and error reference optional. Allow up
to two PDF/PNG/JPEG attachments, 5 MB each, with validation and clean-file gating.
Reject unsupported, encrypted and executable content. Record the request in SQL
before confirming receipt. Functions transfers it to private Boards with retries
and duplicate prevention, using an authorised managed-identity Entra token, not a
personal access token. Attachments remain in protected Blob storage with case links.

The source's five-state vocabulary is superseded by the approved application
amendment: New, In progress, Waiting for requester and Closed. Resolved maps to
In progress. See [Support reconciliation](Support_Reconciliation.md) for first
observed closure, verified evidence and unchanged retention responsibilities.
Actual Boards process/state correspondence still requires confirmation.
Staff reply through individual delegated access to a dedicated Gmail mailbox;
visitors have no Boards access. No mailbox address, integration or delegation has
been verified in this task.

Sessions/profiles/results become inaccessible after 24 hours; hourly cleanup retries
deletion. Delete closed support records, attachments and emails within 30 days,
including permanent Boards deletion and email Trash. Backups/soft delete may retain
recoverable copies temporarily; restored data retains original expiry times.
Telemetry/aggregate analytics exclude resume content, profiles, personal details,
cookies, passwords and secrets. These controls require implementation and testing.
HTTPS, secure HttpOnly cookies, unpredictable sessions, ownership checks, CSRF
protection, escaped output and parameterised SQL are planned application controls.

## Front Door readiness and controlled recovery

- HTTPS **HEAD `/health/ready` every 30 seconds**; at least **three of the last four**
  responses must be HTTP 200. Healthy Central has priority 1; ready East priority 2.
  Probe sampling is not a fixed switchover-time guarantee.
- East runs warm but its serving gate starts closed: readiness returns **503** until
  authorised to serve and able to reach the current writable SQL database. Readiness
  must not run paid extraction/scans per probe. Monitor standby dependencies separately.
- Front Door custom WAF rules rate-limit and block specified IPs. App Service accepts
  public traffic only through AzureFrontDoor.Backend plus this Front Door instance ID.
  If all origins are unhealthy, Front Door may still forward requests: application
  endpoints and workers must independently refuse work with a closed serving gate.
- IT investigates; Abdela approves/starts the prepared Azure CLI recovery script,
  or Michael acts as authorised backup. Take an exclusive recovery-operation lock,
  disable Central's origin, stop primary processing when reachable, and validate East
  identities, secrets, Storage, scanning and extraction. Switch SQL only when necessary.
  Forced failover requires explicit acceptance of possible unreplicated data loss.
- Test East application and writable SQL before opening its gate. Front Door routes
  after successful probes. Database Admins check data; Helpdesk updates affected users.
  For a website-only failure, retain healthy Central SQL through the listener where appropriate.
- Keep Central disabled after recovery. Check services/database synchronisation and
  control remaining work before an authorised planned return; no automatic failback.
  ARM JSON templates support recreation. Regional LRS files/queues are independent,
  not replicated: unfinished work may need resubmission.

Application/Service Health/origin alerts notify IT Admins and Super Admin through
configured email and Azure mobile-app push receivers; delivery needs testing.
Recovery within 60 minutes including operator response and at most five minutes SQL
data loss are **untested objectives**, not guarantees. Planned/forced failover,
loss scenarios, session continuity, all-origins-unhealthy and failback need drills.

## Budget and lifecycle

**$200 total in subscription billing currency; maximum 30 deployed days.** All
regions, earlier proofs, tests, tax and teardown-related charges count together.
The Final proposal selects **21 main paid days**, not a full-month commitment.
Its October 2026 CAD planning estimate is 138.28 before tax, 156.26 with illustrative
13% tax, leaving 43.74 from CAD 200. The 30-day example is CAD 210.12 with that tax
and exceeds CAD 200. These are source estimates, not verified current quotes or USD
credit values. Validate billing currency, tax, regional prices, SKU/offer access
and shared B1/identity-based Functions storage before provisioning or relying on costs.

Allowances: 400 resumes, 100 support requests, 1,000 Read pages including retries
and 5 GB total scans across regions/tests/copies. Enforce quotas/concurrency. Boards
Basic access is reserved for the Super Admin and two Helpdesk users within the first
five free users; four IT/Database practice accounts and integration identities use
permitted Stakeholder access. No paid extensions, Test Plans or mail service planned.

Budget actual/forecast notifications: $100/$150/$175 in billing currency. Review
daily; begin teardown at predicted $180 lifecycle cost to allow billing delay.
Alerts do not stop charges; stopping an app does not stop its plan charge. Reforecast
manual second-instance tests. Export evidence, remove authorised SQL delete locks
and delete chargeable resources before either limit. Record residual soft-delete/
backup retention. Deployment dates and subscription pricing remain unverified.

## Evidence boundary

The existing local validation demo is the only runtime capability checked here:
13 tests passed on 20 October 2026. No extraction, scoring, SQL persistence,
malware scanning, Boards/Gmail integration, Azure readiness or recovery is verified.
No live Render/Azure account state was inspected. See the
[implementation plan](Implementation_Plan.md) for staged acceptance evidence.

## Approved offline corrections and amendments — 21 October 2026

The source comparison is recorded in [Offline corrections](Offline_Corrections.md),
including the authoritative Final submission DOCX/PDF paths and source hashes. The
previous corrected-PDF filename is superseded. No source document was edited.

Explicit user amendment: the two regional Functions integration identities may use
the two remaining free Basic slots, subject to availability, preserving three staff
Basic assignments. The source proposal's integration Stakeholder wording needs a
later approved update. Narrow private-project deletion rights must be verified;
Basic licensing alone is insufficient. No license or live access was changed.

Explicit user policy: retain the original first-closure deadline after reopening.
Use a new linked case for follow-up without automatic content/attachment copying.
Cleanup starts on day 27, with retries before the 30-day maximum. See the current
[deployment/retention/recovery preparation](Azure_Runbook.md). The earlier evidence
boundary above is historical; no live Azure verification is claimed by offline tests.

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
