> October 28 Final6 operational update: follow [Final6 alignment](Final6_Alignment.md) and [restricted SQL restore](SQL_Restore.md) for current naming, extraction, backup, diagnostics and cost verification. Earlier contradictory preparation notes below are superseded; they are not live evidence.

# Fresh Azure recreation package and owner procedure

Prepared locally for Abdela with Implementation Guidance. **Fresh means no previous
application data is carried forward.** No Azure account access, live query, provisioning,
deployment, deletion, SQL execution, commit or push is authorized by this preparation.
The approved architecture, owner-operated workflow, security/retention controls and
current cost policy remain. Local packaging is not evidence of successful recreation.

## What is saved and what is forbidden

Save versioned infrastructure/application/operator source, approved static branding,
pinned requirements, ordered migrations, operator references, documentation, empty
configuration examples, parameter examples and exact hashes. This is a reusable
source/deployment kit, **not a database backup or state snapshot**.

Do not preserve/export/restore job or category rows, resumes, sessions, profiles,
results, support data, Boards items, mail/attachments, per-job relevance rules,
upload/scan receipts, Outbox work, incidents, counters or previous serving state.
No BACPAC, SQL data script, database backup, storage copy, queue dump or old policy
file containing job records goes into the kit or Git. Do not restore old application
data from Azure backup/soft delete when recreating. Provider-retained copies remain
subject to the existing retention/cleanup responsibilities; this task does not
authorize purging them or extending retention.

Keep all secrets, tokens, credentials, resolved environment settings, populated private
parameters/approvals and raw operational evidence out of the kit and Git. New deployment
uses a **new signing secret**, set to the same new value in the two new vaults. Never
put its value in a parameter example, ZIP, manifest, command history or recording.

## Local package construction and release finalization

`scripts/recreation.py` is standard-library, offline-only. Its explicit allowlists
include Azure source/templates, selected docs/config, the approved static files,
application Python/templates, migrations 001–013 and operator SQL references. It
does not read Azure/SQL, private parameters, `.artifacts`, `.git`, uploads, data
exports or previous deployment evidence. Tests/fixtures are not in deployment ZIPs.
No dependency is installed by the builder. Credential-pattern detection is an extra
guard, not a substitute for reviewing the finalized source diff.

Default:

```text
python scripts/recreation.py
```

It only describes preparation. To build a local **candidate**, choose a new directory:

```text
python scripts/recreation.py --build --output-directory .artifacts/recreation-candidate
```

Existing output directories are refused, never deleted/overwritten. Output:

| Artifact | Contents |
|---|---|
| FreshRecreation.zip | `source/`, Web.zip, Functions.zip, generated `parameters/*.parameters.example.json`, START_HERE.md and manifest.json |
| release-record.json | Source digest, base commit/context, exact bundle/manifest/Web/Functions SHA-256 values and release status; no secret/data |
| `source/` inside ZIP | The allowlisted editable infrastructure/application/operator source, not `.git` or database contents |
| Parameter examples | New-input placeholders; primary/standby examples differ deliberately. Flags/allow rules remain closed by default. |

Candidate manifests have `releaseCommit=null` and status `candidate-not-a-release`.
The current HEAD is recorded only as **baseCommit**; it does not identify uncommitted
source as an exact release. A source digest and per-file hashes bind the actual
candidate contents. Candidate hashes are not the later final release hashes.

When a future task explicitly authorizes finalizing/committing the reviewed work,
use a clean checkout of that exact approved release, preserving unrelated work in
its own checkout. Then run locally:

```text
python scripts/recreation.py --build --finalize --release-commit <full-40-character-HEAD>
  --output-directory <new-release-directory-outside-Azure>
```

Join wrapped lines for your shell. The builder refuses dirty trees, an abbreviated/
non-HEAD commit or unversioned selected source. It never commits or pushes. The
final manifest/record contains the exact release commit and actual package hashes;
there is no placeholder commit represented as finalized. Record those values beside
the retained code version. This preparation task cannot finalize a release while
pending changes remain and commit/push are not authorized.

Verify each retained copy using the **independently saved** release-record hash:

```text
python scripts/recreation.py --verify <FreshRecreation.zip>
  --expected-sha256 <bundleSha256-from-the-saved-release-record>
```

