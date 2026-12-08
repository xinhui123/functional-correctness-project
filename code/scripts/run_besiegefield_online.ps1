param(
    [ValidateSet('Plan','Install-Monitor','Check','Preflight','Smoke','Api-Check','Run','Status')]
    [string]$Stage = 'Status',
    [string]$RunDir,
    [string]$GameRoot,
    [string]$UiCalibration,
    [ValidateSet('openai')][string]$ApiProvider,
    [ValidateSet('gpt-6.1-sol','o3-2025-04-16')][string]$Model,
    [string]$SkillsFrom,
    [string[]]$Task
)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
if ($Stage -eq 'Install-Monitor') {
    if (-not $RunDir) {
        $RunDir = (Get-Content -LiteralPath (Join-Path $root 'outputs\bf30\latest.json') -Raw | ConvertFrom-Json).run
    }
    $plan = Get-Content -LiteralPath (Join-Path $RunDir 'manifest.json') -Raw | ConvertFrom-Json
    $game = (Resolve-Path -LiteralPath $plan.game_root).Path
    $gameExecutable = Join-Path $game 'Besiege.exe'
    if (-not (Test-Path -LiteralPath $gameExecutable -PathType Leaf)) {
        throw "The run's Besiege executable is missing: $gameExecutable"
    }
    $running = Get-Process -Name Besiege -ErrorAction SilentlyContinue |
        Where-Object { -not $_.Path -or $_.Path -eq $gameExecutable }
    if ($running) {
        throw 'Save your editor work and close Besiege before installing the monitor.'
    }
    $files = @(
        (Join-Path $root 'outputs\besiegefield_setup\monitor_build\BesiegeFieldMonitor.dll')
        (Join-Path $root 'code\besiegefield_monitor\Mod.xml')
    )
    $hashes = @{}
    foreach ($file in $files) {
        $pin = $plan.source_hashes.PSObject.Properties[$file]
        $hash = (Get-FileHash -LiteralPath $file).Hash
        if (-not $pin -or $hash -ne $pin.Value) {
            throw "The monitor file does not match the saved run: $file"
        }
        $hashes[$file] = $hash
    }
    $target = Join-Path $game 'Besiege_Data\Mods\BesiegeFieldMonitor'
    $backup = Join-Path $root ('outputs\besiegefield_setup\monitor_backups\'+(Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
    New-Item -ItemType Directory -Force -Path $target | Out-Null
    foreach ($file in $files) {
        $destination = Join-Path $target (Split-Path -Leaf $file)
        if (Test-Path -LiteralPath $destination) {
            if ((Get-FileHash -LiteralPath $destination).Hash -eq $hashes[$file]) { continue }
            New-Item -ItemType Directory -Force -Path $backup | Out-Null
            Copy-Item -LiteralPath $destination -Destination $backup
        }
        Copy-Item -LiteralPath $file -Destination $destination
        if ((Get-FileHash -LiteralPath $destination).Hash -ne $hashes[$file]) {
            throw "The installed monitor file failed verification: $destination"
        }
    }
    Write-Host 'Installed and verified the pinned BesiegeField monitor.'
    return
}
$python = Join-Path $root 'baseline\BuildArena\.venv\Scripts\python.exe'
$driver = Join-Path $PSScriptRoot 'besiegefield_online.py'
$arguments = @('-u','-X','utf8',$driver,$Stage.ToLowerInvariant())
if ($RunDir) { $arguments += @('--run-dir',$RunDir) }
if ($GameRoot) { $arguments += @('--game-root',$GameRoot) }
if ($UiCalibration) { $arguments += @('--ui-calibration',$UiCalibration) }
if ($ApiProvider) { $arguments += @('--api-provider',$ApiProvider) }
if ($Model) { $arguments += @('--model',$Model) }
if ($SkillsFrom) { $arguments += @('--skills-from',$SkillsFrom) }
foreach ($id in $Task) { $arguments += @('--task',$id) }
Push-Location $root
try {
    & $python @arguments
    if ($LASTEXITCODE -ne 0) { throw "$Stage stopped. Existing run evidence remains on disk." }
} finally {
    Pop-Location
}
