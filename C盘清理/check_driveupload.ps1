# check_driveupload.ps1 - read-only safety check before deleting Google Drive upload temp cache
$p='D:\MyData\Download\.tmp.driveupload'
if(-not (Test-Path $p)){ Write-Output 'absent'; exit }
$files=Get-ChildItem $p -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer }
$now=Get-Date
$newest=($files | Sort-Object LastWriteTime -Descending | Select-Object -First 1)
$recent7=($files | Where-Object { ($now-$_.LastWriteTime).TotalDays -lt 7 }).Count
$recent1=($files | Where-Object { ($now-$_.LastWriteTime).TotalDays -lt 1 }).Count
$s=($files|Measure-Object Length -Sum).Sum
Write-Output ("total files: "+$files.Count)
Write-Output ("size: "+[math]::Round($s/1GB,2)+" GB")
Write-Output ("newest modified: "+$newest.LastWriteTime)
Write-Output ("modified <7d: "+$recent7)
Write-Output ("modified <1d: "+$recent1)
Write-Output ("now: "+$now)