Verification checks member hashes, source digest, migration list, release status
and that nested deployment ZIPs match their allowlisted source. It reads ZIP members
without executing/extracting them. An internal manifest alone does not authenticate
a tampered archive; compare the independently retained hash/release commit too.
After verified extraction, recheck Web.zip and Functions.zip against release-record
hashes before publication. No live test is implied by a finalized source release.

## Parameter examples and fresh inputs

`config/recreation-inputs.example.json` explains design constants versus fresh inputs.
The builder generates examples from the actual ARM parameter declarations, including
separate regional-primary and regional-standby examples. They are **not ready-to-run**:
`<fresh-...>` placeholders are intentionally invalid, operators/IP arrays start empty,
Read availability is false and budget creation is false. Fill private reviewed copies
named `*.parameters.private.json`; never populate/commit the public examples.

| Input | Reusable design | Must be freshly supplied/verified |
|---|---|---|
| Naming and regions | Exact three group names, Canada Central/East, cc/ce naming pattern | New globally unique 3–12 lower-case alphanumeric prefix; actual fresh app/storage/vault/SQL/Read/Front Door names. Check soft-deleted name collisions; do not purge/reuse protected data to make names work. |
| Subscription and funding | Owner-only stages, current approved controls | Actual subscription, eligibility, CAD currency/current value/tax/expiry, quotas/SKUs/APIs and updated inclusive lifecycle cost approval. |
| Tenant/staff | Four staff responsibilities, MFA and broad Database Admin group | Actual tenant/group IDs, memberships and operator IDs; review reuse or create fresh. No old managed identity ID may be copied. |
| SQL | S0, database name emerald, Entra-only, manual failover | New servers, fresh empty primary, actual new read/write listener, new application SQL users/roles on both servers and fresh allowed outbound/operator IPs. |
| Storage/queue/Read/events | Selected containers/queue, LRS, scan gate and Read flow | Actual new endpoints/topic/function IDs and system-key delivery; no old blob/queue contents or event subscriptions restored. |
| Vault/configuration | New secret must match across the two new vaults | New secret value through a secured owner procedure; fresh vault URIs/references, app identities/role scopes and resolved-reference tests. No old secret/session cookie reuse. |
| Public/global/network | Front Door/WAF settings, readiness 3-of-4, subnet/NSG design | Actual new Front Door instance ID/origin hosts, integration subnet IDs, operator CIDRs, service firewalls and current app outbound addresses. |
| Monitoring/cost | Fixed numeric telemetry and approved alert meanings | Actual receivers/action-group/workspace/profile IDs; verified query schema and delivery. Reuse/review an existing portal budget, never duplicate it automatically. |
| Support | Seven categories, limits, lifecycle and manual replies | Actual process/type/state mapping, marker field, permissions/free Basic capacity for new identities, release access and delegated mailbox setup. No old cases/mail/attachments. |

The archived funding file records the **2026** CA$283.31 credit, approved alerts
100/175/225, daily review 15, lifecycle closeout 240, reserve 43.31 and maximum 30
deployed days. CA$100 unexpected contingency is not planned funding. That credit
expires November 24, 2026. November 20 submission/November 22 cleanup are historical
working targets for this run, not an authorization for another deployment. The
scripts intentionally reject expired credit/cutoffs. A later deployment requires
fresh owner funding/date approval and a reviewed versioned update of the funding
configuration **and associated execution guards** before any paid action. Do not
disable checks, falsify dates or assume the credit is renewed. Reuse the architecture
and packages, not an expired financial authorization. No extra service is approved.

## Ordered fresh recreation

All live steps below are performed personally by Abdela with Guidance, never Codex.

1. **Retrieve and verify off-Azure artifacts.** Verify independent hashes and the
   exact source release. Review the inventory/diagram for the intended architecture,
   not as values to import. Ensure the target three groups are absent/empty and
   the intended primary database is genuinely new; stop on unknown existing resources
   or records. Do not automatically delete/merge them to force a fresh deployment.
2. **Approve prerequisites and staging.** Confirm fresh funding, available B1/Python/
   Functions runtime, Linux ODBC Driver 18 and wheel/build compatibility, selected
   regional Read, subscription/role permissions, current cost forecast and bounded
   proof window. Retain explicit stage approvals and owner identity checks. Default
   no-execute behavior stays. No resource creation at application startup.
