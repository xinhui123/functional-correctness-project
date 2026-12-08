param(
    [ValidateSet('Prepare','Run','Analyze','Report')][string]$Stage = 'Run',
    [string]$RunDir = '',
    [ValidateRange(0,5)][int]$Design = 0,
    [switch]$Retry
)
$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$pythonExe = Join-Path $projectRoot 'baseline\BuildArena\.venv\Scripts\python.exe'
$driver = Join-Path $PSScriptRoot 'evaluate_original_support.py'
if (-not $RunDir) {
    $RunDir = Join-Path $projectRoot 'outputs\buildarena\original_support_hard_sol_20261103_163702_b92bd0'
}
$RunDir = (Resolve-Path -LiteralPath $RunDir).Path
$logDir = Join-Path $RunDir 'support_evaluation\console_logs'
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$logPath = Join-Path $logDir ("physics_{0}_{1}.log" -f $Stage, (Get-Date -Format 'yyyyMMdd_HHmmss'))
$driverArgs = @('-u','-X','utf8',$driver,$Stage.ToLower(),'--run-dir',$RunDir)
if ($Stage -eq 'Run') {
    Write-Host 'Prerequisites: support_hard level; FREE BUILD MODE ON (no red bounds); simulation STOPPED; Lua HIDDEN; speed 100%; no dialogs.'
    Write-Host 'The test controls the mouse and clipboard. Leave Besiege alone until the command finishes.'
    Write-Host 'Evaluation API estimate: USD 0. Five tests usually take several minutes.'
    $driverArgs += '--game-ready'
}
if ($Design -gt 0) { $driverArgs += @('--design', "$Design") }
if ($Retry) { $driverArgs += '--retry' }
Write-Host "Console log: $logPath"
Push-Location $projectRoot
try {
    $previousErrorPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        & $pythonExe @driverArgs 2>&1 | Tee-Object -FilePath $logPath
        $physicsExitCode = $LASTEXITCODE
    } finally { $ErrorActionPreference = $previousErrorPreference }
    if ($physicsExitCode -ne 0) { throw 'Physics stage failed. Raw files and full traceback were preserved; no generation was started.' }
} finally { Pop-Location }
