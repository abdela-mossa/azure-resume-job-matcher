param([ValidateSet('Web','Functions')][string]$Target='Web',[string]$Region='canadacentral',
      [string]$AppName,[string]$Package,[string]$SubscriptionId,[string]$ApprovalFile,[switch]$Execute)
. "$PSScriptRoot/azure-common.ps1"
if(-not $Execute) { Write-Output "PREPARATION ONLY: publish reviewed $Target zip to an existing regional app with gates closed. No Azure commands executed."; return }
if($Region -notin @('canadacentral','canadaeast')) { throw 'Only the Final Canadian regions are permitted.' }
$approval=Assert-Approval $ApprovalFile "publish-$Target"
if($approval.phase -eq 'PrimaryProof' -and $Region -ne 'canadacentral') { throw 'Restricted primary proof permits only Canada Central publication.' }
if($approval.subscriptionId -ne $SubscriptionId -or $approval.appName -ne $AppName -or $approval.region -ne $Region) { throw 'Target differs from approval.' }
if((Get-FileHash -LiteralPath $Package -Algorithm SHA256).Hash -ne $approval.packageSha256) { throw 'Package differs from the reviewed artifact.' }
Invoke-Azure @('account','set','--subscription',$SubscriptionId)
Assert-OwnerSession $approval
$group='rg-emerald-resume-job-matcher-'+$Region
$kind=if($Target -eq 'Web'){'webapp'}else{'functionapp'}
$settings=& az $kind config appsettings list -g $group -n $AppName --output json
if($LASTEXITCODE -ne 0) { throw 'Could not verify closed gates.' }
$values=@{}; foreach($setting in ($settings | ConvertFrom-Json)) { $values[$setting.name]=$setting.value }
if($values['EMERALD_SERVING_ENABLED'] -ne 'false' -or $values['EMERALD_WORKERS_ENABLED'] -ne 'false') { throw 'Both gates must be closed before publication.' }
# Do not write retrieved settings/secrets to output, a file or a CLI argument.
$settings=$null; $values=$null
if($Target -eq 'Web') {
    Invoke-Azure @('webapp','deploy','-g',$group,'-n',$AppName,'--src-path',$Package,'--type','zip','--output','none')
} else {
    Invoke-Azure @('functionapp','deployment','source','config-zip','-g',$group,'-n',$AppName,'--src',$Package,'--build-remote','true','--output','none')
}
Write-Output 'Package deployed with gates closed. Verify build logs privately, ODBC/native dependencies, trigger indexing and permissions before any activation.'