3. **External dependencies.** Review/reuse or freshly configure Entra groups, Boards
   and Gmail as below before enabling features. Old IDs/configuration are not proof
   of current access. Do not restore their previous content.
4. **Provision Operations and restricted Central.** Use reviewed fresh parameters
   with existing deploy.ps1 Operations/Primary stages. One shared B1 for web/Functions,
   fresh S0, regional Storage/Queue/Defender/Event Grid/Read/Key Vault/network/monitoring.
   All backend/public/worker/support/release-access flags initially false; queue and
   poison bindings disabled; empty Front Door ID leaves public ingress denied. No
   East or paid Front Door is needed until the approved later stage.
5. **Empty-database migrations, not restore.** As the owner/Database Admin, apply
   001_initial → 002_permissions → 003_save_reviewed_job → 004_attachment_constraints →
   005_offline_corrections → 006_approved_support_stages → 007_job_analytics →
   008_support_reconciliation → 009_database_completion → 010_scan_lifecycle →
   011_jobs_details_salary → 012_job_authority → 013_file_authority. Read every GO
   batch, RCSI prerequisite and transaction/data-protection guard; never skip/alter
   history or fabricate SchemaVersions. These are manual SQL operations, not an app
   startup action. Primary primaryDatabaseId is empty; do not point it at an old DB.
6. **Verify fresh initialization before any proof/intake.** Use the reviewed, read-only
   operator_fresh_database_check.sql (approval defaults zero). Expect 14 tables/eight
   FKs; only SchemaVersions 1–13 and one RecoveryControl row with ServingEnabled=0,
   ServingRegion=NULL, Revision=0. Jobs, AnalyticsCategories, sessions/uploads/profiles/
   results/support/history, ScanInbox/Outbox/failures/counters all start empty. A
   failure is an investigation, not permission to clear/restore records. Operator
   SQL/query references are not numbered migrations or additional tables.
7. **Permissions and fresh configuration.** Configure actual new web/Functions managed
   identities and SQL roles, Database Admin Entra administration on both eventual
   servers, exact firewall IPs and service endpoint/NSG paths. Set a new signing secret
   securely; configure real endpoints, identity host/binding settings and disabled
   feature flags using azure.env.example as names only. Verify default denial and
   role boundaries before opening even the private proof path. No fake verification
   flags, permissive scan bypass, mock backend or missing-driver fallback.
8. **Deploy the verified application ZIPs.** Existing publish.ps1 binds the exact
   package hash, owner, target app/region and closed gates. Source packages use the
   approved Linux remote build; no installed dependency is assumed included. Verify
   actual Oryx/native/ODBC startup and Functions indexing. Add the real authenticated
   scan subscription only after its target is indexed. Package verification alone
   proves neither runtime compatibility nor working identities.
9. **Restricted proof and cleanup.** Follow Owner_Proof_Closeout_and_Recording.md,
   using consented new inputs and the normal security path. No old jobs or categories
   are loaded: actual connected empty SQL yields genuine zero/no-jobs behavior.
   Any later real data population requires separately approved fresh review; there
   is no seed or automatic import. End/erase within the approved proof window or
   obtain explicit budgeted continuation. Preserve exact scan/deletion confirmation.
10. **Complete the approved regional/global design.** East's primaryDatabaseId must
    point only to the **new primary**; geo-replication copies its new schema/state,
    not the retired application's data. Add the manual failover group/listener,
    update both apps to that listener, configure identities/firewalls on both SQL
    servers, and set the same new secret in both new vaults. Deploy Front Door/WAF
    later, with origins initially disabled; keep standby serving/worker gates fenced.
11. **Live verification and release decision.** Revalidate scan authentication/late/
    changed events, ownership/CSRF, SQL transactions/leases, actual Read and cleanup,
    both-region readiness, monitoring, planned/forced recovery and controlled failback.
    Confirm support/free Basic permissions, independent released scans and real
    before-teardown closeout. Activate only verified features through explicit owner
    approval. No fabricated jobs/results/analytics or simulated submission. Required
    scoring 60/25/15, qualification/ranking, salary optionality and UI stay unchanged.
