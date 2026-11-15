# delete_cdriveoffload.ps1 - delete D:\CDriveOffload (authorized 2026-11-14)
# Cloud-backed Baidu/Quark offloaded data. Verify it's real files (not a reparse/junction) so we actually free space.
$dv0=(Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='D:'").FreeSpace
$p='D:\CDriveOffload'
if(-not (Test-Path $p)){ Write-Output 'absent'; exit }
$item=Get-Item $p -Force
if($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint){ Write-Output 'WARNING: CDriveOffload is a reparse point (junction/symlink) - deleting may NOT free space' }
$files=Get-ChildItem $p -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer }
$del=0;$skip=0;$delBytes=0
foreach($f in $files){ try{[System.IO.File]::Delete($f.FullName);$del++;$delBytes+=$f.Length}catch{$skip++} }
Get-ChildItem $p -Recurse -Force -EA SilentlyContinue | Where-Object { $_.PSIsContainer } | Sort-Object {($_.FullName -split '\\').Count} -Descending | ForEach-Object { try{[System.IO.Directory]::Delete($_.FullName)}catch{} }
try{[System.IO.Directory]::Delete($p)}catch{}
$dv1=(Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='D:'").FreeSpace
Write-Output ("deleted files: "+$del+"  skipped(locked): "+$skip+"  freed(bytes): "+[math]::Round($delBytes/1GB,2)+" GB")
Write-Output ("D Free before: "+[math]::Round($dv0/1GB,2)+"GB  after: "+[math]::Round($dv1/1GB,2)+"GB  delta: "+[math]::Round(($dv1-$dv0)/1GB,2)+"GB")
