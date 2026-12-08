
[Reflection.Assembly]::LoadFrom((Join-Path $PSScriptRoot 'Mono.Cecil.dll')) | Out-Null
$a=[Mono.Cecil.AssemblyDefinition]::ReadAssembly('C:\Users\dujw\Downloads\Besiegev1.90-25333\Besiegev1.90-25333\Besiege_Data\Managed\Assembly-CSharp.dll')
foreach ($t in $a.MainModule.Types) {
 if ($t.Name -in @('SimulationState','MPTeam','StatMaster','LevelProgressTracker','LevelProgress','CustomLevel','LogicEvent')) {
  Write-Output ('TYPE '+$t.FullName)
  if ($t.Name -in @('SimulationState','MPTeam')) { foreach($f in $t.Fields) {Write-Output ($f.Name+'='+$f.Constant)} }
  else {foreach($m in $t.Methods) {Write-Output ($m.FullName)} }
 }
}
