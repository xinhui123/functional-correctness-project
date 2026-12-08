param(
  [ValidateSet('Plan','Check','Api-Check','Run','Status','Stop')][string]$Stage='Status',
  [string]$RunDir='',
  [ValidateSet('openai/gpt-6.1-sol','openai/gpt-5')][string]$Model='openai/gpt-6.1-sol',
  [ValidateRange(5,5)][int]$Samples=5,
  [ValidateRange(3,3)][int]$MaxRounds=3,
  [switch]$ReuseCompletedLiftHard,
  [string]$CompletedLiftDir='',
  [switch]$Level3Only,
  [switch]$ConstructionTree
)
$ErrorActionPreference='Stop'
$projectRoot=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$pythonExe=Join-Path $projectRoot 'baseline\BuildArena\.venv\Scripts\python.exe'
$driverArgs=@('-u','-X','utf8',(Join-Path $PSScriptRoot 'buildarena_gpt_matrix.py'),$Stage.ToLower())
if ($Stage -eq 'Plan') {
  $driverArgs+=@('--model',$Model,'--samples',"$Samples",'--max-rounds',"$MaxRounds")
  if ($ReuseCompletedLiftHard) { $driverArgs+='--reuse-completed-lift-hard' }
  if ($CompletedLiftDir) { $driverArgs+=@('--completed-lift-dir',$CompletedLiftDir) }
  if ($Level3Only) { $driverArgs+='--level3-only' }
  if ($ConstructionTree) { $driverArgs+='--construction-tree' }
} elseif ($Stage -eq 'Api-Check') {
  $driverArgs+=@('--model',$Model)
  if ($RunDir) { $driverArgs+=@('--run-dir',$RunDir) }
} else {
  if (-not $RunDir) { throw 'Provide the saved -RunDir. Do not create a new paid campaign to resume.' }
  $driverArgs+=@('--run-dir',$RunDir)
}
if ($Stage -eq 'Run') {
  Write-Host 'GPT-only: fresh generation, checks, physics, up to THREE repairs; stop early on pass. NO Jev.'
  Write-Host 'Besiege: Level Editor; physics STOPPED; Lua HIDDEN; side panel CLOSED; speed 100%; calibrated fullscreen.'
  Write-Host 'Automatic levels/focus/captures. One terminal runner; leave mouse/keyboard alone during physics.'
  Write-Host 'Paid API allowance printed before inference. Ctrl+C stops; resume the SAME RunDir after inspecting errors.'
  $driverArgs+='--game-ready'
}
$consoleDir=Join-Path $projectRoot 'outputs\buildarena_observer\console_logs'
New-Item -ItemType Directory -Force -Path $consoleDir | Out-Null
$logPath=Join-Path $consoleDir ('gpt_matrix_{0}_{1}.log' -f $Stage,(Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
Write-Host ('Console log: '+$logPath)
Push-Location $projectRoot
try {
  $oldPreference=$ErrorActionPreference
  try {
    $ErrorActionPreference='Continue'
    & $pythonExe @driverArgs 2>&1 | Tee-Object -FilePath $logPath
    $resultCode=$LASTEXITCODE
  } finally { $ErrorActionPreference=$oldPreference }
  if ($resultCode -ne 0) { throw "$Stage failed. See the error above and $logPath." }
} finally { Pop-Location }
