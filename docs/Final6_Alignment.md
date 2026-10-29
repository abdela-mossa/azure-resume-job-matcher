# Final6 implementation and owner verification

October 28, 2026. Local preparation only. Final6 proposal and its embedded architecture were read as intended design, not deployment evidence. The companion architecture PNG was inspected. Neither source was edited. The repository was clean at inspection; no pending unrelated work existed. No Azure account access, live SQL, provisioning, deployment, deletion, renaming, commit or push is authorised by this task.

## Comparison and changes

Already aligned: two shared Linux B1 plans, two S0 databases, 14 tables including SchemaVersions, eight SQL foreign keys, migrations 001–013, exact-file clean scan before processing/release, ownership checks, original session/support deadlines, retry/confirmation controls, 60/25/15 scoring, qualification/ranking and optional salary, manual scaling and operator-approved recovery. No schema migration or scoring change is required.

Local changes prepare the four Final6 groups, Central extraction plus East US standby extraction, SQL Geo redundancy/seven-day PITR/no LTR, explicit pre-upload US processing disclosure, extraction deletion receipts outside SQL, operational processing-failure alerts, sampling exclusions for traces/exceptions, separate source scrubbing settings, an East-workspace diagnostic destination initially disabled, and the existing quarterly budget settings. Header lettering changes to Emerald RSJM with a visible word space. Existing source lettering and gemstone remain available unchanged.

## Naming deployment permissions and inventory

| Intended group | Contents and deployment stage |
|---|---|
| rg-emerald-rsjm-global | Operations stage: shared Action Group and subscription Service Health. Later Global stage: Standard Front Door/custom WAF; OriginAlert and FrontDoorDiagnostics stages. |
| rg-emerald-rsjm-canadacentral | Primary web/Functions/shared B1, S0, Storage/Queue/Defender/Event Grid, Key Vault, outbound network and Central monitoring pair; primary Document Intelligence. |
| rg-emerald-rsjm-canadaeast | Standby web/Functions/shared B1, S0 replica, independent Storage/Queue/Defender/Event Grid, Key Vault, network and East monitoring pair. No Document Intelligence account here. |
| rg-emerald-rsjm-eastus | ExtractionStandby stage: S0 Document Intelligence and its scoped Canada East worker access only; no East US application, storage account, SQL or workspace. |

Use Emerald RSJM for company/project labels. Fresh constrained identifiers can use `emeraldrsjm` (11 characters) with regional suffixes; hyphen-capable names may use `emerald-rsjm` where the generator/service length allows. Do not change the existing SQL database identifier `emerald`, lock `emerald-sql-protection`, metric names, environment variable names or signing references just for display consistency.

Legacy candidate group identifiers are `rg-emerald-resume-job-matcher-global`, `rg-emerald-resume-job-matcher-canadacentral` and `rg-emerald-resume-job-matcher-canadaeast`. Their existence is UNKNOWN. Before executing scripts, Abdela must map actual full resource IDs, actual groups, app/server/listener names, storage/vault/custom extraction endpoints, identities and alert/workspace IDs to intended roles. New script defaults target Final6 names and are fresh-creation preparation, not authority to create replacements for existing resources. If legacy resources exist, review explicit script/parameter mappings with Guidance first; never rename, move or duplicate them for consistency. Inventory currently enumerates the four intended groups; inspect legacy groups separately until mapping is resolved.

Keep the four staff groups and least-privilege roles from the runbook. Canada East worker receives Cognitive Services User at the East US extraction resource scope; configure Central worker independently at Central. Regional SQL Entra users/firewalls and Key Vault secrets require separate owner verification. Restrict workspace query access to IT Admins and Super Admins, including inherited subscription/group roles and resource-context access. Database/Helpdesk groups must fail detailed-log reads. Workspace-only log access is prepared; inherited broad roles require owner reconciliation, not an invented deny policy.

Deployment order remains restricted Central proof (at most 24 hours), then budget-approved continuation. Create Canada East worker before assigning its principal to East US extraction; set `standbyReadEndpoint` to the actual East US custom endpoint. All application gates start closed. Run owner validate/what-if for each template. Inventory, package and recover using actual mapped IDs. Cleanup covers both Canadian accounts/endpoints and the East US service before removing regional groups; retain Global notifications until last. Subscription budgets, Entra/Boards/Gmail are separately scoped and never removed by deleting a resource group.

## Extraction compatibility and cleanup evidence

