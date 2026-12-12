# Deploy your own Azure environment

**Azure subscription required.** This is a dependency-ordered new-installation guide, not permission to change the original live project. Templates compile locally; new-subscription deployment, regional availability, identity/network access and provider behavior require live verification. No service is added for one-click failover.

Use Azure Portal for interactive identity, permissions and external integration steps. Bash examples use Azure Cloud Shell with Azure CLI/Bicep. Keep one private installation record: actual names, object IDs, chosen boundary times, package hashes, added firewall rules and results. Never save secrets in Git. An unavailable SKU/region is a stop for an explicit design choice, not permission to create different services automatically.

## Before you begin

This is the project's single deployment guide. There is no offline or local website deployment option.

You need an Azure subscription, an Entra tenant with permission to create the identities and groups below, Git, Python 3.13 for packaging and workbook tools, Docker with Linux containers for deployment builds, and SSMS on Windows for the SQL worksheets. Use Azure Cloud Shell Bash for `az` commands; it supplies Azure CLI and Bicep. External Boards and mailbox setup is described in the numbered steps below.

Get the reviewed source on your computer and upload the same checkout to Cloud Shell when running its commands:

```powershell
git clone --branch review/reproducible-project-20261211 https://github.com/abdela-mossa/azure-resume-job-matcher.git
cd azure-resume-job-matcher
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements-dev.txt
```

Success: the repository folders and packaging tools are available. After the reviewed branch is merged, clone the default branch instead. This prepares deployment tools; it does not start a website. Optional [automated verification](testing.md) uses synthetic fixtures and does not replace Azure acceptance.

## 1. Names, subscription and administrators

1. Create four Entra security groups for Super, IT, Database and Helpdesk administrators. Assign individual accounts and enforce the tenant's MFA policy. Database Admins will administer SQL; Helpdesk will use only Boards/viewer/mailbox. Record the tenant and group object IDs privately.
2. Choose a globally unique lowercase **alphanumeric** prefix, 3–16 characters. It determines storage names, so do not use hyphens. Determine the current operator public IPv4 from your actual route; do not reuse an old Cloud Shell IP.
3. In Cloud Shell select the intended subscription and set only your new names:

```bash
set -euo pipefail
az account set --subscription 'YOUR-SUBSCRIPTION-ID'
PREFIX='youruniqueprefix'
OPERATOR_IP='YOUR-CURRENT-PUBLIC-IP'
RG_WCUS="${PREFIX}-wcus"
RG_WUS2="${PREFIX}-wus2"
RG_GLOBAL="${PREFIX}-global"
az group create -n "$RG_WCUS" -l westcentralus -o none
az group create -n "$RG_WUS2" -l westus2 -o none
az group create -n "$RG_GLOBAL" -l westcentralus -o none
az bicep build --file infrastructure/regional.bicep
az bicep build --file infrastructure/sql.bicep
az bicep build --file infrastructure/global.bicep
az bicep build --file infrastructure/monitoring.bicep
```

Success: templates compile; only your groups exist. Review each `what-if` before its `create`. The rest of this guide assumes an authorized new environment, not the owner's production account.

## 2. Regional foundations — both apps stay closed

```bash
for SPEC in 'westcentralus wcus' 'westus2 wus2'; do
  read -r REGION SUFFIX <<< "$SPEC"
  RG="${PREFIX}-${SUFFIX}"
  az deployment group what-if -g "$RG" -f infrastructure/regional.bicep \
    -p prefix="$PREFIX" suffix="$SUFFIX" location="$REGION" operatorIp="$OPERATOR_IP"
  # After reviewing that region's exact changes:
  az deployment group create -g "$RG" -n regional -f infrastructure/regional.bicep \
    -p prefix="$PREFIX" suffix="$SUFFIX" location="$REGION" operatorIp="$OPERATOR_IP" -o none
done
```

Each region creates one Dedicated Linux plan, Web/Function Apps with managed identities, VNet/integration subnet/NSG, separate application/host Storage, four private application containers, main/poison queues, Key Vault and S0 Document Intelligence. Public access to data services defaults Deny; the specified operator route and app subnet are allowed. All eight triggers and business gates remain disabled. Always On is enabled. No keys are embedded.

