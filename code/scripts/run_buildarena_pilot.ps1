param(
    [ValidateSet('transport', 'support', 'lift')][string]$Category = 'transport',
    [ValidateSet('soft', 'medium', 'hard')][string]$Level = 'soft',
    [string]$Model = 'gpt-4o'
)
$ErrorActionPreference = 'Stop'
$researchRoot = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$baselineRoot = Join-Path $researchRoot 'baseline/BuildArena'
$env:MPLCONFIGDIR = Join-Path $researchRoot 'outputs/buildarena/matplotlib'
$pythonExe = Join-Path $baselineRoot '.venv/Scripts/python.exe'
if (-not $env:OPENAI_API_KEY) {
    throw 'Set OPENAI_API_KEY locally before running. No model request has been sent.'
}
if (-not (Test-Path -LiteralPath $pythonExe)) { throw 'BuildArena virtual environment is missing.' }
$runId = Get-Date -Format 'yyyyMMdd_HHmmss'
$outputRoot = Join-Path $researchRoot "outputs/buildarena/pilot_$runId"
New-Item -ItemType Directory -Path $outputRoot -Force | Out-Null
Push-Location $baselineRoot
try {
    & $pythonExe -X utf8 -c 'from pathlib import Path; from config import SavedMachines; Path(SavedMachines).mkdir(parents=True, exist_ok=True)'
    if ($LASTEXITCODE -ne 0) { throw 'Output-path initialization failed.' }
    $commit = & git rev-parse HEAD
    [ordered]@{
        upstream_commit = $commit
        model = $Model
        category = $Category
        level = $Level
        n_sample = 1
        n_worker = 1
        simulation_included = $false
        game_distribution = 'standalone archive'
        game_version_from_mod_config = '1.90-25333'
    } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $outputRoot 'manifest.json') -Encoding utf8
    & $pythonExe -X utf8 -m script.run_construction --model $Model --category $Category --level $Level --n_sample 1 --n_worker 1 2>&1 |
        Tee-Object -FilePath (Join-Path $outputRoot 'construction.log')
    if ($LASTEXITCODE -ne 0) { throw "Construction failed; see $outputRoot" }
} finally {
    Pop-Location
}
