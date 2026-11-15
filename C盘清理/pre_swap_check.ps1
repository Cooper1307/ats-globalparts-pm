# pre_swap_check.ps1 - READ-ONLY gate + final sync before the junction swap. Makes NO changes to C originals.
# Aborts unless: Accio.exe and WorkBuddy.exe are gone, CodeBuddy CN.exe alive, both D copies exactly match sources.

$accio = @(Get-Process -EA SilentlyContinue | Where-Object { $_.ProcessName -eq 'Accio' })
$wb    = @(Get-Process -EA SilentlyContinue | Where-Object { $_.ProcessName -eq 'WorkBuddy' })
$cb    = @(Get-Process -EA SilentlyContinue | Where-Object { $_.ProcessName -like 'CodeBuddy*' })
Write-Output ("Accio.exe="+$accio.Count+"  WorkBuddy.exe="+$wb.Count+"  CodeBuddyCN.exe="+$cb.Count)
if($accio.Count -gt 0){ Write-Output 'ABORT: Accio.exe still running - close it from tray first'; exit }
if($wb.Count -gt 0){ Write-Output 'ABORT: WorkBuddy.exe still running'; exit }
if($cb.Count -eq 0){ Write-Output 'ABORT: CodeBuddy CN.exe gone - session unsafe'; exit }

Write-Output '=== final sync (Accio now closed) ==='
$allMissing = 0
foreach($name in @('.workbuddy','.accio')){
  $src = Join-Path 'C:\Users\Lenovo' $name
  $dst = Join-Path 'D:\AppData' $name
  for($i=1;$i -le 2;$i++){ & robocopy $src $dst /E /XJ /R:1 /W:1 /NFL /NDL /NP | Out-Null }
  $sRel = @(Get-ChildItem $src -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer } | ForEach-Object { $_.FullName.Substring($src.Length) })
  $dRel = @(Get-ChildItem $dst -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer } | ForEach-Object { $_.FullName.Substring($dst.Length) })
  $missing = @(Compare-Object $sRel $dRel | Where-Object { $_.SideIndicator -eq '<=' } | Select-Object -ExpandProperty InputObject)
  $ss=(Get-ChildItem $src -Recurse -Force -EA SilentlyContinue | Measure-Object Length -Sum).Sum
  $ds=(Get-ChildItem $dst -Recurse -Force -EA SilentlyContinue | Measure-Object Length -Sum).Sum
  Write-Output ("{0}: src={1} dst={2} missing={3} | src={4}GB dst={5}GB" -f $name,$sRel.Count,$dRel.Count,$missing.Count,[math]::Round($ss/1GB,2),[math]::Round($ds/1GB,2))
  if($missing.Count -gt 0){ $missing | Select-Object -First 10 | ForEach-Object { Write-Output ("    MISSING "+$_) } }
  $allMissing += $missing.Count
}
if($allMissing -gt 0){ Write-Output 'ABORT: D copies not identical to sources'; exit }

Write-Output '=== path types (must be real dirs, not already junctions) ==='
foreach($name in @('.workbuddy','.accio')){
  $p = Join-Path 'C:\Users\Lenovo' $name
  $item = Get-Item $p -Force
  $isJ = [bool]($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint)
  Write-Output ("C:\Users\Lenovo\"+$name+" isReparsePoint="+$isJ)
  if($isJ){ Write-Output 'ABORT: source is already a junction'; exit }
  $b = $p+'.bak'
  if(Test-Path $b){ Write-Output ('ABORT: backup path already exists: '+$b); exit }
}
$dv=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='D:'"
$cv=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
Write-Output ("D Free="+[math]::Round($dv.FreeSpace/1GB,2)+"GB  C Free="+[math]::Round($cv.FreeSpace/1GB,2)+"GB")
Write-Output 'READY: all gates passed, safe to swap'
