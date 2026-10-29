# Prepared only. No Azure calls unless -Execute and a matching approval file are supplied.
param(
    [ValidateSet('Operations','Global','Primary','Standby','Failover','Monitoring','Budget','ScanSubscription','AttachmentAccess','OriginAlert','ExtractionStandby','FrontDoorDiagnostics')][string]$Stage = 'Primary',
    [ValidateSet('canadacentral','canadaeast')][string]$Region='canadacentral',
    [string]$ParametersFile, [string]$SubscriptionId, [string]$ApprovalFile,
    [switch]$Execute
)
. "$PSScriptRoot/azure-common.ps1"
$root = Split-Path -Parent $PSScriptRoot
$template = switch ($Stage) {
    'ExtractionStandby' { 'extraction-standby.json' } 'FrontDoorDiagnostics' { 'frontdoor-diagnostics.json' }
    'Operations' { 'operations.json' } 'Global' { 'global.json' } 'Primary' { 'regional.json' } 'Standby' { 'regional.json' }
    'ScanSubscription' { 'scan-subscription.json' } 'AttachmentAccess' { 'attachment-access.json' } 'OriginAlert' { 'origin-alert.json' } 'Failover' { 'failover.json' } 'Monitoring' { 'monitoring.json' } 'Budget' { 'budgets.json' }
}
if($Stage -eq 'Primary') { $Region='canadacentral' }
if($Stage -eq 'Standby') { $Region='canadaeast' }
$group = switch ($Stage) {
    {$_ -in @('Operations','Global','OriginAlert','FrontDoorDiagnostics')} { 'rg-emerald-rsjm-global' }
    'ExtractionStandby' { 'rg-emerald-rsjm-eastus' }
    'Standby' { 'rg-emerald-rsjm-canadaeast' }
    default { 'rg-emerald-rsjm-'+$Region }
}
if (-not $Execute) {
    Write-Output "PREPARATION ONLY: $Stage uses infra/$template. No Azure commands executed."
    Write-Output 'Review parameter values, run an approved validate/what-if, then create resources with all serving/worker/support gates closed.'
    return
}
$approval = Assert-Approval $ApprovalFile "deploy-$Stage"
if ($approval.phase -eq 'PrimaryProof' -and $Stage -notin @('Operations','Primary','Monitoring','Budget','ScanSubscription')) { throw 'Restricted primary proof does not authorize standby, failover, public Front Door or support-access deployment.' }
if ($approval.subscriptionId -ne $SubscriptionId) { throw 'Subscription does not match approval.' }
if (-not (Test-Path -LiteralPath $ParametersFile -PathType Leaf)) { throw 'Reviewed parameter file required.' }
if ((Get-FileHash -LiteralPath $ParametersFile -Algorithm SHA256).Hash -ne $approval.parametersSha256) { throw 'Parameter file differs from the approved review.' }
$parameters = Get-Content -LiteralPath $ParametersFile -Raw | ConvertFrom-Json
if ($Stage -in @('Primary','Standby')) {
    if($parameters.parameters.prefix.value -notmatch '^[a-z0-9]{3,12}$') { throw 'Prefix must use 3-12 lowercase letters/digits.' }
    $region = if ($Stage -eq 'Primary') { 'canadacentral' } else { 'canadaeast' }
    $code=if($Stage -eq 'Primary'){'cc'}else{'ce'}
    if($parameters.parameters.code.value -ne $code) { throw 'Regional resource-name code differs from stage.' }
    if($Stage -eq 'Standby' -and -not $parameters.parameters.primaryDatabaseId.value) { throw 'Standby must reference the primary database; do not create an unrelated database.' }
    if ($parameters.parameters.region.value -ne $region) { throw 'Region does not match deployment stage.' }
    if ($Stage -eq 'Standby' -and $parameters.parameters.standbyReadEndpoint.value -notmatch '^https://[a-z0-9-]+\.cognitiveservices\.azure\.com/?$') { throw 'Verified East US custom endpoint required.' }
    if ($parameters.parameters.readAvailabilityVerified.value -ne $true) { throw 'Read model/API/SKU availability must be verified in the selected region.' }
}
if ($Stage -eq 'Budget') {
    if ($approval.budgetAction -eq 'Reuse') { Write-Output 'Retain the owner-created portal budget; no Azure budget operation performed. Owner verifies its currency, period and approved alerts.'; return }
    if ($approval.budgetAction -ne 'Create' -or $approval.existingBudgetsReviewed -ne $true -or $parameters.parameters.ownerRequestsBudgetCreation.value -ne $true) { throw 'Explicit budget creation and existing-budget review required; prefer reusing the portal budget.' }
}
Invoke-Azure @('account','set','--subscription',$SubscriptionId)
Assert-OwnerSession $approval
if ($Stage -eq 'Budget') {
    $inventory=& az rest --method get --url ("/subscriptions/$SubscriptionId/providers/Microsoft.Consumption/budgets?api-version=2023-05-01") --output json
    if($LASTEXITCODE -ne 0) { throw 'Budget inventory failed; do not create a duplicate.' }
    $existing=$inventory | ConvertFrom-Json
    if($existing.PSObject.Properties.Name -contains 'nextLink' -and $existing.nextLink) { throw 'Incomplete budget inventory; owner review required.' }
    if($existing.PSObject.Properties.Name -notcontains 'value' -or @($existing.value).Count -ne 0) { throw 'Existing/unknown subscription budgets: retain and review the portal budget; no new budget created.' }
    $argsBase=@('deployment','sub')
    $scope=@('--location','canadacentral')
} else {
    Invoke-Azure @('group','create','--name',$group,'--location',$(if($Stage -eq 'ExtractionStandby'){'eastus'}elseif($Stage -eq 'Standby'){'canadaeast'}else{'canadacentral'}),'--tags','company=Emerald RSJM','workload=resume-job-matcher','--output','none')
    $argsBase=@('deployment','group'); $scope=@('--resource-group',$group)
}
$files=@('--template-file',(Join-Path $root "infra/$template"),'--parameters',"@$ParametersFile")
Invoke-Azure ($argsBase + @('validate') + $scope + $files + @('--output','none'))
Invoke-Azure ($argsBase + @('what-if') + $scope + $files)
# Authorization covers this reviewed stage; do not open gates or populate application records.
Invoke-Azure ($argsBase + @('create') + $scope + $files + @('--output','none'))
Write-Output 'Resources prepared with gates closed. Configure identities, SQL migrations, Key Vault secrets and packages through the separate runbook before activation.'
