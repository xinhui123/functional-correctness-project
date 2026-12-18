param([switch]$Check)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..')).Path
$python = Join-Path $root 'baseline\BuildArena\.venv\Scripts\python.exe'
$driver = Join-Path $PSScriptRoot 'besiegefield_jev_text_only.py'
$options = @()
if ($Check) { $options += '--check' }

Push-Location $root
try {
    & $python -B -u -X utf8 $driver @options
    if ($LASTEXITCODE -ne 0) { throw 'Text-only Jev repair run stopped. Saved progress is in outputs\bf_jev45_text.' }
} finally {
    Pop-Location
}
