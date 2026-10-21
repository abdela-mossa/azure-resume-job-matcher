# Offline packaging only; tests, source documents, local credentials and uploads are excluded.
param([ValidateSet('Web','Functions')][string]$Target='Web',[switch]$Build)
Set-StrictMode -Version Latest
$ErrorActionPreference='Stop'
$root=Split-Path -Parent $PSScriptRoot
$files=@('emerald','requirements.txt')
if($Target -eq 'Web') { $files+=@('app.py','templates','static','gunicorn.azure.conf.py') }
else { $files+=@('function_app.py','azure_functions','host.json') }
if(-not $Build) { Write-Output ("PREPARATION ONLY: {0} package contains {1}" -f $Target,($files -join ', ')); return }
$output=Join-Path $root '.artifacts'
New-Item -ItemType Directory -Force -Path $output | Out-Null
$stage=Join-Path $output ([guid]::NewGuid().ToString())
New-Item -ItemType Directory -Path $stage | Out-Null
foreach($file in $files) { Copy-Item -LiteralPath (Join-Path $root $file) -Destination $stage -Recurse }
Get-ChildItem -LiteralPath $stage -Recurse -Directory -Filter '__pycache__' | ForEach-Object {
    $resolved=(Resolve-Path -LiteralPath $_.FullName).Path
    if(-not $resolved.StartsWith($stage+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)) { throw 'Cleanup path escaped the packaging stage.' }
    Remove-Item -LiteralPath $resolved -Recurse
}
Compress-Archive -Path (Join-Path $stage '*') -DestinationPath (Join-Path $output "$Target.zip") -Force
Write-Output "Built .artifacts/$Target.zip. Review contents and Linux/ODBC compatibility before any deployment."