Portal > each deployment > Outputs: record Web/Functions names/principals, application/host storage, subnet, vault and Read name. On **each application storage account, Key Vault and Read resource**, allow the *partner region's app subnet* as needed for original-region custody; use the existing service-endpoint network rules, not Allow all networks. The template initially includes only its local subnet. Confirm both regions' configured routes before cross-origin operation.

## 3. SQL primary, secondary and schema

Fill the Database Admin group and actual subnet IDs from step 2:

```bash
DB_GROUP_NAME='YOUR-DATABASE-ADMIN-GROUP'
DB_GROUP_ID='YOUR-GROUP-OBJECT-ID'
WCUS_SUBNET='YOUR-WCUS-SUBNET-RESOURCE-ID'
WUS2_SUBNET='YOUR-WUS2-SUBNET-RESOURCE-ID'
az deployment group what-if -g "$RG_WCUS" -f infrastructure/sql.bicep \
  -p prefix="$PREFIX" adminGroupName="$DB_GROUP_NAME" adminGroupObjectId="$DB_GROUP_ID" \
     operatorIp="$OPERATOR_IP" wcusSubnetId="$WCUS_SUBNET" wus2SubnetId="$WUS2_SUBNET"
az deployment group create -g "$RG_WCUS" -n sql -f infrastructure/sql.bicep \
  -p prefix="$PREFIX" adminGroupName="$DB_GROUP_NAME" adminGroupObjectId="$DB_GROUP_ID" \
     operatorIp="$OPERATOR_IP" wcusSubnetId="$WCUS_SUBNET" wus2SubnetId="$WUS2_SUBNET" -o none
```

Expected: two Entra-only logical servers, WCUS S0 writable database, WUS2 replica, manual failover group, seven-day PITR/Geo backup intent and operator/app subnet rules. In Portal > each SQL server > Networking > Connectivity select **Proxy**. Verify SQL roles and synchronization; NULL lag is not zero-lag proof. The listener is `${PREFIX}-sql-fg.database.windows.net`.

Follow the [Database Admin guide](guides/database-admin-guide.md) to install versions 1–17, configure the two storage origins/immutable boundary and map the four app identities. Azure SQL normally enables RCSI; verify it before installation. Import the synthetic workbook or your rights-cleared catalogue through the guarded SSMS workflow. Expected: preserved source facts, only intended active jobs and usable scoring fields. Do not import the original private catalogue or replay old repairs.

## 4. Managed identity service permissions

Portal > exact target resource/container/queue > **Access control (IAM) > Add role assignment > Managed identity**. Select the exact regional app. Repeat only at the necessary scopes; verify actual principal, role, scope and inherited permissions.

| Identity | Resource scope | Required capability |
|---|---|---|
| Web | Own support/resume quarantine containers | Storage Blob Data Contributor for upload/exact read/failed-intake rollback |
| Web | Released containers it must serve | Storage Blob Data Reader, exact-object Clean condition below |
| Functions | Application quarantine/released/ops-locks containers, both origins where custody requires | Blob Data Contributor; release tagging needs explicit tags/write action |
| Functions | Main processing queue | Queue Data Reader, Message Processor and Message Sender |
| Functions | Poison queue | Queue Data Contributor for required host poison handling |
| Functions | Own separate host storage | Blob Data Owner and Queue Data Contributor; Table Data Contributor if required by the selected host extensions |
| Functions | Both Read resources for extraction/original-result lifecycle | Cognitive Services User |
| Web/Functions | Their regional Key Vault | Key Vault Secrets User for configured signing secret |

For tags/write create a custom role with sole DataAction `Microsoft.Storage/storageAccounts/blobServices/containers/blobs/tags/write`, empty other action arrays, assignable project-RG scope; assign only at the released container. Do not grant subscription Owner to resolve data-plane access.

Reader condition version **2.0**, on each exact released container assignment:

