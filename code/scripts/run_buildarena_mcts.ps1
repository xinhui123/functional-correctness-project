param(
    [ValidateSet('Plan','Check','Run','Status')][string]$Stage = 'Status',
    [string]$RunDir,
    [int]$Cycles = 10,
    [int]$Rollouts = 4,
    [int]$Seed = 20261210,
    [switch]$SkipMissing
)
$ErrorActionPreference = 'Stop'
$researchRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$pythonExe = Join-Path $researchRoot 'baseline\BuildArena\.venv\Scripts\python.exe'
$driver = Join-Path $PSScriptRoot 'buildarena_mcts_campaign.py'
$driverArgs = @('-u','-X','utf8',$driver,$Stage.ToLower())
if ($Stage -eq 'Plan') {
    $driverArgs += @('--cycles',"$Cycles",'--rollouts',"$Rollouts",'--seed',"$Seed")
} else {
    if (-not $RunDir) { throw 'Specify the saved campaign with -RunDir.' }
    if (-not [System.IO.Path]::IsPathRooted($RunDir)) { $RunDir = Join-Path $researchRoot $RunDir }
    $driverArgs += @('--run-dir',$RunDir)
}
if ($SkipMissing) {
    if ($Stage -ne 'Run') { throw '-SkipMissing applies to Run only.' }
    $driverArgs += '--skip-missing'
}
if ($Stage -eq 'Run') {
    Write-Host 'Use calibrated fullscreen Besiege, stopped in the level editor at 100% speed, with Lua and the editor panel closed.'
    Write-Host 'This foreground campaign controls the game. API cost is USD 0. Resume with the same command.'
}
& $pythonExe @driverArgs
if ($LASTEXITCODE -ne 0) { throw "MCTS $Stage exited with code $LASTEXITCODE." }
