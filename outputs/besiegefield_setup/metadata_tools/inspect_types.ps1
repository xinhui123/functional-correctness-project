
$ErrorActionPreference='Stop'
[Reflection.Assembly]::LoadFrom((Join-Path $PSScriptRoot 'Mono.Cecil.dll')) | Out-Null
$game='C:\Users\dujw\Downloads\Besiegev1.90-25333\Besiegev1.90-25333\Besiege_Data\Managed'
foreach ($file in @('Assembly-CSharp.dll','Assembly-CSharp-firstpass.dll')) {
 $assembly=[Mono.Cecil.AssemblyDefinition]::ReadAssembly((Join-Path $game $file))
 foreach ($type in $assembly.MainModule.Types) {
  if ($type.FullName -match '^(Modding.Events|StatMaster|Machine|LevelEntity|LevelEntityBehaviour|LevelManager|LevelProgressTracker|PlayerMachine|BlockBehaviour)$' -or $type.FullName -match 'Level.*(Win|Progress)|Win.*Level') {
   Write-Output ('TYPE '+$type.FullName)
   foreach ($field in $type.Fields) { Write-Output (' FIELD '+$field.FieldType.FullName+' '+$field.Name) }
   foreach ($property in $type.Properties) { Write-Output (' PROP '+$property.PropertyType.FullName+' '+$property.Name) }
   foreach ($event in $type.Events) { Write-Output (' EVENT '+$event.EventType.FullName+' '+$event.Name) }
   foreach ($method in $type.Methods) { if ($method.Name -match 'Win|Progress|Block|Goal|Active|Simulat|Entity|Level') { Write-Output (' METHOD '+$method.FullName) } }
  }
 }
}
