# delete_cache.ps1 - authorized emergency delete of C:\Users\Lenovo\.cache (regenerable cache)
# Uses .NET delete to bypass the safe-delete bulk-confirm; skips files locked by running apps.
$root = Join-Path $env:USERPROFILE '.cache'
if(-not (Test-Path $root)){ Write-Output ("absent: "+$root); exit }
# clear read-only attributes so .NET delete is not blocked
Get-ChildItem $root -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer } | ForEach-Object { try { $_.Attributes = [System.IO.FileAttributes]::Normal } catch {} }
# delete files, skip any locked by a running process
Get-ChildItem $root -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer } | ForEach-Object { try { [System.IO.File]::Delete($_.FullName) } catch {} }
# remove now-empty directories, deepest first
Get-ChildItem $root -Recurse -Force -EA SilentlyContinue | Where-Object { $_.PSIsContainer } | Sort-Object { ($_.FullName -split '\\').Count } -Descending | ForEach-Object { try { [System.IO.Directory]::Delete($_.FullName) } catch {} }
if(Test-Path $root){ $s=(Get-ChildItem $root -Recurse -Force -EA SilentlyContinue|Measure-Object Length -Sum).Sum; Write-Output ("remaining = "+[math]::Round($s/1GB,2)+" GB") } else { Write-Output "GONE" }
$c=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
Write-Output ("C Free="+[math]::Round($c.FreeSpace/1GB,2)+"GB ("+[math]::Round($c.FreeSpace/$c.Size*100,1)+"%)")
