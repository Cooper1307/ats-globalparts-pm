# delete_bak.ps1 - FINAL step (authorized 2026-11-14 after app verification passed)
# Permanently delete C:\Users\Lenovo\.workbuddy.bak and .accio.bak to free ~5GB on C.
# Gate: junctions healthy + every file in .bak exists in the D copy. Rollback script exists if needed.
$ErrorActionPreference='Stop'
$base='C:\Users\Lenovo'
$droot='D:\AppData'
$names=@('.workbuddy','.accio')
function Abort($msg){ Write-Output ('ABORT: '+$msg); exit 1 }

$cb=@(Get-Process -EA SilentlyContinue | Where-Object { $_.ProcessName -like 'CodeBuddy*' })
if($cb.Count -eq 0){ Abort 'CodeBuddy CN.exe gone - session unsafe' }
Write-Output ("CodeBuddy CN.exe alive: "+$cb.Count)

Write-Output '=== gate: junction health + .bak fully covered by D copy ==='
foreach($n in $names){
  $link=Join-Path $base $n
  $bak=$link+'.bak'
  $dst=Join-Path $droot $n
  $li=Get-Item $link -Force
  if($li.LinkType -ne 'Junction'){ Abort ($link+' is not a junction') }
  $tgt=($li.Target -join ',')
  if($tgt -notlike ('*'+$dst+'*')){ Abort ('junction target unexpected: '+$tgt) }
  if(-not (Test-Path $bak)){ Abort ('backup missing: '+$bak) }
  $bi=Get-Item $bak -Force
  if($bi.Attributes -band [System.IO.FileAttributes]::ReparsePoint){ Abort ($bak+' is a reparse point') }
  if(-not (Test-Path $dst)){ Abort ('D copy missing: '+$dst) }

  $bRel=@(Get-ChildItem $bak -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer } | ForEach-Object { $_.FullName.Substring($bak.Length) })
  $dRel=@(Get-ChildItem $dst -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer } | ForEach-Object { $_.FullName.Substring($dst.Length) })
  $missing=@(Compare-Object $bRel $dRel | Where-Object { $_.SideIndicator -eq '<=' } | Select-Object -ExpandProperty InputObject)
  Write-Output ($n+": bak_files="+$bRel.Count+" d_files="+$dRel.Count+" bak_only="+$missing.Count+" | junction="+$tgt)
  if($missing.Count -gt 0){ $missing | Select-Object -First 10 | ForEach-Object { Write-Output ("   NOT IN D: "+$_) }; Abort ($n+' has files not present in D copy') }
}

$cv0=(Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'").FreeSpace
Write-Output '=== deleting backups ==='
foreach($n in $names){
  $bak=(Join-Path $base $n)+'.bak'
  $files=Get-ChildItem $bak -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer }
  $del=0;$skip=0;$bytes=0
  foreach($f in $files){ try{ [System.IO.File]::Delete($f.FullName); $del++; $bytes+=$f.Length }catch{ $skip++ } }
  Get-ChildItem $bak -Recurse -Force -EA SilentlyContinue | Where-Object { $_.PSIsContainer } | Sort-Object {($_.FullName -split '\\').Count} -Descending | ForEach-Object { try{ [System.IO.Directory]::Delete($_.FullName) }catch{} }
  try{ [System.IO.Directory]::Delete($bak) }catch{}
  $still=Test-Path $bak
  Write-Output ($n+".bak: deleted="+$del+" skipped(locked)="+$skip+" freed="+[math]::Round($bytes/1GB,2)+"GB  stillExists="+$still)
}

Write-Output '=== final state ==='
foreach($n in $names){
  $li=Get-Item (Join-Path $base $n) -Force
  Write-Output ($n+": LinkType="+$li.LinkType+" Target="+($li.Target -join ',')+" bakExists="+(Test-Path ((Join-Path $base $n)+'.bak')))
}
$cv1=(Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'").FreeSpace
$dv=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='D:'"
Write-Output ("C Free before="+[math]::Round($cv0/1GB,2)+"GB  after="+[math]::Round($cv1/1GB,2)+"GB  delta=+"+[math]::Round(($cv1-$cv0)/1GB,2)+"GB")
Write-Output ("D Free="+[math]::Round($dv.FreeSpace/1GB,2)+"GB")
