> Pre-publication preparation record. Publication and Render status are superseded by this directory’s README; runtime hashes are unchanged.

# Text-only Contact activation — Portal Setup III handoff

Prepared 19 November 2026 ET. **LOCAL RELEASE READY; CLOUD EXECUTION NOT AUTHORIZED.** This is a separate activation stage after accepted M5.7 text-only acceptance. No earlier acceptance is reopened.

## Scope and approval

Deploy the two locally tested candidates below, exclude historical work using one immutable UTC boundary, then make new text-only Contact requests reach Boards through the normal minute timer. On success **leave Contact live and automatic dispatch enabled**. Attachments, email replies, staff-state synchronization and extended operation testing remain deferred. `resume_worker` stays Disabled.

Owner decision before Task 0: approve this exact release, the two OneDeploy deployments, listed configuration/restarts, one synthetic webpage submission, scheduled dispatch, bounded read-only SQL/Boards/telemetry validation, and conditional stop/fallback. No manual Function invocation, queue operation, historical replay, permission/network change, or counter reset is included. Local preparation approval does not authorize Azure execution.

The changed Web source has not been pushed; Render has not checked this candidate. Earlier Render PASS for `1c1448045f99345fbcd3c9bf8395ff3cbef32928` does not cover these four new Web files. If retaining the plan's GitHub/owner-Render promotion gate, complete that separately before Azure approval; otherwise explicitly accept local browser evidence for this promotion. Do not silently mark Render passed or push under this preparation-only approval.

Portal Setup III: present **one task in one window at a time**, explain its purpose, run that task's grouped commands, wait for readback, then continue successful branches without routine Codex review. Maintain one execution record. Ordinary folder/session/UI differences may be adapted; do not alter hashes, scope, boundary or business-attempt budget. Stop dependent actions on any failed gate.

## Frozen artifacts

