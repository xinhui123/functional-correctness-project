param([switch]$BuildOnly, [string]$GameRoot)
$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
if (-not $GameRoot) {
  $GameRoot = (Get-Content -LiteralPath (Join-Path $projectRoot 'buildarena.local.json') -Raw | ConvertFrom-Json).game_root
}
if (-not $GameRoot -or -not (Test-Path -LiteralPath (Join-Path $GameRoot 'Besiege.exe'))) {
  throw 'Set game_root in buildarena.local.json or pass -GameRoot with your Besiege folder.'
}
$managed = Join-Path $gameRoot 'Besiege_Data\Managed'
$luaAssembly = Join-Path $gameRoot 'Besiege_Data\Mods\LuaScripting\Main.dll'
$source = Join-Path $projectRoot 'code\observer'
$destination = Join-Path $projectRoot 'outputs\observer_build'
New-Item -ItemType Directory -Force -Path $destination | Out-Null
$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$arguments = @('/nologo','/noconfig','/nostdlib+','/target:library','/optimize+',('/out:'+(Join-Path $destination 'BuildArenaObserver.dll')),
  ('/reference:'+(Join-Path $managed 'mscorlib.dll')),('/reference:'+(Join-Path $managed 'System.dll')),
  ('/reference:'+(Join-Path $managed 'System.Core.dll')),
  ('/reference:'+(Join-Path $managed 'UnityEngine.dll')),('/reference:'+(Join-Path $managed 'Assembly-CSharp.dll')),
  ('/reference:'+$luaAssembly),('/reference:'+(Join-Path $managed 'Assembly-CSharp-firstpass.dll')),
  (Join-Path $source 'BuildArenaObserver.cs'))
& $compiler @arguments
if ($LASTEXITCODE -ne 0) { throw 'Observer compilation failed; no game files installed.' }
Copy-Item -LiteralPath (Join-Path $source 'Mod.xml') -Destination $destination
Write-Host ('Built observer: '+$destination)
if (-not $BuildOnly) {
  if (Get-Process -Name Besiege -ErrorAction SilentlyContinue) {
    throw 'Close Besiege normally before updating its observer. The game files have not changed.'
  }
  $target = Join-Path $gameRoot 'Besiege_Data\Mods\BuildArenaObserver'
  if (Test-Path -LiteralPath $target) {
    foreach ($name in @('BuildArenaObserver.dll','Mod.xml')) {
      $existing = Join-Path $target $name
      if ((Test-Path -LiteralPath $existing) -and ((Get-FileHash -LiteralPath $existing).Hash -ne (Get-FileHash -LiteralPath (Join-Path $destination $name)).Hash)) {
        $backup = Join-Path $projectRoot ('outputs\observer_backups\'+(Get-Date -Format 'yyyyMMdd_HHmmss_fff'))
        New-Item -ItemType Directory -Force -Path $backup | Out-Null
        Copy-Item -LiteralPath $existing -Destination $backup
        Write-Host ('Preserved previous observer file in '+$backup)
      }
    }
  }
  New-Item -ItemType Directory -Force -Path $target | Out-Null
  foreach ($name in @('BuildArenaObserver.dll','Mod.xml')) {
    Copy-Item -LiteralPath (Join-Path $destination $name) -Destination $target
  }
  Write-Host 'Installed separate observer. LuaScripting files were not changed. Enable BuildArena Observer in the game mod menu; a game restart may be needed.'
}
