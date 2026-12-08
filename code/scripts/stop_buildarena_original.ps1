param([Parameter(Mandatory=$true)][string]$RunDir)
$ErrorActionPreference = 'Stop'
$manifestPath = Join-Path $RunDir 'manifest.json'
$runState = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json
if ($runState.entrypoint -ne 'script.run_construction') { throw 'Not an original-run manifest.' }
$runProcess = Get-CimInstance Win32_Process -Filter "ProcessId=$($runState.pid)"
if (-not $runProcess) { Write-Host 'The recorded runner has already exited.'; return }
if ($runProcess.CommandLine -notlike '*run_buildarena_original.py*') { throw 'PID belongs to a different process; refusing to stop it.' }
taskkill /PID $runState.pid /T /F
if ($LASTEXITCODE -ne 0) { throw 'Process-tree stop failed.' }
$runState.status = 'stopped_by_user'
$runState | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $manifestPath -Encoding utf8
Write-Host 'Stopped the runner and its children. Outputs preserved.'
