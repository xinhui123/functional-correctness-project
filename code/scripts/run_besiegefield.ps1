param(
    [ValidateSet('Plan','Check','Install','LoadLevel','Smoke','Run','Status')][string]$Stage='Status',
    [string]$RunDir='',
    [string]$Task='car/car_level1',
    [double]$TargetDistance=10
)
$ErrorActionPreference='Stop'
$projectRoot=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$pythonExe=Join-Path $projectRoot 'baseline\BuildArena\.venv\Scripts\python.exe'
$driverArgs=@('-u','-X','utf8',(Join-Path $PSScriptRoot 'besiegefield_pilot.py'),$Stage.ToLower())
if ($Stage -eq 'Plan') {
    $driverArgs+=@('--task',$Task,'--target-distance',([string]$TargetDistance))
} elseif ($RunDir) { $driverArgs+=@('--run-dir',$RunDir) }
if ($Stage -in @('LoadLevel','Smoke','Run')) {
    Write-Host 'Besiege: Level Editor, physics STOPPED; Lua HIDDEN; editor side panel CLOSED; speed 100%; calibrated fullscreen.'
    Write-Host 'One foreground runner. Besiege is focused automatically. Leave mouse/keyboard alone during physics.'
    if ($Stage -eq 'Run') { Write-Host 'PAID: one Sol generation plus at most THREE repairs; early pilot-target stopping. Estimate printed before every API request.' }
    else { Write-Host 'USD 0: no API key loaded or model request sent.' }
    $driverArgs+='--game-ready'
}
$consoleDir=Join-Path $projectRoot 'outputs\besiegefield\console_logs'
New-Item -ItemType Directory -Force -Path $consoleDir | Out-Null
$logPath=Join-Path $consoleDir ('bf_{0}_{1}.log' -f $Stage,(Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
Write-Host ('Console log: '+$logPath)
Push-Location $projectRoot
try {
    $oldPreference=$ErrorActionPreference
    $ErrorActionPreference='Continue'
    try { & $pythonExe @driverArgs 2>&1 | Tee-Object -FilePath $logPath; $bfExit=$LASTEXITCODE }
    finally { $ErrorActionPreference=$oldPreference }
    if ($bfExit -ne 0) { throw 'BesiegeField stage stopped. Artifacts preserved. Inspect this run; do not start another paid plan blindly.' }
} finally { Pop-Location }
