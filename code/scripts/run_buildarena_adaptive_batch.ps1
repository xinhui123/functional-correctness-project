param(
  [ValidateSet('Plan','Check','Run','Status','Stop')][string]$Stage='Status',
  [string]$BatchDir='',
  [ValidateRange(1,5)][int]$Samples=5,
  [ValidateSet('lift','support','transport')][string]$Category='lift',
  [ValidateSet('soft','medium','hard')][string]$Level='hard',
  [ValidateRange(1,3)][int]$MaxRounds=3,
  [ValidateSet('openai/gpt-6.1-sol','openai/gpt-5')][string]$Model='openai/gpt-6.1-sol',
  [ValidateSet('strategy_v2','legacy','gpt_only')][string]$DecisionPolicy='strategy_v2',
  [switch]$AllowAbandon,
  [ValidateSet('expanded','selective')][string]$RepairImages='expanded'
)
$ErrorActionPreference='Stop'
$projectRoot=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$pythonExe=Join-Path $projectRoot 'baseline\BuildArena\.venv\Scripts\python.exe'
$driverArgs=@('-u','-X','utf8',(Join-Path $PSScriptRoot 'buildarena_adaptive_batch.py'),$Stage.ToLower())
if ($BatchDir) { $driverArgs+=@('--batch-dir',$BatchDir) }
if ($Stage -eq 'Plan') { $driverArgs+=@('--samples',"$Samples",'--category',$Category,'--level',$Level,'--max-rounds',"$MaxRounds",'--model',$Model,'--decision-policy',$DecisionPolicy) }
if ($Stage -eq 'Plan') {
  $driverArgs+=@('--repair-images',$RepairImages)
  if ($AllowAbandon) { $driverArgs+='--allow-abandon' }
}
if ($Stage -eq 'Run') {
  Write-Host 'Five-design fresh workflow (or planned sample count), sequential in this terminal. Paid calls only in Run.'
  Write-Host 'Besiege: Level Editor; physics STOPPED; Lua HIDDEN; side panel CLOSED; speed 100%; calibrated fullscreen.'
  Write-Host 'Besiege is focused automatically. Leave mouse/keyboard alone during physics. One runner only.'
  $driverArgs+='--game-ready'
}
$consoleDir=Join-Path $projectRoot 'outputs\buildarena_observer\console_logs'
New-Item -ItemType Directory -Force -Path $consoleDir | Out-Null
$logPath=Join-Path $consoleDir ('adaptive_batch_{0}_{1}.log' -f $Stage,(Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
Write-Host ('Console log: '+$logPath)
Push-Location $projectRoot
try {
  $oldPreference=$ErrorActionPreference
  try {
    $ErrorActionPreference='Continue'
    & $pythonExe @driverArgs 2>&1 | Tee-Object -FilePath $logPath
    $resultCode=$LASTEXITCODE
  } finally { $ErrorActionPreference=$oldPreference }
  if ($resultCode -ne 0) { throw 'Batch stopped; logs preserved. Resume the SAME BatchDir after inspecting the error; do not create a new paid batch blindly.' }
} finally { Pop-Location }
