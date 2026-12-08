param([switch]$EstimateOnly)
$ErrorActionPreference = 'Stop'
$researchRoot = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$pythonExe = Join-Path $researchRoot 'baseline/BuildArena/.venv/Scripts/python.exe'
$driver = Join-Path $researchRoot 'code/scripts/run_buildarena_original.py'
if ($EstimateOnly) {
    & $pythonExe -u -X utf8 $driver --estimate-only
    exit $LASTEXITCODE
}
$logDirectory = Join-Path $researchRoot 'outputs/buildarena/console_logs'
New-Item -ItemType Directory -Path $logDirectory -Force | Out-Null
$consoleLog = Join-Path $logDirectory ('original_support_hard_' + (Get-Date -Format 'yyyyMMdd_HHmmss') + '.log')
Write-Host "Live output is shown below and saved to: $consoleLog"
Write-Host 'This runs in YOUR terminal. Ctrl+C interrupts it. No background job is started.'
$previousErrorPreference = $ErrorActionPreference
try {
    $ErrorActionPreference = 'Continue'
    & $pythonExe -u -X utf8 $driver 2>&1 | Tee-Object -FilePath $consoleLog
    $runExitCode = $LASTEXITCODE
} finally {
    $ErrorActionPreference = $previousErrorPreference
}
if ($runExitCode -ne 0) { throw "BuildArena exited with code $runExitCode. Logs: $consoleLog" }