Pinned SDK `azure-ai-documentintelligence==1.0.2` exposes `begin_analyze_document`, poller `details.operation_id` and `delete_analyze_result`; installed SDK default and explicitly selected API are `2024-11-30`. Runtime uses S0 `prebuilt-read`, binary submission, a custom subdomain and managed identity, not a regional generic endpoint or resource key. Abdela must verify subscription eligibility in Central and East US, PDF/DOCX behavior, SDK/runtime support, effective analyze/read/delete permissions, HTTPS/DNS/Entra token paths from each integration subnet and restrictive NSG/firewall compatibility. No availability or end-to-end recovery claim follows from local SDK inspection.

Before submission, the worker persists an opaque cleanup intent in the existing private regional `ops-locks/extraction/` container. It then records the returned result ID and original endpoint/deadline, deletes the analysis result after retrieval or failure, and records confirmation. Unknown submissions, unreachable endpoints or failed receipt writes remain pending and block another extraction for that upload. Cleanup retries pending IDs and emits `cleanup_failed`; original deadlines never restart. Confirmed receipts are removed after original expiry. Unknown IDs need owner reconciliation; automatic provider retention is not represented as successful early deletion. Blob deletion and extraction deletion are separate evidence. No submitted text or extracted content enters the journal.

The runtime cleans its original account and configured endpoint. The guarded `maintenance.py cleanup-extraction-endpoint` operation prepares endpoint cleanup even with workers closed; its private approval binds the original Blob and Read endpoints. Teardown requires `extractionCleanupVerified=true` based on both endpoint/account checks. After recovery Abdela must also run cleanup for the original Central account/endpoint; East's account/endpoint covers East US attempts. Do not infer cross-region journal replication. Preserve both accounts and endpoint access until pending/uncertain submissions are reconciled. A lost/unavailable journal or unknown submission ID is a release/closeout blocker requiring escalation. API confirmation is not a promise about all internal provider copies. Verify submitted-content AND result deletion semantics and timing with current service documentation and an artificial-file test at both endpoints before accepting affected uploads. See [Document Intelligence FAQ](https://learn.microsoft.com/azure/ai-services/document-intelligence/faq?view=doc-intel-4.0.0).

## Monitoring and detailed diagnostics

All three monitoring boxes and both regional workspace/Insights pairs remain. Shared-workspace consolidation is paused. Global Action Group, subscription Service Health and active-origin alert remain. KQL now includes emitted `processing_failed`. Trace/Exception sampling exclusions preserve critical measurements; owner must still verify host filtering, AppTraces versus web AppServiceConsoleLogs collection, JSON prefix formatting, actual schema and ingestion latency. Workspace caps remain 0.1 GB/day each: a reached cap can hide failures. This is an unresolved operational conflict until measured volumes and independent outage notifications are proven; do not claim guaranteed critical-log delivery or silently raise caps.

Recovery/failback updates the active-origin dimension before enabling the target; both standby-observation rules are disabled during transition. Operational alerts remain on in both workspaces. Once source services are reachable and a real dependency observation succeeds, owner re-enables observation only for the intentional standby; intentional readiness 503 is expected and must not page as an outage. Record actual rule IDs and origin dimension values in recovery evidence. If monitoring updates fail, target remains fenced. No paid extraction or malware scan belongs in routine health probes.

Front Door profile access-log scrubbing and WAF policy scrubbing are separately prepared using documented ARM fields/APIs. Mask complete URI and request IP; WAF additionally masks query/header/cookie/form/JSON field collections. WAF custom rate/IP protection remains in Prevention with no managed OWASP rules. The diagnostic template points directly to the existing East workspace; WAF collection defaults OFF until `maskingVerified` is supported by evidence. Detailed access and probe logs stay OFF normally. Metrics, health probes, firewall and outage alerts operate independently.

Owner test: in a restricted artificial-traffic window, verify source scrubbing is accepted on Standard, generate WAF blocks containing marker IP/URL/query/header/cookie/form/JSON values and inspect every resulting field. Test multipart/file-name fields too: documented form/JSON masking is not proof that arbitrary multipart values are covered. Test access logs separately only in an approved temporary troubleshooting window with artificial traffic, then disable them. Verify full URL (including origin URL) and ClientIp/SocketIp masking, no sensitive fields/duplicates, exact East destination, and one diagnostic route. Until acceptable results, keep affected detailed collection disabled. Unsupported selected-tier/API/field behavior must go to Planning & Architecture; do not silently select Premium or collect unmasked data.

