param(
    [ValidateSet('Generate','Prepare','Simulate','Analyze','Status')][string]$Stage = 'Generate',
    [string]$RunDir
)
$ErrorActionPreference = 'Stop'
$researchRoot = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$pythonExe = Join-Path $researchRoot 'baseline/BuildArena/.venv/Scripts/python.exe'
$driver = Join-Path $researchRoot 'code/scripts/buildarena_one_case.py'
$previousKey = $env:OPENAI_API_KEY
$enteredKey = $false
try {
    $localKeyConfig = Join-Path $researchRoot 'openai.local.config'
    if ($Stage -eq 'Generate' -and -not $env:OPENAI_API_KEY -and -not (Test-Path -LiteralPath $localKeyConfig)) {
        $secureKey = Read-Host 'Enter your replacement OpenAI API key (hidden; not saved)' -AsSecureString
        $keyPointer = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secureKey)
        try { $env:OPENAI_API_KEY = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($keyPointer) }
        finally { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($keyPointer); $secureKey.Dispose() }
        $enteredKey = $true
    }
    $driverArgs = @($driver, $Stage.ToLowerInvariant())
    if ($RunDir) { $driverArgs += @('--run-dir', $RunDir) }
    & $pythonExe -X utf8 @driverArgs
    if ($LASTEXITCODE -ne 0) { throw 'Stage failed. Review its log before retrying; a new Generate command starts a separate paid run.' }
} finally {
    if ($enteredKey) { $env:OPENAI_API_KEY = $previousKey }
}
