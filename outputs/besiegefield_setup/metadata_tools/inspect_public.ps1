[Reflection.Assembly]::LoadFrom((Join-Path $PSScriptRoot 'Mono.Cecil.dll')) | Out-Null
$a=[Mono.Cecil.AssemblyDefinition]::ReadAssembly('C:\Users\dujw\Downloads\Besiegev1.90-25333\Besiegev1.90-25333\Besiege_Data\Managed\Assembly-CSharp.dll')
foreach($t in $a.MainModule.Types) {
 if ($t.FullName -like 'Modding.Levels*' -or $t.Name -in @('LevelEntity','EntityController','CustomLevel','LevelEditor')) {
 Write-Output ('TYPE '+$t.FullName)
 foreach($f in $t.Fields) {if($f.IsPublic){Write-Output ('PUBLIC FIELD '+$f.FullName)}}
 foreach($m in $t.Methods) {if($m.IsPublic){Write-Output ('PUBLIC METHOD '+$m.FullName)}}
 }
}