Use 30-day interactive and total retention without archive on applicable actual tables. Templates prepare AppTraces, AppServiceConsoleLogs and AzureDiagnostics settings; owner verifies actual destination mode/table names and table-level retention after first ingestion. Check deletion timing, inherited settings, no archive and no duplicate linked ingestion. No purge policy or immediate physical-erasure claim. Confirm only authorised IT/Super Admins can read detailed logs. Test email/mobile delivery with Central web and Central logs unavailable, and separately test Service Health, global origin metrics, East processing failure and intentional standby inactivity. One received email does not prove every rule/path/mobile channel.

References: [Front Door access scrubbing](https://learn.microsoft.com/azure/frontdoor/sensitive-data-protection), [WAF scrubbing](https://learn.microsoft.com/azure/web-application-firewall/afds/waf-sensitive-data-protection-configure-frontdoor), [profile ARM API](https://learn.microsoft.com/azure/templates/microsoft.cdn/2025-06-01/profiles), [WAF ARM API](https://learn.microsoft.com/azure/templates/microsoft.network/2025-03-01/frontdoorwebapplicationfirewallpolicies).

## Budget operational record

Preserve CA$283.31 funding; October 27 provisional CA$227.95 full-month estimate; CA$20 shared transfers/backups/additional diagnostics/cleanup allowance; CA$240 inclusive lifecycle closeout trigger and CA$43.31 uncertainty reserve; up to CA$100 personal contingency for unexpected costs only. Maximum 30 deployed days; credit expiry November 24, 2026; working submission November 20 and cleanup November 22, subject to required verification. Exact credit cutoff/timezone remains an owner check.

Owner reports existing subscription budget `Emerald-RSJM-Project-Budget`, CA$283.31, quarterly October 1–December 31, 2026; actual 35.29%, 61.76%, 79.41%; forecast 84.71%; direct email recipients; Action Group=None. REUSE it. Creation is disabled by default and guarded against any existing/unknown budget inventory. Template now matches these rounded percentages and quarterly period. Azure's quarterly forecast does not replace lifecycle forecasting of incurred/unreported costs, remaining work, applicable tax and cleanup.

Owner reports daily summary emails at 9 a.m. local time October 28–December 1 and a configured weekly summary. Preserve those dates; they do not extend deployment, credit or cleanup limits. Exact weekly day/time, recurrence, recipient list, timezone/DST handling, saved-view scope and end date require operational screenshots/receipts. Owner reports receiving one email; identify its schedule/alert type and separately test each configured notification. CA$15 is manual daily investigation and owner notification, not an automated daily alert. No custom Functions cost monitor is added.

Historical export remains unchanged: CA$122.89 total, CA$58.84 standby approximation, CA$181.73 combined, CA$20 allowance, CA$201.73 before illustrative tax, CA$26.22 illustrative tax, CA$227.95 provisional. Direct Front Door delivery has no separate diagnostic-export fee; ingestion/extra alert usage may add charges within the existing allowance and lifecycle forecast. Before provisioning, owner reconciles ordinary Front Door duration/usage and resolves East US zero-displayed-page quantity versus CA$0.424965 historical cost, and prices temporary restore tier/duration. Correction after focused public-source review: Standard custom WAF policy, custom rules and WAF-specific processing have no additional charge; the earlier contrary sentence confused Classic pricing with modern Standard. Ordinary Standard requests and traffic still incur charges. The historical included-custom-WAF assumption is correct for this tier. See [WAF_Pricing_Review.md](WAF_Pricing_Review.md). Restore targets may require S3 or greater; see [restore constraints](https://learn.microsoft.com/azure/azure-sql/database/recovery-using-backups). The East US historical line cannot establish quantity: the source export inputs must be checked by the owner. No current CAD quote or tax/credit eligibility is verified here.

## Release and next owner task

Use the restricted Central proof checklist in Azure_Runbook after reviewing identifier mappings and the SQL restore procedure. Keep public/support gates closed until scan, MI, database, extraction deletion, privacy, monitoring and cost prerequisites pass. Then test Canada East complete upload/scan/East US extraction/parse/match/results/ownership/cleanup and operator-controlled return. Preserve original expiry and support first closure throughout. Record the live demonstration, inspect the sanitized actual inventory and validate fresh recreation while resources still run. Package contains no application data, secrets or private operational evidence. Candidate packaging is not a finalized release or live recreation proof.

First owner subtask: with Implementation Guidance, capture the existing budget and daily/weekly schedule evidence and resolve actual identifier mappings. Then price/verify the restricted Central proof prerequisites before creating anything. Remaining conflicts are detailed-log masking for every requested field, critical log visibility under collection caps, subscription/region eligibility, exact deletion semantics, independent standby backup usability and temporary restore cost/tier. No local result clears those Azure release blockers.

Source SHA-256: proposal `b55d76b483b4a138a9b8fada462259bb5eb6591c2e1e9af7e17ebd539a3e8db2`; companion architecture PNG `c020a13e0244f7a1b5668214a4528e6a98879eafecd434609a14a7924ee751f9`. These are read-only source records.

## Local verification record

249 isolated tests passed with ResourceWarning treated as errors. This includes exact-file gating, ownership, scoring/salary, expiry/closure/deletion, extraction intent-before-submission, pending deletion on endpoint failure/404, uncertain-submission replay blocking, cleanup deadlines, restored expiry/post-restore-point closure review, recovery alert targeting, assets and recreation allowlists. Temporary-directory tests required a rerun outside the sandbox after access-denied errors; no account or live SQL was used. PowerShell AST syntax, generated ARM-to-generator JSON equality and git diff whitespace checks passed. ARM service validation/what-if, Linux native dependency execution and Azure integration remain owner checks. Browser layout remains unverified; a self-contained header preview was prepared. No source proposal/architecture edit, migration-history change, commit or push.

Changed content files:

- `README.md`
- `config/azure.env.example`
- `config/deployment-controls.json`
- `config/recreation-inputs.example.json`
- `docs/Azure_Runbook.md`
- `docs/Branding_Assets.md`
- `docs/Database_Redundancy.md`
- `docs/Final6_Alignment.md`
- `docs/Fresh_Recreation.md`
- `docs/Implementation_Plan.md`
- `docs/Owner_Proof_Closeout_and_Recording.md`
- `docs/Production_UI.md`
- `docs/SQL_Restore.md`
- `emerald/azure_adapters.py`
- `emerald/repository.py`
- `emerald/service.py`
- `host.json`
- `infra/budgets.json`
- `infra/build_templates.py`
- `infra/extraction-standby.json`
- `infra/frontdoor-diagnostics.json`
- `infra/global.json`
- `infra/monitoring.json`
- `infra/regional.json`
- `scripts/deploy.ps1`
- `scripts/export_inventory.py`
- `scripts/maintenance.py`
- `scripts/publish.ps1`
- `scripts/recovery.py`
- `scripts/recreation.py`
- `scripts/restore_review.py`
- `scripts/teardown.ps1`
- `static/emerald-rsjm-script.webp`
- `static/style.css`
- `templates/_footer.html`
- `templates/_header.html`
- `templates/about.html`
- `templates/base.html`
- `templates/index.html`
- `templates/privacy.html`
- `tests/test_backend.py`
- `tests/test_bounded_extraction.py`
- `tests/test_branding.py`
- `tests/test_final6.py`
- `tests/test_job_relevance.py`
- `tests/test_offline_corrections.py`
- `tests/test_owner_readiness.py`
- `tests/test_pages.py`

## Focused documentation and UI follow-up

Owner-led implementation remains paused. Azure_Runbook.md now directly states the complete Final6 resource/schema/migration/backup baseline and separates historical preparation records. Existing budget creation remains disabled; the owner-created budget and daily/weekly summaries are preserved without a custom daily monitor. WAF_Pricing_Review.md corrects the earlier pricing error and is required reading for Implementation Guidance alongside SQL_Restore.md. The UI follow-up changes only header presentation and the campus composite; application/operational behavior is not repeated or redesigned.


Focused follow-up validation: 13 relevant page/presentation/branding checks passed; the full application suite was not repeated. Runbook baseline/naming/history checks, local documentation links, unchanged budget-creation default, 1600x640/600x240 image dimensions and in-memory recreation inclusion checks passed. Header navigation text contrast is 8.93:1 normally, 8.55:1 on hover/focus and 8.06:1 active; dark focus outline contrast is at least 7.08:1 against checked surfaces. Brand bitmap colors were not changed. Desktop/mobile preview HTML files are in `.artifacts/UI-*-preview.html`. Computer Use remained stopped after the owner's resume message, so no browser screenshot, crop or interaction pass is claimed. Actual image-generation output was inspected directly.

This follow-up changes Azure_Runbook.md, Database_Corrections.md, Final6_Alignment.md, WAF_Pricing_Review.md, Branding_Assets.md, Homepage_Image.md, static/style.css, the two new graduates-george-brown WebPs, templates/_graduate_banner.html, recreation allowlist and the caption expectation in test_production_ui.py. Earlier pending application, template/configuration, SQL and operational changes are preserved; none were reimplemented. Final proposal/architecture sources and completed portal settings are unchanged. The new local candidate must replace the older candidate for this source state; it is not a finalized release or evidence of live recreation.
