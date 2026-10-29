param([string]$SubscriptionId,[string]$ApprovalFile,[switch]$Execute)
. "$PSScriptRoot/azure-common.ps1"
$groups=@('rg-emerald-rsjm-canadacentral','rg-emerald-rsjm-canadaeast','rg-emerald-rsjm-eastus','rg-emerald-rsjm-global')
if(-not $Execute) { Write-Output ('PREPARATION ONLY: authorized teardown would remove '+($groups -join ', ')); return }
# Teardown must remain possible at/after the budget/day limit; use its own scoped approval.
$approval=Get-Content -LiteralPath $ApprovalFile -Raw | ConvertFrom-Json
if($approval.operation -ne 'teardown' -or $approval.approved -ne $true -or $approval.subscriptionId -ne $SubscriptionId -or $approval.evidenceExported -ne $true) { throw 'Explicit teardown approval and exported evidence required.' }
if ($approval.extractionCleanupVerified -ne $true) { throw 'Both extraction endpoints and both account journals must be reconciled before teardown.' }
if ($approval.supportCleanupVerified -ne $true -or $approval.pendingExternalDeletionCount -ne 0 -or $approval.backupAndSoftDeleteResponsibilitiesRecorded -ne $true) { throw 'Complete and evidence support/attachment/Boards/Gmail cleanup before destructive teardown; unresolved deletion needs operator escalation.' }
Invoke-Azure @('account','set','--subscription',$SubscriptionId)
Assert-OwnerSession $approval
foreach($group in $groups) {
    $exists=& az group exists --name $group --output tsv
    if($LASTEXITCODE -ne 0) { throw 'Could not establish group existence; no deletion assumed.' }
    if($exists -eq 'false') { continue }
    if($exists -ne 'true') { throw 'Unrecognized group-existence response.' }
    $resources=& az resource list --resource-group $group --query '[].{id:id,tags:tags}' --output json
    if($LASTEXITCODE -ne 0) { throw 'Resource inventory failed; no deletion attempted for this group.' }
    foreach($item in ($resources | ConvertFrom-Json)) {
        if($item.id -notin $approval.approvedResourceIds) { throw 'Unrecognized resource found; review scope before deletion.' }
    }
    $locks=& az lock list --resource-group $group --output json
    if($LASTEXITCODE -ne 0) { throw 'Lock inventory failed.' }
    foreach($lock in ($locks | ConvertFrom-Json)) {
        if($lock.name -ne 'emerald-sql-protection') { throw 'Unapproved lock found; stop for review.' }
        Invoke-Azure @('lock','delete','--ids',$lock.id,'--output','none')
    }
    Invoke-Azure @('group','delete','--name',$group,'--yes','--output','none')
}
Write-Output 'Verify group deletion and residual costs/retention. Boards cases, delegated Gmail/Trash, subscription budgets and Entra assignments require separately scoped cleanup; never delete the tenant or shared Boards organization.'
