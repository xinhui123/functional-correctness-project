param(
    [ValidateSet('Plan', 'Check', 'ApiCheck', 'Run', 'Status')]
    [string]$Stage = 'Run',
    [string]$RunDir
)

$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..')).Path
$python = Join-Path $root 'baseline\BuildArena\.venv\Scripts\python.exe'
$driver = Join-Path $PSScriptRoot 'besiegefield_rsi.py'
$options = @($Stage.ToLowerInvariant())
if ($RunDir) { $options += @('--run-dir', $RunDir) }

Push-Location -LiteralPath $root
try {
    & $python -B -u -X utf8 $driver @options
    if ($LASTEXITCODE -ne 0) {
        throw 'BesiegeField RSI stopped. Completed trials and request receipts are saved in the run directory.'
    }
} finally {
    Pop-Location
}
