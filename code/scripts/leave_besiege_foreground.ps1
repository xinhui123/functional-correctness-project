# Restore a single open game once. Never simulate user activity or change lock policies.
[CmdletBinding()]
param([switch]$KeepAwake)

$ErrorActionPreference = 'Stop'
if (-not ('BesiegeSessionInfo' -as [type])) {
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class BesiegeSessionInfo {
    [DllImport("wtsapi32.dll", SetLastError = true)]
    static extern bool WTSQuerySessionInformationW(IntPtr server, int id, int infoClass, out IntPtr output, out int size);
    [DllImport("wtsapi32.dll")] static extern void WTSFreeMemory(IntPtr p);
    public static int LockFlag(int session) {
        IntPtr buf;
        int bytes;
        if (!WTSQuerySessionInformationW(IntPtr.Zero,session,25,out buf,out bytes)) return -1;
        try {
            // Windows 10/11 WTSINFOEXW, level 1. Data starts at 8-byte alignment.
            if (bytes < 20 || Marshal.ReadInt32(buf)!=1 || Marshal.ReadInt32(buf,8)!=session) return -1;
            return Marshal.ReadInt32(buf,16);
        } finally { WTSFreeMemory(buf); }
    }
}
"@
}
$sessionId = (Get-Process -Id $PID).SessionId
$flag = [BesiegeSessionInfo]::LockFlag($sessionId)
if ($flag -eq 0) {throw 'Windows reports this session is locked. Use the normal interactive sign-in.'}
if ($flag -ne 1) {throw 'Could not confirm this session is unlocked.'}
Write-Output "Session $sessionId is unlocked."

$game = @(Get-Process -Name Besiege | Where-Object {
    $_.SessionId -eq $sessionId -and $_.MainWindowHandle -ne 0 -and $_.MainWindowTitle.Trim() -eq 'Besiege'
})
if ($game.Count -ne 1) {throw 'Expected exactly one visible Besiege session'}
if (-not ('BesiegeWindowCheck' -as [type])) {
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class BesiegeWindowCheck {
 [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
 [DllImport("user32.dll")] public static extern bool ShowWindowAsync(IntPtr h, int cmd);
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
}
"@
}
$handle = $game[0].MainWindowHandle
if ([BesiegeWindowCheck]::IsIconic($handle)){ [void][BesiegeWindowCheck]::ShowWindowAsync($handle,9); Start-Sleep -Milliseconds 400 }
if ([BesiegeWindowCheck]::GetForegroundWindow() -ne $handle) { [void][BesiegeWindowCheck]::SetForegroundWindow($handle); Start-Sleep -Milliseconds 250 }
if ([BesiegeWindowCheck]::GetForegroundWindow() -ne $handle) { [void](New-Object -ComObject WScript.Shell).AppActivate($game[0].Id); Start-Sleep -Milliseconds 250 }
if ([BesiegeWindowCheck]::GetForegroundWindow() -ne $handle) {throw 'Windows did not confirm Besiege in the foreground'}
Write-Output "Besiege foreground verified, PID $($game[0].Id)"

if ($KeepAwake) {
    $repo = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..')).Path
    $gameId = $game[0].Id
    $log = Join-Path $repo "outputs\besiege_awake_$gameId.log"
    $stop = Join-Path $repo 'outputs\STOP_BESIEGE_AWAKE'
    if (Test-Path -LiteralPath $stop) { throw "Stop file present at $stop" }
    $pattern = 'besiege_awake\.py"?\s+' + $gameId + '\s+'
    $running = Get-CimInstance -ClassName Win32_Process -Filter "Name='python.exe'" |
        Where-Object { $_.SessionId -eq $sessionId -and $_.CommandLine -match $pattern }
    if (-not $running) {
        $python = Join-Path $repo 'baseline\BuildArena\.venv\Scripts\python.exe'
        [void][IO.Directory]::CreateDirectory((Split-Path -Parent $log))
        $arguments = @('-B','-u','.\code\scripts\besiege_awake.py',"$gameId",$handle.ToString())
        $helper = Start-Process -WindowStyle Hidden -FilePath $python -WorkingDirectory $repo -ArgumentList $arguments -PassThru -RedirectStandardOutput $log -RedirectStandardError "$log.err"
        for ($n=0; $n -lt 40; $n++) {
            if ($helper.HasExited) { throw "Power request stopped. See $log.err" }
            if ((Get-Content -LiteralPath $log -Tail 1 -ErrorAction SilentlyContinue) -eq "ACTIVE game $gameId") { break }
            Start-Sleep -Milliseconds 250
        }
    }
    if ((Get-Content -LiteralPath $log -Tail 1) -ne "ACTIVE game $gameId") { throw 'Power request unconfirmed' }
    Write-Output "Display and system power request active for Besiege PID $gameId. Windows lock policies still apply."
}
if ([BesiegeWindowCheck]::GetForegroundWindow() -ne $handle) { throw 'Foreground changed before handoff' }
if ([BesiegeSessionInfo]::LockFlag($sessionId) -ne 1) { throw 'Session is no longer confirmed unlocked' }
