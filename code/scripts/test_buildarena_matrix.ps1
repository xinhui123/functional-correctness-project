param(
    [ValidateSet('Prepare','Run','Load-Level','Status','Report','Stop','Clear-Stop')][string]$Stage = 'Status',
    [string]$RunDir = '',
    [ValidateSet('support_soft','support_medium','support_hard','barren_expanse','all')][string]$Environment = 'support_hard',
    [ValidateSet('all','support','transport','lift')][string]$Task = 'all',
    [ValidateSet('all','g5','sol')][string]$Model = 'all',
    [string]$Id = '',
    [ValidateRange(0,90)][int]$Limit = 0,
    [switch]$Retry,
    [switch]$AutoScenes,
    [switch]$LoadLevel
)
$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$pythonExe = Join-Path $projectRoot 'baseline\BuildArena\.venv\Scripts\python.exe'
if (-not $RunDir) { $RunDir = Join-Path $projectRoot 'outputs\buildarena\oneshot_matrix_20261105_1453ddf44b' }
$RunDir = (Resolve-Path -LiteralPath $RunDir).Path
$logDir = Join-Path $RunDir 'physics_evaluation\console_logs'
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$logPath = Join-Path $logDir ('physics_{0}_{1}_{2}.log' -f $Stage,$Environment,(Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
$driverArgs = @('-u','-X','utf8',(Join-Path $PSScriptRoot 'matrix_physics_console.py'),$Stage.ToLower(),'--run-dir',$RunDir)
if ($Stage -eq 'Run' -or $Stage -eq 'Load-Level') {
    if ($Stage -eq 'Load-Level' -or $LoadLevel -or $AutoScenes -or $Environment -eq 'all') {
        Write-Host 'Save any work before running. All automatically switches between Barren Expanse and the Level Editor.'
        Write-Host ('Automatic level loading: '+$Environment+'; physics STOPPED; Lua HIDDEN; Level Editor panel CLOSED; speed 100%; no dialogs.')
    } else {
        Write-Host ('Load level: '+$Environment+'; physics STOPPED; Lua HIDDEN; speed 100%; Free Build ON; no dialogs.')
    }
    Write-Host 'Keep the calibrated fullscreen layout. Besiege will be brought forward automatically after a 3-second countdown.'
    Write-Host 'No API calls. Completed tests are skipped. Run one terminal runner at a time.'
    $driverArgs += @('--environment',$Environment,'--task',$Task,'--model',$Model,'--limit',"$Limit",'--game-ready')
    if ($Id) { $driverArgs += @('--id',$Id) }
    if ($Retry) { $driverArgs += '--retry' }
    if ($AutoScenes) { $driverArgs += '--auto-scenes' }
    if ($LoadLevel) { $driverArgs += '--load-level' }
}
Write-Host ('Console log: '+$logPath)
Push-Location $projectRoot
try {
    $previousErrorPreference = $ErrorActionPreference
    try {
        $ErrorActionPreference = 'Continue'
        & $pythonExe @driverArgs 2>&1 | Tee-Object -FilePath $logPath
        $physicsExitCode = $LASTEXITCODE
    } finally { $ErrorActionPreference = $previousErrorPreference }
    if ($physicsExitCode -ne 0) { throw ('Physics command stopped (exit '+$physicsExitCode+'). Review the saved log; reset game state before retrying. No generation was started.') }
} finally { Pop-Location }