```text
(
 !(ActionMatches{'Microsoft.Storage/storageAccounts/blobServices/containers/blobs/read'})
 OR
 (
  !(SubOperationMatches{'Blob.List'})
  AND @Resource[Microsoft.Storage/storageAccounts/blobServices/containers/blobs/tags:EmeraldRelease<$key_case_sensitive$>] StringEquals 'Clean'
 )
)
```

Staff use the Web viewer, not a direct Blob client; no staff listing/key/SAS is needed. Check the saved full condition and absence of broader overlapping staff grants. The Web still performs SQL/scan/lifecycle checks; the tag alone does not authorize a case.

Create the **same strong signing secret** in both regional Key Vaults through an authorized route, then use Key Vault references for `EMERALD_SECRET`. Do not print/export the value. Expected: app reference resolution succeeds after identity/network grants. Never substitute a short example secret.

## 5. Defender and exact-event delivery

On each **application** storage account > Defender for Cloud > Defender for Storage: enable on-upload malware scanning, review its cap/cost controls and choose the regional event delivery configuration. Create the associated Event Grid system topic/subscription if the Defender flow requires it. Record the actual topic resource ID; do not guess a name.

Prepare the Defender/topic configuration now. If the Function is not indexed yet, save the subscription parameters and complete its endpoint immediately after step 9 indexes the disabled callback, before step 10 activation. Do not open intake or fabricate an event to work around this dependency.

Event Grid subscription > endpoint type **Azure Function** > that region's `malware_scan_result`. Include event type `Microsoft.Security.MalwareScanningResult`. Advanced filters must include the three original URI prefixes for `resume-quarantine/`, `support-quarantine/` and `support-released/` using the malware result's Blob URI field (`data.blobUri`); preserve all three. Scope it to the correct storage resource/topic. Do not replace the scan trigger with an anonymous HTTP endpoint.

Set `EMERALD_SCAN_TOPIC` to the actual resource ID accepted by the event envelope. Keep the callback disabled until its indexed package/settings are verified. During normal activation verify actual authenticated event delivery and independent scans; a setting or subscription's existence is not a Clean receipt.

## 6. Private Azure Boards and delegated mailbox

1. In your own Entra-connected Azure DevOps organization create a private **Emerald RSJM Support** project. For Basic's locked inherited layout, create a Basic-derived process, assign it only to this project and add Issue field **Support Reference**, reference `Custom.SupportReference`, string, writable/queryable with Equals support.
2. Create area `Emerald RSJM Support\\Helpdesk`. Keep To Do / Doing / Done mapping in `config/support-policy.json`. Do not invent a Resolved state or let it bypass closure checks.
3. Explicitly onboard the **existing** two regional Function managed identities to the organization/project. A missing project search result is not permission Deny. Assign an access level supporting the required APIs, then effective View project information and Helpdesk-area View/Edit/revision/query rights. Retention needs the reviewed permanent-deletion capability within this otherwise isolated project. Azure RBAC does not supply Boards access. Verify licensing/actual rights; do not assume paying or Project Administrators is necessary.
4. Give the Helpdesk group its scoped staff access. Use individual delegated accounts for the support Gmail mailbox; configure delegation through that mailbox's approved Settings > Accounts delegation flow. Human replies remain human actions, not a new mail service or hardcoded password.
5. Database Admins record actual reply/mail-deletion evidence through guarded procedures; normal app users cannot write those protected fields. Enable staff sync only after marker/state/history validation is ready. Do not fabricate evidence to close a case.

Expected: exact-reference WIQL can identify one authoritative Issue; there is no broad project/admin permission workaround. A live verification case belongs to the new environment's acceptance, not the original project.

## 7. Edge, tenant-only viewer and origin restrictions

```bash
WCUS_HOST='ACTUAL-WCUS-WEB-HOST.azurewebsites.net'
WUS2_HOST='ACTUAL-WUS2-WEB-HOST.azurewebsites.net'
az deployment group what-if -g "$RG_GLOBAL" -f infrastructure/global.bicep \
  -p prefix="$PREFIX" wcusHost="$WCUS_HOST" wus2Host="$WUS2_HOST"
az deployment group create -g "$RG_GLOBAL" -n edge -f infrastructure/global.bicep \
  -p prefix="$PREFIX" wcusHost="$WCUS_HOST" wus2Host="$WUS2_HOST" -o none
```

