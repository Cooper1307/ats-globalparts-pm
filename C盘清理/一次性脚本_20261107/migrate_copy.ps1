# migrate_copy.ps1 - STEP 1 of migration: copy (not move) .workbuddy + .accio to D:\AppData
# Safe: reads source only, leaves C originals intact, excludes junctions (/XJ). Two passes to catch locked files.
$srcRoot='C:\Users\Lenovo'
$dstRoot='D:\AppData'
New-Item -ItemType Directory -Force -Path $dstRoot | Out-Null
foreach($name in @('.workbuddy','.accio')){
  $src=Join-Path $srcRoot $name
  $dst=Join-Path $dstRoot $name
  if(-not (Test-Path $src)){ Write-Output ("skip (absent): "+$name); continue }
  for($i=1;$i -le 2;$i++){
    & robocopy $src $dst /E /XJ /R:1 /W:1 /NFL /NDL /NP | Out-Null
  }
  $sc=(Get-ChildItem $src -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer }).Count
  $dc=(Get-ChildItem $dst -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer }).Count
  $ss=(Get-ChildItem $src -Recurse -Force -EA SilentlyContinue | Measure-Object Length -Sum).Sum
  $ds=(Get-ChildItem $dst -Recurse -Force -EA SilentlyContinue | Measure-Object Length -Sum).Sum
  Write-Output ("{0}: src_files={1} dst_files={2} | src={3}GB dst={4}GB" -f $name,$sc,$dc,[math]::Round($ss/1GB,2),[math]::Round($ds/1GB,2))
}
$dv=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='D:'"
$cv=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
Write-Output ("D Free="+[math]::Round($dv.FreeSpace/1GB,2)+"GB  C Free="+[math]::Round($cv.FreeSpace/1GB,2)+"GB")
