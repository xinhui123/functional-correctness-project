param(
  [ValidateSet('Plan','Check','Physics','Analyze','Run','Status','Stop')][string]$Stage = 'Status',
  [string]$RunDir = '',
  [string]$SourceId = 'sol_lift_hard_01',
  [ValidateRange(1,3)][int]$MaxRounds = 3
)
$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$pythonExe = Join-Path $projectRoot 'baseline\BuildArena\.venv\Scripts\python.exe'
$driverArgs = @('-u','-X','utf8',(Join-Path $PSScriptRoot 'buildarena_adaptive.py'),$Stage.ToLower())
if ($RunDir) { $driverArgs += @('--run-dir',$RunDir) }
if ($Stage -eq 'Plan') { $driverArgs += @('--source-id',$SourceId,'--max-rounds',"$MaxRounds") }
if ($Stage -eq 'Run' -or $Stage -eq 'Physics') {
  Write-Host 'Run ONE terminal runner. Stop physics; hide Lua; close Level Editor; use calibrated fullscreen, speed 100%.'
  if ($Stage -eq 'Physics') {
    Write-Host 'Physics/camera verification only: USD 0; no API calls. It stops before Jev review.'
  } else {
    Write-Host 'The run brings Besiege forward automatically, captures views, tests physics, then makes paid Jev/Sol calls.'
    Write-Host 'Maximum THREE reviews and THREE repair calls. API estimate is printed before inference. Ctrl+C stops this runner.'
  }
  $driverArgs += '--game-ready'
}
$consoleDir = Join-Path $projectRoot 'outputs\buildarena_observer\console_logs'
New-Item -ItemType Directory -Force -Path $consoleDir | Out-Null
$logPath = Join-Path $consoleDir ('adaptive_{0}_{1}.log' -f $Stage,(Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
Write-Host ('Console log: '+$logPath)
Push-Location $projectRoot
try {
  $oldPreference = $ErrorActionPreference
  try {
    $ErrorActionPreference = 'Continue'
    & $pythonExe @driverArgs 2>&1 | Tee-Object -FilePath $logPath
    $resultCode = $LASTEXITCODE
  } finally { $ErrorActionPreference = $oldPreference }
  if ($resultCode -ne 0) { throw ('Adaptive stage stopped (exit '+$resultCode+'). Artifacts preserved; do not start a new paid Plan/Run blindly. Inspect the manifest and console log.') }
} finally { Pop-Location }
