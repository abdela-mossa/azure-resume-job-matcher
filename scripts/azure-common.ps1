Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Assert-Approval([string]$Path, [string]$Operation) {
    if (-not $Path) { throw 'An explicit approval/evidence file is required for execution.' }
    $record = Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json
    if ($record.operation -ne $Operation -or $record.approved -ne $true) { throw 'Approval does not cover this operation.' }
    if ($record.currency -notin @('CAD','USD')) { throw 'Confirm the subscription billing currency.' }
    if ([decimal]$record.predictedLifecycleCost -ge 180) { throw 'Begin teardown at the $180 forecast threshold; do not add spending.' }
    if ([decimal]$record.totalBudget -ne 200 -or [int]$record.maximumDeployedDays -ne 30) { throw 'Final budget/day limits must remain unchanged.' }
    $started = [DateTimeOffset]::Parse($record.lifecycleStartedUtc)
    if ($started -gt [DateTimeOffset]::UtcNow -or [DateTimeOffset]::UtcNow -ge $started.AddDays(30)) { throw 'Outside the approved lifecycle.' }
    if ([DateTimeOffset]::Parse($record.approvalExpiresUtc) -le [DateTimeOffset]::UtcNow) { throw 'Approval has expired.' }
    if ($record.prerequisitesVerified -ne $true) { throw 'The documented prerequisites must be evidenced first.' }
    return $record
}

function Invoke-Azure([string[]]$Arguments) {
    & az @Arguments
    if ($LASTEXITCODE -ne 0) { throw 'Azure CLI operation failed. Gates remain closed; investigate without printing secrets.' }
}
