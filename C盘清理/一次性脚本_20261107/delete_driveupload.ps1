# delete_driveupload.ps1 - delete Google Drive upload temp cache (authorized 2026-11-14)
# Safety: check showed 0 files modified in last 24h (idle). Use .NET delete, skip any locked file.
$p='D:\MyData\Download\.tmp.driveupload'
if(-not (Test-Path $p)){ Write-Output 'absent'; exit }
$files=Get-ChildItem $p -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer }
$del=0; $skip=0; $delBytes=0
foreach($f in $files){
  try { [System.IO.File]::Delete($f.FullName); $del++; $delBytes+=$f.Length } catch { $skip++ }
}
Get-ChildItem $p -Recurse -Force -EA SilentlyContinue | Where-Object { $_.PSIsContainer } | Sort-Object {($_.FullName -split '\\').Count} -Descending | ForEach-Object { try{[System.IO.Directory]::Delete($_.FullName)}catch{} }
try{[System.IO.Directory]::Delete($p)}catch{}
Write-Output ("deleted files: "+$del+"  skipped(locked): "+$skip+"  freed: "+[math]::Round($delBytes/1GB,2)+" GB")
$dv=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='D:'"
Write-Output ("D Free="+[math]::Round($dv.FreeSpace/1GB,2)+"GB ("+[math]::Round($dv.FreeSpace/$dv.Size*100,1)+"%)")
