# Inspect dependencies of the downloaded BesiegeField plugin offline. No game commands.
$ErrorActionPreference='Stop'
$archivePath = '.\outputs\besiegefield_setup\BesiegeField_plugin.zip'
$expected = (Get-Content -Raw -LiteralPath '.\outputs\besiegefield_setup\plugin_download.json' | ConvertFrom-Json).sha256
$actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $archivePath).Hash
if ($actual -ne $expected) { throw 'Plugin archive differs from local download manifest' }
Write-Output "Archive $actual"
$gameRoot = (Get-Content -Raw -LiteralPath .\buildarena.local.json | ConvertFrom-Json).game_root
$gd = Join-Path $gameRoot 'Besiege_Data'
$md = Join-Path $gd 'Managed'
Add-Type -Path (Join-Path $md 'Mono.Cecil.dll')
Add-Type -AssemblyName System.IO.Compression.FileSystem
$archive = [System.IO.Compression.ZipFile]::OpenRead((Resolve-Path -LiteralPath '.\outputs\besiegefield_setup\BesiegeField_plugin.zip').Path)
$entry=$archive.GetEntry('BesiegeField_plugin/BepInEx/plugins/BesiegeAgent_plugin.dll')
$buf=[System.IO.MemoryStream]::new()
$ent=$entry.Open()
$ent.CopyTo($buf)
$ent.Dispose()
$archive.Dispose()
$buf.Position=0
$sha = [System.Security.Cryptography.SHA256]::Create()
$pluginHash = [BitConverter]::ToString($sha.ComputeHash($buf)).Replace('-','')
Write-Output "Plugin $pluginHash"
$sha.Dispose()
$buf.Position=0
$modpkg=[Mono.Cecil.AssemblyDefinition]::ReadAssembly($buf)
$types=$modpkg.MainModule.GetTypes()

foreach($type in $types) {
    foreach($m in $type.Methods) {
        if($m.Name -notin @('OnMessageReceived','StartSimulate','OnWin') -or -not $m.HasBody) { continue }
        $references = $m.Body.Instructions | Where-Object { $_.OpCode.Name -in @('call','callvirt') } | ForEach-Object { "$($_.Operand.DeclaringType.Name).$($_.Operand.Name)" }
        $relevant = $references | Where-Object { $_ -match 'MachineManager|LevelLoader|ToggleSimulate|SendMessageEnQueue|Invoke' }
        Write-Output "$($type.Name).$($m.Name) references $($relevant -join ', ')"
    }
}
if ($modpkg -is [System.IDisposable]) { $modpkg.Dispose() }
$buf.Dispose()
foreach($lv in 0,1) {
    $file = "cogplate_level$lv.blv"
    $candidate = Join-Path $gameRoot "Besiege_Data\CustomLevels\bf30_cogplate_$file"
    $local = (Get-FileHash -LiteralPath ".\baseline\BesiegeField\environments\env_files\cogplate\$file").Hash
    Write-Output "$file $local"
    if(Test-Path -LiteralPath $candidate) {
        if ((Get-FileHash -LiteralPath $candidate).Hash -ne $local) { throw "Level mismatch for $file" }
        Write-Output 'CustomLevels copy matches'
    } else { Write-Warning 'CustomLevels copy unavailable at this path' }
}
