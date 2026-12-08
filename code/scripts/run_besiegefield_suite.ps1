param(
 [ValidateSet('Plan','Check','Api-Check','Smoke','Run','Status')][string]$Stage='Status',
 [string]$RunDir='',
 [string]$GameRoot='',
 [string]$UiCalibration='',
 [ValidateSet('openrouter','openai')][string]$ApiProvider
)
$ErrorActionPreference='Stop'
$projectRoot=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$pythonExe=Join-Path $projectRoot 'baseline\BuildArena\.venv\Scripts\python.exe'
$driverArgs=@('-u','-X','utf8',(Join-Path $PSScriptRoot 'besiegefield_suite.py'),$Stage.ToLower())
if ($RunDir) {$driverArgs+=@('--run-dir',$RunDir)}
if ($GameRoot) {$driverArgs+=@('--game-root',$GameRoot)}
if ($UiCalibration) {$driverArgs+=@('--ui-calibration',$UiCalibration)}
if ($ApiProvider) {$driverArgs+=@('--api-provider',$ApiProvider)}
$logs=Join-Path $projectRoot 'outputs\besiegefield_suite\console_logs'
New-Item -ItemType Directory -Force -Path $logs | Out-Null
$logPath=Join-Path $logs ('suite_{0}_{1}.log' -f $Stage,(Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
Write-Host ('Console log: '+$logPath)
if ($Stage -in @('Smoke','Run')) {
 Write-Host 'Unlocked Windows; Besiege LAN Level Editor; STOP physics; Lua HIDDEN; editor panel CLOSED; calibrated fullscreen; speed 100%.'
 Write-Host 'One runner. Besiege is focused automatically. Do not use mouse/keyboard during physics. Ctrl+C stops this terminal runner.'
 if ($Stage -eq 'Run') {Write-Host 'PAID: 25 designs, each one generation plus at most three repairs; early stopping. An estimate is printed before each request.'}
 else {Write-Host 'FREE: five task fixtures and a separate native-win probe. No key loaded or inference sent.'}
}
Push-Location $projectRoot
try {
 $ErrorActionPreference='Continue'
 & $pythonExe @driverArgs 2>&1 | Tee-Object -FilePath $logPath
 $suiteExit=$LASTEXITCODE
 $ErrorActionPreference='Stop'
 if ($suiteExit -ne 0) {throw 'Suite stopped. Logs retained. Resume the SAME RunDir after inspection; do not create a duplicate paid batch.'}
} finally {Pop-Location}
