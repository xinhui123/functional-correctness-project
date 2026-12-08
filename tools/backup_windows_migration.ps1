param(
    [Parameter(Mandatory=$true)][string]$BackupRoot,
    [switch]$Execute
)
$ErrorActionPreference = 'Stop'

# Private, cold archival copy. Default invocation only displays the plan.
$project = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$project = Split-Path $project -Parent
$backup = [IO.Path]::GetFullPath($BackupRoot).TrimEnd('\')
$homePath = [Environment]::GetFolderPath('UserProfile')
$sources = @(
    @{Source=$project; Relative='Project\functional_correctness_project'},
    @{Source=(Join-Path $homePath 'Downloads\Besiegev1.90-25333\Besiegev1.90-25333'); Relative='Besiege\installation'},
    @{Source=(Join-Path $homePath 'AppData\LocalLow\Spiderling Games'); Relative='Besiege\user_profile'},
    @{Source=(Join-Path $homePath '.codex'); Relative='Codex\home'},
    @{Source=(Join-Path $homePath 'AppData\Local\Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Roaming\Codex'); Relative='Codex\app_roaming'}
)
$meetings = @('meeting_20261106.md','Transcript.md','4 Fusionopolis Way.m4a','4 Fusionopolis Way 2.m4a')
foreach ($item in $sources) {
    $resolvedSource = [IO.Path]::GetFullPath($item.Source).TrimEnd('\')
    if ($backup.Equals($resolvedSource,[StringComparison]::OrdinalIgnoreCase) -or
        $backup.StartsWith($resolvedSource+'\',[StringComparison]::OrdinalIgnoreCase)) {
        throw 'BackupRoot must be outside every source directory; use a separate drive/folder.'
    }
    Write-Host ('{0}: {1} -> {2}' -f $(if (Test-Path -LiteralPath $item.Source) {'COPY'} else {'MISSING'}),$item.Source,([IO.Path]::Combine($backup, $item.Relative)))
}
foreach ($name in $meetings) {
    $path = Join-Path $homePath ('Downloads\'+$name)
    Write-Host ('{0}: {1} -> MeetingSources' -f $(if (Test-Path -LiteralPath $path) {'COPY'} else {'MISSING'}),$path)
}
if (-not $Execute) {
    Write-Host 'PLAN ONLY: no files created or copied. Close Codex, Besiege and experiment runners before using -Execute.'
    Write-Host 'This private backup includes credentials and chat history. Use an encrypted personal drive; do not upload it to GitHub.'
    exit 0
}

$busy = @(Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match '^(Codex|Besiege|python|pythonw)$' })
if ($busy.Count -gt 0) {
    throw ('Close Codex, Besiege and Python runners before the cold backup. Matching process IDs: '+(($busy | ForEach-Object Id) -join ', '))
}
if (Test-Path -LiteralPath $backup) { throw 'Use a NEW BackupRoot so an earlier backup cannot be overwritten.' }
if (-not (Test-Path -LiteralPath ([IO.Path]::GetPathRoot($backup)))) { throw 'The backup drive is not connected.' }
if (-not (Test-Path -LiteralPath $project -PathType Container)) { throw 'Project source missing.' }
New-Item -ItemType Directory -Path $backup | Out-Null
$receipt = [ordered]@{started_utc=[DateTime]::UtcNow.ToString('o'); computer=$env:COMPUTERNAME; sources=@(); meeting_files=@(); status='copying'}
$logPath = Join-Path $backup 'robocopy.log'
try {
    foreach ($item in $sources) {
        if (-not (Test-Path -LiteralPath $item.Source -PathType Container)) {
            $receipt.sources += @{source=$item.Source; destination=$item.Relative; status='missing'}
            continue
        }
        $destination = Join-Path $backup $item.Relative
        & robocopy $item.Source $destination /E /XJ /COPY:DAT /DCOPY:DAT /R:2 /W:2 /NP /NFL /NDL /TEE "/LOG+:$logPath"
        $copyCode = $LASTEXITCODE
        $receipt.sources += @{source=$item.Source; destination=$item.Relative; robocopy_exit=$copyCode}
        if ($copyCode -ge 8) { throw ('Robocopy failed for '+$item.Source+' (exit '+$copyCode+'). Preserve this partial backup and inspect robocopy.log.') }
    }
    $meetingDest = Join-Path $backup 'MeetingSources'
    New-Item -ItemType Directory -Path $meetingDest | Out-Null
    foreach ($name in $meetings) {
        $sourceFile = Join-Path $homePath ('Downloads\'+$name)
        if (Test-Path -LiteralPath $sourceFile -PathType Leaf) {
            Copy-Item -LiteralPath $sourceFile -Destination (Join-Path $meetingDest $name)
            $receipt.meeting_files += @{source=$sourceFile; destination=('MeetingSources\'+$name); status='copied'}
        } else { $receipt.meeting_files += @{source=$sourceFile; status='missing'} }
    }
    $receipt.status='copied_not_content_hash_verified'
    Write-Host 'Copy completed. Check receipt.json and robocopy.log; keep the original laptop unchanged until restore verification.'
} catch {
    $receipt.status='failed'; $receipt.error=$_.Exception.Message
    throw
} finally {
    $receipt.finished_utc=[DateTime]::UtcNow.ToString('o')
    $receipt | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $backup 'receipt.json') -Encoding UTF8
}