12. **Recording, evidence and next closeout.** Follow the approved recording/inventory
    and genuine-erasure checklist. A successful fresh recreation claim requires
    these actual live checks; static tests/manifests are not deployment evidence.

## Dependencies outside the three groups

| Dependency | Reuse after review | Fresh setup or changes required |
|---|---|---|
| Entra tenant/four staff groups | Tenant and intended group definitions may remain; verify MFA, members and scoped roles. | New tenant/groups only if owner chooses; fresh new app principal IDs, role assignments and both-server SQL users. Remove obsolete identity grants through separately authorized cleanup. Never delete a shared tenant/group to recreate the app. |
| Azure Boards organization/private project | May reuse the empty, reviewed project/process/marker-field definitions. | Confirm actual state mappings and manual follow-up relation, private Area Path permissions, current free Basic capacity (three staff plus two new Functions identities). Old identities/items are not copied or recreated; old case deletion must already be genuinely confirmed. No licence purchase assumed. |
| Delegated Gmail | May reuse the mailbox with verified current individual delegations/MFA and manual staff responsibilities. | Fresh mailbox/delegation only through owner setup when necessary. Do not import any old mail, Trash, attachments or case correspondence. The application still does not send replies. |
| Budget, receivers and subscription assignments | Reuse/review the existing portal budget and authorized current receivers, avoiding duplicates. | Verify funding/currency/expiry, scope/period, role IDs and receivers afresh. Do not archive populated settings/credentials as recreation inputs. |
| Git/source and evidence storage | Keep the exact reviewed release and sanitized resource inventory/verification summaries outside project resources. | Hash-verify copies and owner access before deleting infrastructure. Personal proof/case receipts are cleanup material, not recreation artifacts. |

## Mandatory pre-final-teardown artifact check

Before final teardown, Abdela confirms and records (no automatic scheduling):

- [ ] Approved release source exists at an exact full commit, with no unrelated work
  silently included; finalized recreation package and release-record hashes match.
- [ ] FreshRecreation.zip, release-record.json and the versioned source are saved in
  **at least one owner-controlled location outside every Azure resource being deleted**;
  a second independent copy is recommended. Not only in a VM, app filesystem, Blob
  account, vault or Cloud Shell storage in the teardown scope.
- [ ] Verify the copied bundle using its independently retained hash; inspect its
  source, parameter placeholders, Web/Functions hashes, complete migrations and
  fresh-check/operator instructions. Candidate != finalized release. If finalization
  is not yet authorized, obtain that separate approval before final release capture.
- [ ] Sanitized created-resource inventory, deployment revision, nonpersonal pass/fail/
  timing summaries, cost report and required checked submission recording are saved
  separately outside the deleted resources. Do not put recordings, raw logs, SQL rows,
  resumes, session/upload/case receipts or mail into the recreation ZIP or Git.
- [ ] Confirm the kit has no prior application data, credentials/private parameters
  or old signing secret and contains no automatic seeding/startup migration path.
- [ ] Complete the existing genuine cleanup checks and provider backup/soft-delete
  responsibilities. Artifact preservation is not proof of deletion and does not
  extend the credit, deployed-day or privacy deadlines. Notify Abdela immediately if
  unsaved artifacts/failed cleanup threaten the limits; do not silently spend contingency.

This adds a reproducible, inspectable **fresh** setup path. It deliberately does not
provide database/state recovery or promise that future quotas, pricing, APIs, runtime,
permissions, dependencies or regional availability will remain unchanged.


## Local verification for this preparation

239 automated tests pass, including source/data exclusion, empty examples, closed
parameter defaults, refusal to finalize dirty/nonmatching releases, clean/tracked
release metadata, package-to-source consistency, manifest/archive tamper detection
and the static fresh SQL initialization check. PowerShell syntax, dependency and
whitespace checks also pass. Candidate construction/hash verification was performed
locally; no dependency was installed and no Azure/SQL service was accessed. The
current exact release commit remains unset because pending work is uncommitted.
Actual provisioning/migrations, Entra/SQL permissions, Linux/ODBC/runtime builds,
network/scan/Read/support integrations and regional recovery require future live
owner verification. No local artifact test establishes that recreation succeeded.
