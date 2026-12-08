param(
  [switch]$BuildOnly,
  [string]$GameRoot='C:\Users\dujw\Downloads\Besiegev1.90-25333\Besiegev1.90-25333'
)
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$game=(Resolve-Path -LiteralPath $GameRoot).Path
if (-not (Test-Path -LiteralPath (Join-Path $game 'Besiege.exe') -PathType Leaf)) {
  throw 'Set -GameRoot to the installation folder containing Besiege.exe.'
}
$managed=Join-Path $game 'Besiege_Data\Managed'
$source=Join-Path $root 'code\besiegefield_monitor'
$output=Join-Path $root 'outputs\besiegefield_setup\monitor_build'
New-Item -ItemType Directory -Force -Path $output | Out-Null
$compiler=Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$arguments=@('/nologo','/noconfig','/nostdlib+','/target:library','/optimize+',('/out:'+(Join-Path $output 'BesiegeFieldMonitor.dll')))
foreach($name in @('mscorlib.dll','System.dll','System.Core.dll','UnityEngine.dll','Assembly-CSharp.dll','Assembly-CSharp-firstpass.dll')) { $arguments+=('/reference:'+(Join-Path $managed $name)) }
$arguments+=('/reference:'+(Join-Path $game 'Besiege_Data\Mods\LuaScripting\Main.dll'))
$arguments+=(Join-Path $source 'BesiegeFieldMonitor.cs')
& $compiler @arguments
if ($LASTEXITCODE -ne 0) { throw 'Monitor compilation failed; nothing installed.' }
Copy-Item -LiteralPath (Join-Path $source 'Mod.xml') -Destination $output
if (-not $BuildOnly) {
  $target=Join-Path $game 'Besiege_Data\Mods\BesiegeFieldMonitor'
  foreach($name in @('BesiegeFieldMonitor.dll','Mod.xml')) {
    $existing=Join-Path $target $name
    if ((Test-Path -LiteralPath $existing) -and (Get-FileHash -LiteralPath $existing).Hash -ne (Get-FileHash -LiteralPath (Join-Path $output $name)).Hash) {
      $backup=Join-Path $root ('outputs\besiegefield_setup\monitor_backups\'+(Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
      New-Item -ItemType Directory -Force -Path $backup | Out-Null
      Copy-Item -LiteralPath $existing -Destination $backup
    }
  }
  New-Item -ItemType Directory -Force -Path $target | Out-Null
  foreach($name in @('BesiegeFieldMonitor.dll','Mod.xml')) { Copy-Item -LiteralPath (Join-Path $output $name) -Destination $target }
  Write-Host 'Installed separate BesiegeField Monitor; existing mods unchanged. Enable it in Mods and restart Besiege.'
}
Write-Host ('Build output: '+$output)
