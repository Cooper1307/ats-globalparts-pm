# status_check.ps1 - read-only current state for cleanup continuation
$c = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
$d = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='D:'"
Write-Output ("C Free={0}GB ({1}%)  Used={2}GB" -f [math]::Round($c.FreeSpace/1GB,2),[math]::Round($c.FreeSpace/$c.Size*100,1),[math]::Round($c.Size/1GB-$c.FreeSpace/1GB,1))
Write-Output ("D Free={0}GB ({1}%)  Used={2}GB" -f [math]::Round($d.FreeSpace/1GB,2),[math]::Round($d.FreeSpace/$d.Size*100,1),[math]::Round($d.Size/1GB-$d.FreeSpace/1GB,1))
Write-Output "--- migration source sizes (C:\Users\Lenovo) ---"
foreach($n in @('.workbuddy','.accio','.cache','.conda','.config')){
  $p = Join-Path $env:USERPROFILE $n
  if(Test-Path $p){ $s=(Get-ChildItem $p -Recurse -Force -EA SilentlyContinue|Measure-Object Length -Sum).Sum; Write-Output ("{0} = {1} GB" -f $n,[math]::Round($s/1GB,2)) } else { Write-Output ($n+' = absent') }
}
$tgt='D:\CDriveOffload\AppData'
if(Test-Path $tgt){ Write-Output ("D target exists: "+$tgt) } else { Write-Output ("D target absent: "+$tgt) }
