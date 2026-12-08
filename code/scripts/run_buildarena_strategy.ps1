param(
  [ValidateSet('Plan','Check','Run','Status','Stop')][string]$Stage='Status',
  [string]$RunDir='',
  [string]$SourceBatch='',
  [string]$MemoryBank='',
  [ValidateSet('strategy_v2','gpt_only')][string]$DecisionPolicy='strategy_v2',
  [switch]$AllowAbandon,
  [ValidateSet('expanded','selective')][string]$RepairImages='expanded'
)
$ErrorActionPreference='Stop'
$projectRoot=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$pythonExe=Join-Path $projectRoot 'baseline\BuildArena\.venv\Scripts\python.exe'
$driverArgs=@('-u','-X','utf8',(Join-Path $PSScriptRoot 'buildarena_strategy_rerun.py'),$Stage.ToLower())
if ($RunDir) { $driverArgs+=@('--run-dir',$RunDir) }
if ($SourceBatch) { $driverArgs+=@('--source-batch',$SourceBatch) }
if ($MemoryBank) { $driverArgs+=@('--memory-bank',$MemoryBank) }
if ($Stage -eq 'Plan') {
  $driverArgs+=@('--repair-images',$RepairImages,'--decision-policy',$DecisionPolicy)
  if ($AllowAbandon) { $driverArgs+='--allow-abandon' }
}
if ($Stage -eq 'Run') {
  Write-Host 'Paired rerun: five original seeds; no generation calls. Maximum three GPT repairs per design; controller and Jev allowance come from the saved plan.'
  Write-Host 'Observer v2 required. Besiege: Level Editor; physics STOPPED; Lua HIDDEN; side panel CLOSED; speed 100%; calibrated fullscreen.'
  Write-Host 'Automatic foreground focus; leave mouse/keyboard alone during physics. One runner only.'
}
$consoleDir=Join-Path $projectRoot 'outputs\buildarena_observer\console_logs'
New-Item -ItemType Directory -Force -Path $consoleDir | Out-Null
$logPath=Join-Path $consoleDir ('strategy_{0}_{1}.log' -f $Stage,(Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
Write-Host ('Console log: '+$logPath)
Push-Location $projectRoot
try {
  $oldPreference=$ErrorActionPreference
  try {
    $ErrorActionPreference='Continue'
    & $pythonExe @driverArgs 2>&1 | Tee-Object -FilePath $logPath
    $resultCode=$LASTEXITCODE
  } finally { $ErrorActionPreference=$oldPreference }
  if ($resultCode -ne 0) { throw 'Strategy stage stopped; inspect saved logs and resume the SAME RunDir after recovery. No automatic retries.' }
} finally { Pop-Location }
