param(
    [ValidateSet('Prepare','Run','Analyze','Report')][string]$Stage = 'Run',
    [string]$RunDir = '',
    [ValidateRange(0,5)][int]$Design = 0,
    [switch]$Retry
)
$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
if (-not $RunDir) {
    $RunDir = Join-Path $projectRoot 'outputs\buildarena\oneshot_support_hard_20261104_1737004eea'
}
$metadata = Get-Content -LiteralPath (Join-Path $RunDir 'manifest.json') -Raw | ConvertFrom-Json
if (-not $metadata.one_shot -or $metadata.status -ne 'generation_finished') {
    throw 'Select a completed one-shot generation run; estimate-only directories cannot be simulated.'
}
$forward = @{ Stage = $Stage; RunDir = $RunDir }
if ($Design -gt 0) { $forward.Design = $Design }
if ($Retry) { $forward.Retry = $true }
& (Join-Path $PSScriptRoot 'test_buildarena_support.ps1') @forward
