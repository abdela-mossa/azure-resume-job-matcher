Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

function Assert-Approval([string]$Path, [string]$Operation) {
    if (-not $Path) { throw 'An explicit approval/evidence file is required for execution.' }
    $record = Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json
    if ($record.operation -ne $Operation -or $record.approved -ne $true) { throw 'Approval does not cover this operation.' }
    if ($record.operator -ne 'Abdela') { throw 'Current owner-operated deployment stages require Abdela.' }
    if ($record.currency -ne 'CAD' -or [decimal]$record.totalBudget -ne [decimal]'283.31' -or [int]$record.maximumDeployedDays -ne 30) { throw 'Use the approved CA$283.31 working ceiling and 30-day maximum; contingency is not planned funding.' }
    if ($record.costControlsAgreed -ne $true -or $record.creditExpiryVerified -ne $true -or $record.billingCurrencyVerified -ne $true -or $record.currentCreditValueVerified -ne $true -or $record.forecastIncludesTaxAndCleanup -ne $true) { throw 'Owner agreement, actual credit-expiry evidence and complete lifecycle forecast are required.' }
    foreach ($instant in @($record.lifecycleStartedUtc,$record.lifecycleCompletionUtc,$record.creditStopUtc,$record.approvalExpiresUtc)) {
        if ($instant -notmatch '(Z|[+-]\d\d:\d\d)$') { throw 'Lifecycle, cutoff and approval instants require an explicit UTC offset.' }
    }
    $trigger = [decimal]$record.forecastTeardownCad
    if ($trigger -ne [decimal]'240') { throw 'Approved inclusive lifecycle closeout trigger is CA$240.' }
    if ([decimal]$record.predictedLifecycleCost -lt 0 -or [decimal]$record.predictedLifecycleCost -ge $trigger) { throw 'Notify the owner and begin controlled closeout; do not rely on contingency.' }
    $started = [DateTimeOffset]::Parse($record.lifecycleStartedUtc)
    $creditStop = [DateTimeOffset]::Parse($record.creditStopUtc)
    $completion = [DateTimeOffset]::Parse($record.lifecycleCompletionUtc)
    $budgetNow = [DateTimeOffset]::UtcNow
    # Conservative latest boundary until the owner verifies the precise expiry instant.
    if ($creditStop -gt [DateTimeOffset]'2026-11-24T00:00:00Z' -or $budgetNow -ge $creditStop) { throw 'Credit cutoff reached or outside the conservative expiry boundary.' }
    if ($started -gt $budgetNow -or $budgetNow -ge $started.AddDays(30) -or $completion -le $budgetNow -or $completion -gt $started.AddDays(30) -or $completion -gt $creditStop) { throw 'Outside the approved lifecycle or planned completion window.' }
    if ($record.phase -eq 'PrimaryProof') {
        $proofStart = [DateTimeOffset]::Parse($record.proofStartedUtc)
        $proofEnd = [DateTimeOffset]::Parse($record.proofEndsUtc)
        if ($proofStart -lt $started -or $proofStart -gt $budgetNow -or $proofEnd -gt $proofStart.AddHours(24) -or $proofEnd -le $budgetNow -or $proofEnd -gt $completion) { throw 'Restricted primary proof must end within 24 hours and the lifecycle window.' }
    } elseif ($record.phase -ne 'FullDeployment' -or $record.budgetedContinuationApproved -ne $true) { throw 'Continuation beyond the restricted proof needs explicit budgeted approval.' }
    if ([DateTimeOffset]::Parse($record.approvalExpiresUtc) -le [DateTimeOffset]::UtcNow) { throw 'Approval has expired.' }
    if ($record.prerequisitesVerified -ne $true) { throw 'The documented prerequisites must be evidenced first.' }
    return $record
}

function Assert-OwnerSession($Record) {
    if ($Record.operator -ne 'Abdela') { throw 'Abdela must personally perform this operation.' }
    $identity=& az ad signed-in-user show --query id --output tsv
    if($LASTEXITCODE -ne 0 -or $identity -ne $Record.operatorObjectId) { throw 'Signed-in owner differs from the exact approved identity; no operation permitted.' }
}

function Invoke-Azure([string[]]$Arguments) {
    & az @Arguments
    if ($LASTEXITCODE -ne 0) { throw 'Azure CLI operation failed. Gates remain closed; investigate without printing secrets.' }
}
