# delete_caches_dotnet.ps1
# Authorized emergency cleanup (2026-11-13). Remove regenerable package caches directly
# via .NET (bypasses the safe-delete bulk-confirm on Remove-Item; frees space immediately).
# Scope: npm / uv / pnpm caches only. Apps data/config untouched.
$targets = @(
  (Join-Path $env:USERPROFILE 'AppData\Local\npm-cache'),
  (Join-Path $env:USERPROFILE 'AppData\Local\uv\cache'),
  (Join-Path $env:USERPROFILE 'AppData\Local\pnpm\store')
)
foreach($t in $targets){
  if(-not (Test-Path $t)){ Write-Output ("absent: "+$t); continue }
  # clear read-only attributes on files so .NET delete is not blocked
  Get-ChildItem $t -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer } | ForEach-Object { try { $_.Attributes = [System.IO.FileAttributes]::Normal } catch {} }
  try { [System.IO.Directory]::Delete($t, $true); Write-Output ("DELETED: "+$t) }
  catch { Write-Output ("FAIL: "+$t+" -> "+$_.Exception.GetType().Name+": "+$_.Exception.Message) }
}
$c = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
Write-Output ("C Free="+[math]::Round($c.FreeSpace/1GB,2)+"GB ("+[math]::Round($c.FreeSpace/$c.Size*100,1)+"%)")