Repository root: `D:\GBP\WIP\Resume Scanner\azure-resume-job-matcher-github\azure-resume-job-matcher`.
All files below are under `.artifacts\module5-contact-activation-release\`.

| App | Candidate | SHA-256 | Manifest entries |
|---|---|---|---|
| Functions | `Emerald-RSJM-Functions-Contact-Activation-2026-11-19-384d6ddd.zip` | `35b187b057b62da64ab4095022fcba034e3221b5de6d7129e11c1a519c6e2468` | 33 |
| Web | `Emerald-RSJM-Web-Contact-Activation-2026-11-19-0fba04e9.zip` | `c3831f899e1e637b8ee228621bf784461f4c483354bde14384eb17861512dc06` | 63 |

`contact-activation-manifest.json` contains every path, size, file hash, source fingerprint and exact changed-file list. These are source-fingerprint filenames, **not new Git commit IDs**. `functions-changes.diff` and `web-changes.diff` show exact changes from accepted deployed ZIPs. Required root assets retained; no tests, local settings, bootstrap/hooks, virtualenv, Azurite state or credentials included.

Exact copied fallback artifacts (do not rebuild):

| App | Accepted deployed fallback | SHA-256 | Deployment provenance |
|---|---|---|---|
| Functions | `Emerald-RSJM-Functions-Module5-Final-TextOnly-2026-11-19-5bfad8cc.zip` | `e9f74a4fb8dc3ad8666a2f5912cc1ca81a3a269b9adac344cdb3242978d072e1` | `34eabda4-1ea2-4769-aab9-1c072e194cd3` |
| Web | `Emerald-RSJM-Web-Module5-Final-TextOnly-2026-11-19-1c144804.zip` | `8165b74e9446964e693858e2225d326ba1b5343d60ea6ae20c46ef2a805be6a0` | `1d5f9e19-1025-4819-b0a1-71f723e20c6a` |

## What changes and what is already covered

Functions adds `support-active-text-only`, requiring `EMERALD_SUPPORT_ACCEPT_FROM_UTC=YYYY-MM-DDTHH:MM:SSZ`. Both request and Outbox creation timestamps must be at/after this value. No attachments or deletion work is eligible. The scope is checked at claim, transfer, lease recheck and atomic Boards-create latch. Existing safe marker/latch/acknowledgement, lease, retry and readiness behavior is retained. The minute timer is unchanged; there is no manual-dispatch fallback. Missing/malformed boundary fails closed.

Web uses “Send request,” saves before showing a receipt, displays a disabled optional attachment control, fixes Message/hint spacing and clearly disables unavailable intake. The exact approved green logo bytes/header behavior are unchanged. `demo` remains the closed configuration value, but this candidate displays “Contact requests are temporarily unavailable,” not demo wording.

Reuse accepted SQL/schema/identity, Boards marker/routing/access, policy, privacy and prior deployment-route evidence. Do not inventory them again. Do not remediate the observed OpenTelemetry dependency warning without a demonstrated causal defect. No source defect in the logo or dependency change is part of this release.

Historical request `b5d3d9b8-eaba-4013-98c2-7db4be918ba5`, retained PNG request `590109ec-053b-4dd1-93cb-c90ec2ab2dda`, and completed accepted request `d965afad-a62f-4f94-808e-f52aa8c72d17` are preserved. The boundary excludes old intents; no SQL edits, latch resets, queue reads or cleanup are needed. Do not roll the boundary forward after new public requests have been accepted.

## Task 0 — Cloud Shell Bash: load the approved packet and record context

Purpose: verify exact bytes and existing observation route before any mutation. Upload **the execution packet**, not an arbitrary old runtime ZIP; extract it into an empty task folder, `cd` there. Verify its external SHA-256 against the release report before extraction. No `set -x`.

Only after owner approval:

```bash
export M5_CLOUD_EXECUTION_APPROVED=yes
source ./00-context.sh
bash ./read-settings.sh | tee initial-settings.json
export M5_PHASE=staging
python3 read-host-state.py | tee initial-host.json
```

Expected: candidate/fallback hash PASS; existing linked App Insights resolved; Web `demo`; Function support=false, mode=resume-process-only, target blank; seven work Functions disabled and metrics enabled. `read-host-state.py` uses an in-memory master key for authenticated GET only; it never prints/persists the key or invokes a Function. If main-site policy prevents this existing read route, stop—no network broadening or key pasted into chat. If telemetry link alone is missing, use the existing Function-linked Application Insights Overview **Application ID** with `python3 resolve-telemetry.py APPLICATION_ID`; do not search across resources or create telemetry.

If initial state differs, record the difference and stop before staging; do not infer it from old reports. This is a narrow execution-safety check, not repeated readiness inventory.

## Task 1 — Cloud Shell Bash, then Function Deployment Center: stage Functions

Purpose: install the boundary-capable dispatcher while every work Function remains disabled.

```bash
bash deploy-functions.sh
```

In Function Deployment Center inspect **the returned deployment ID**, not merely the latest unrelated row. Expected OneDeploy accepted, Oryx build success, Active/Succeeded. If CLI times out/disconnects/returns 403: **do not repeat deploy**; inspect that deployment record first. HTTP acceptance is not build proof. No access-rule edits are authorized by this handoff.

After successful build, in Function SSH run the complete contents of `verify-functions-paste.sh`. Its compressed, hash-checked body avoids long literal manifest lines. Expected `source_proof=PASS`, 33 matching files, policy target/hash PASS. Do not run the Web checker here. Missing/truncated paste or SyntaxError is tooling HOLD; transfer the exact checker file through the existing permitted route instead of altering its content or redeploying.

Return to Cloud Shell:

```bash
export M5_PHASE=staging
python3 read-host-state.py
bash read-settings.sh
```

Expected host Running, all eight indexed, seven work Functions Disabled, metrics Enabled; policy setting still `/home/site/wwwroot/config/support-policy.json`. No policy-setting update is needed. If deployment/build/indexing/source proof genuinely fails, stop, retain IDs/logs, and use the conditional fallback below only under the release approval.

## Task 2 — Cloud Shell Bash, then Web Deployment Center/SSH: stage Web

Purpose: install honest closed/live text-only UI without opening intake.

```bash
bash deploy-web.sh
```

Verify returned deployment ID, Oryx success, Active/Succeeded. Same no-blind-redeploy rule applies. In Web SSH run `verify-web-paste.sh`: expected exactly **63** matching files and one unambiguous live Gunicorn app root. It detects the actual worker cwd; `/home/site/wwwroot` may contain Oryx output rather than extracted Python source. A 33-file result is the wrong checker.

In Web SSH, check internal health without printing response content:

```bash
curl --max-time 35 -sS -o /dev/null -w 'INTERNAL_HEALTH=%{http_code}\n' http://127.0.0.1:8000/health/ready
```

In Cloud Shell:

```bash
curl --max-time 40 -sS -o /dev/null -w 'FRONT_DOOR_HEALTH=%{http_code}\n' "$M5_FRONT/health/ready"
```

Expected 200, Azure Web Running/Healthy. Fresh browser `/contact` must show concise unavailable notice, Send request **disabled**, disabled attachment control, correct logo. No POST. For startup delay, permit one bounded wait of up to 3 minutes then one status/health read; persistent 503/unhealthy is HOLD, not a reason to switch region/settings or redeploy blindly. 403 means ingress, not app health; 504 alone is not source mismatch. Record OpenTelemetry warning separately if still present.

## Task 3 — Existing SSMS window: freeze one SQL UTC boundary

Purpose: separate new legitimate work from preserved historical cases without mutating SQL.

Use the existing authorized Entra route to `fg-emerald-rsjm-wus3-wcus.database.windows.net`, database `db-emeraldrsjm-primary`. Execute `cutover.sql` **once** while Contact is closed and dispatcher disabled. Record the emitted whole-second UTC value. In `boundary-check.sql`, replace `PASTE_FIXED_UTC_BOUNDARY` with this exact value and execute it once after that time.

PASS: boundary_has_passed=1; post_boundary_support_intents=0; remaining_contact_quota>=1. No counter reset, cap increase, job seed, migration or permission grant. If SQL read access/session is unavailable, stop; do not recreate broad catalog worksheets. If new intent count is nonzero, preserve the boundary/rows and stop for custody review, rather than moving the boundary to exclude accepted work.

## Task 4 — Cloud Shell Bash: configure boundary, then enable only the timer

Purpose: safely replace single-request selection with normal new text-only eligibility.

```bash
export M5_CUTOVER='PASTE_THE_RECORDED_SQL_UTC_VALUE'
bash configure-boundary.sh
bash read-settings.sh | tee boundary-settings.json
export M5_PHASE=staging
python3 read-host-state.py
```

Settings save causes a whole-app restart. PASS saved support=true, mode=support-active-text-only, exact fixed boundary, selected request blank; dispatcher still disabled, metrics enabled, six unrelated work Functions disabled. If unexpected previous selector, policy or state is found, stop. Do not delete the boundary on restoration.

Then:

```bash
bash enable-timer.sh
export M5_PHASE=active
python3 read-host-state.py | tee active-host.json
bash read-settings.sh | tee active-settings.json
```

Expected only `deliver_outbox` and `operational_measurements` enabled. The other six are Disabled: `malware_scan_result`, `resume_worker`, `hourly_cleanup`, `poison_alert`, `synchronize_support`, `standby_observation`. Timer schedule remains `0 */1 * * * *`, run_on_startup=false/use_monitor=true. A past-due execution can occur after restart; while intake is closed, no post-boundary case exists. Do not count an empty run as acceptance or manually invoke the timer.

## Task 5 — Cloud Shell Bash, then public browser: open and submit once

Purpose: demonstrate the actual public website plus automatic delivery, not a manual admin call.

```bash
bash open-web.sh
bash read-settings.sh | tee live-settings.json
```

After restart and health recovery, fresh `/contact`: Send request enabled; no demo/unavailable copy; file chooser visibly disabled; privacy/required guidance retained. If live readback but closed browser persists, inspect actual worker context using the exact source-proof root; do not submit, refresh into multiple POSTs or change packages without evidence. Keep business budget unconsumed until a real POST.

Submit **one synthetic request, no attachment**:

- Name: `Synthetic Activation`
- Email: `m5-activation@example.invalid`
- Category: General (`general`)
- Error reference: blank
- Subject: `M5 scheduled text-only activation`
- Message: `Synthetic project acceptance only. No personal data. No attachment. No email reply required.`

Record receipt UUID and UTC submission time. Receipt must appear only after saved request; it must not promise email or reply. On timeout, no receipt, error or uncertain response: **do not submit again**. Close intake and preserve evidence; inspect only exact known case/reference if available. No dispatch invocation is authorized or necessary.

## Task 6 — SSMS, then Cloud Shell: one bounded completion evidence packet

Purpose: prove one saved receipt became one private Boards issue through a normal scheduled invocation. Wait through the next normal minute plus at most 3 minutes for SQL completion; no manual trigger. A known terminal failure stops dependent acceptance immediately; do not wait for business retries to turn a failed gate into a claimed pass.

Cloud Shell: record exact receipt and submission time; generate read-only SQL:

```bash
export M5_RID='RECEIPT_UUID'
export M5_SUBMITTED_UTC='RECORDED_UTC_TIMESTAMP'
python3 make-sql-snapshot.py "$M5_RID" > case-snapshot.sql
cat case-snapshot.sql
```

Run the generated SELECT-only SQL in existing SSMS. It returns this exact receipt/Outbox and protected historical-case metadata, not form contents. PASS: exactly one request and support intent; synthetic_fields_match=1; reference_only=1; uploads=0; both creation times after boundary; BoardItemId set; Attempts=1 for this clean acceptance; creation latch and CompletedAt set; no active lease/token. State may remain **New**: staff synchronization is deferred; do not require Delivered/Done or manually alter state. Historical rows must remain unchanged. If incomplete, allow one final snapshot at the fixed observation deadline, then stop. Never clear a create latch or lease to retry.

Record returned Outbox UUID and BoardItemId:

```bash
export M5_OID='OUTBOX_UUID'
python3 query-boards.py
python3 verify-board-result.py BOARD_ITEM_ID
python3 make-terminal-query.py
az rest --method post --url "https://api.applicationinsights.io/v1/apps/$M5_AI/query" --resource https://api.applicationinsights.io --body @m5-terminal-query.json --only-show-errors -o json > terminal-evidence.json
python3 -m json.tool terminal-evidence.json
```

Expected exactly one exact-marker Issue; project/type/Helpdesk area/title/reference and synthetic description checks true, no attachment section/relations. WIQL POST here is read-only query, not issue creation. Do not print tokens, full work-item body or unrelated request contents.

Telemetry PASS: exact-case `support_delivery_acknowledged reference=<rid> outbox=<oid>` linked by nonempty operation/invocation to successful `deliver_outbox` host request, plus host execution details showing **Timer fired** (not an admin/manual reason). Capture that terminal invocation's ID, UTC time and duration from its existing Invocation Details view; no new invocation. Missing traces do not prove failure or success. Permit one final read of the **same bounded query** after an extra 2-minute ingestion wait only if empty/incomplete. If still uncorrelated, stop activation as inconclusive; do not enter a query loop or silently waive the criterion.

## Task 7 — disposition and restoration

**PASS:** all evidence above consistent, exactly one webpage POST, **zero manual Function invocations**, one normal scheduled delivery, no unrelated work observed. Leave Web live, Function support=true, active-text-only mode, blank selected ID, **same boundary**, dispatcher/metrics enabled and six unrelated work Functions disabled. Record final narrow settings/state readback with `read-settings.sh` and active host checker. No forced demo restoration on success. New eligible public text requests can now create Boards issues normally; quotas/backoff/latches still apply. This is bounded activation acceptance, not an email/attachments/continuous-operation guarantee.

**FAIL/HOLD at any gate after changes:** run `bash stop-activation.sh`; record readback. This closes Web intake first, disables dispatcher and support, restores resume-process-only/blank selector, leaves metrics enabled. Retain boundary and all accepted/uncertain data. An in-progress invocation may already have committed a latch or Boards create; disabling timer/restart does not undo it. Reconcile exact evidence before any later recovery; no blind replay, reset, deletion or new boundary.

**Conditional code rollback:** only for demonstrated candidate deployment/indexing/regression, after closed-state restoration. Redeploy the exact corresponding fallback through the same OneDeploy route (Functions first if both are affected):

```bash
az functionapp deploy --subscription "$M5_SUB" -g "$M5_RG" -n "$M5_FUNC" --type zip --src-path Emerald-RSJM-Functions-Module5-Final-TextOnly-2026-11-19-5bfad8cc.zip --only-show-errors -o json
az webapp deploy --subscription "$M5_SUB" -g "$M5_RG" -n "$M5_WEB" --type zip --src-path Emerald-RSJM-Web-Module5-Final-TextOnly-2026-11-19-1c144804.zip --only-show-errors -o json
```

Run only affected-app rollback(s), not both automatically. Record new fallback deployment ID/build; run the corresponding `verify-fallback-functions-paste.sh` / `verify-fallback-web-paste.sh` in that app SSH (33/63 matching fallback files; the candidate checker correctly will NOT pass fallback), closed mode, existing health and staging Function states. Do not roll back just for a telemetry warning or service readiness timeout with no code causation. Stop on rollback uncertainty.

## Single consolidated evidence return

Record approval/packet hash, both deployment IDs/build results, source-proof roots/counts, fixed UTC boundary, settings transitions/restarts, receipt/Outbox/Board IDs, SQL counts/latch/ack/lease, exact one Issue, scheduled terminal invocation and acknowledgement correlation, final settings/states, invocation/POST budgets, and any stop/rollback. Label Portal-verified versus owner-reported; never call configuration proof runtime success.

No attachments, real personal data, queue requests, scan bypass, OCR, email, staff synchronization, unrelated activation, grants, network widening or historical cleanup are included. Later modules and deferred limitations remain unchanged.