Expected: Standard Front Door, endpoint, origin group, WCUS preferred/WUS2 disabled, HTTPS HEAD `/health/ready` every 30 seconds, three successful samples in four, a custom-rate WAF/security association and **disabled public route**. Standard supports custom rules, not Premium managed rules.

On both Web Apps > Networking > Access restrictions: allow service tag **AzureFrontDoor.Backend**, with HTTP header **X-Azure-FDID** equal to this profile's Front Door ID, then main default Deny. Keep SCM separate/default Deny and your narrow operator exception; do not make SCM inherit the public route. Remove temporary access at closeout.

Entra > App registrations > create single-tenant staff viewer/API registration. Expose delegated scope `Attachment.Read` under `api://CLIENT-ID`; register **SPA** redirect `https://PUBLIC-HOST/staff/attachment-callback`, use authorization code/PKCE without a browser client secret, grant appropriate tenant consent, and emit security-group claims. Restrict staff assignment to the intended Helpdesk group. Use actual tenant/client/group IDs and public origin in the matching settings. Token overage/missing membership remains refused; do not fall back to email equality. In the registration Manifest set `api.requestedAccessTokenVersion` to `2` and `groupMembershipClaims` to `SecurityGroup`, preserving the existing manifest structure; the API explicitly requires v2 access tokens and the configured group object ID. Authorize/consent the SPA client for the exposed Attachment.Read scope. See [Microsoft app-manifest guidance](https://learn.microsoft.com/en-us/entra/identity-platform/reference-microsoft-graph-app-manifest).

## 8. Permanent configuration while closed

Copy `config/azure-settings.example.json` to an ignored private file per app. Fill actual values from the steps above; use `az webapp config appsettings set -g GROUP -n APP --settings @PRIVATE-FILE -o none` only on your new app. Functions accepts the same appsettings command. Use per-region Blob/Queue/Read and the shared writable SQL listener.

Supply `EMERALD_REGIONAL_BLOB_ENDPOINTS` as a JSON object with both distinct actual origins. Supply both Read endpoints. Fresh installations explicitly set `EMERALD_CLOSED_RECEIPT_UPLOADS={}`; never substitute that for an existing environment's preserved mapping. Capture UTC boundaries once before first cases and persist them in SQL/config; do not reset them on redeploy. `EMERALD_CLIENT_ID` stays empty for system identity.

Keep every business gate/readiness assertion false and all triggers disabled until proven. Set `EMERALD_POLICY_FILE` only after the deployed file is verified. Functions also needs `ProcessingQueue__queueServiceUri` aligned with its sender and own separate identity-based host-storage settings. Keep immutable containers/queue names consistent with the profile.

## 9. Build Linux packages and stage Web, then Functions

On a Linux x86_64 machine with Docker (or Docker Desktop Linux containers), from repository root:

```bash
docker build --platform linux/amd64 -f infrastructure/Dockerfile.build -t emerald-rsjm-build .
docker run --rm --platform linux/amd64 -v "$PWD:/src" -w /src emerald-rsjm-build python tools/linux_package.py
```

Expect `LINUX_IMPORT_PROOF_PASS`, compatible dependencies/ODBC 18 and `dist/web-app-linux.zip` / `dist/azure-functions-linux.zip` with manifests. The build has no SQL/business call. The container build itself requires internet to approved package feeds. Do not substitute a Windows site-packages directory.

Upload only those ZIPs/manifests to your authorized deployment session. Both apps use `SCM_DO_BUILD_DURING_DEPLOYMENT=false`, `ENABLE_ORYX_BUILD=false`. Web startup loads the bundled dependencies; the Bicep default command specifies their path. Azure's Python runtime must provide ODBC 18 too—build-host presence alone does not prove target availability.

```bash
az webapp deploy -g "$RG_WCUS" -n "${PREFIX}-wcus-web" \
  --src-path dist/web-app-linux.zip --type zip -o none
# Verify exact deployment completion, installed manifest and closed imports FIRST.
az functionapp deployment source config-zip -g "$RG_WCUS" -n "${PREFIX}-wcus-functions" \
  --src dist/azure-functions-linux.zip --build-remote false -o none
```

Check installed CLI help before execution; `config-zip` may configure deployment logging, so capture/reconcile logging settings. Do not retry an uncertain upload. Verify Web before Functions, then stage the same candidates into the closed standby with its own regional settings/host storage. No runtime tests against owner resources are authorized here.

SSH source proof, supplying the exact matching manifest through the authorized scratch route:

```bash
python3 verify_installed.py --root /home/site/wwwroot --manifest web-app-linux-manifest.json
# In Functions use azure-functions-linux-manifest.json, not the Web manifest.
```

Expected: all manifest entries match. Remove owned diagnostic scratch afterward. If a Web build uses a different actual worker root, identify it rather than assuming SCM cwd is the worker root.

## 10. Monitoring, budgets and controlled activation

Deploy `infrastructure/monitoring.bicep` in your WUS2 group with prefix, private notificationEmail and actual WCUS Web/Functions resource IDs. It creates two regional workspaces, one shared WUS2 Application Insights resource, action group and starter metric rules. Review `what-if` first. Set the Application Insights connection string on all intended apps from Portal; do not commit it. Retain distinct regional scopes and add WUS2 app alert scopes for standby observation as appropriate.

Portal > each Web App > Application Insights: enable integration with the existing shared resource and review the Python autoinstrumentation compatibility before activation; do not assume assigning a connection string alone instruments Flask. Functions host telemetry uses its configured connection string. Keep business gates closed during configuration restarts.

Portal > Application Insights > Logs: run `docs/monitoring.kql`. It returns numeric names/aggregates without content. Portal > Monitor > Alerts > Create alert rule: choose that Insights scope, a Custom log search for positive failure metrics, the reviewed evaluation/window/threshold, and the shared action group. Create a separate maximum queue-delay rule at your documented operating threshold; do not confuse it with scan/expiry deadlines or change those deadlines. Add approved mobile-app receivers. Configure Service Health for App Service/SQL/Storage in both regions. Set subscription budgets/actual and forecast alerts using your own funding/duration. Verify scope, enabled state and notification delivery; budgets do not stop costs. Starter metric rules alone are not complete operational acceptance.

Use [verification](deployment-verification.md). With successful dependency/source/identity/scan checks, run the guarded ownership worksheet for WCUS only. Enable primary backend/serving/workers, résumé intake, support/live Contact, attachment/viewer gates and lifecycle readiness only as each prerequisite is established. Normal dispatch is `resume-and-active-support`; clear any single-request selector. Keep original boundaries unchanged. Enable six normal Functions; keep poison/standby observation disabled. Keep WUS2 workers false/stopped. Enable the public route only after WCUS readiness is 200.

Verify normal synthetic webpage flows, saved SQL/Boards outcomes and authorization. On failure close affected intake/workers, preserve evidence and investigate the exact failing boundary; do not bypass scan/lease/retention guards. On success leave the authorized primary services operational and remove only temporary operator/SCM rules no longer needed. Review [operations/teardown](operations-and-teardown.md).

## Microsoft references

- [Python Functions build options](https://learn.microsoft.com/en-us/azure/azure-functions/python-build-options)
- [Python App Service configuration](https://learn.microsoft.com/en-us/azure/app-service/containers/how-to-configure-python)
- [Managed identities in Azure DevOps](https://learn.microsoft.com/en-us/azure/devops/integrate/get-started/authentication/service-principal-managed-identity?view=azure-devops)
- [Front Door WAF](https://learn.microsoft.com/en-us/azure/web-application-firewall/afds/afds-overview)
- [SQL failover groups](https://learn.microsoft.com/en-us/azure/azure-sql/database/failover-group-sql-db?view=azuresql)
