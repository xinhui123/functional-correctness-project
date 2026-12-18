param(
    [ValidateSet('Plan', 'Check', 'Run', 'Status')]
    [string]$Stage = 'Run'
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..')).Path
$python = Join-Path $root 'baseline\BuildArena\.venv\Scripts\python.exe'
$driver = Join-Path $PSScriptRoot 'besiegefield_astra.py'

Push-Location -LiteralPath $root
try {
    & $python -B -u -X utf8 $driver ($Stage.ToLowerInvariant())
    if ($LASTEXITCODE -ne 0) {
        throw 'BesiegeField Astra stopped. Existing designs and request receipts are saved in the run directory.'
    }
} finally {
    Pop-Location
}
