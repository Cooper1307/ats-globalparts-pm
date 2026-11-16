# emergency_clean_c_cache.ps1
# Authorized 2026-11-13 emergency cleanup: remove C-drive safe caches to restore write capacity.
# Scope: npm / uv / pnpm / pip package caches + %TEMP% temp files.
# NOT touched: any app data, config, or personal files. Temp files in use are skipped.
$cacheDirs = @(
  "$env:USERPROFILE\AppData\Local\npm-cache",
  "$env:USERPROFILE\AppData\Local\uv\cache",
  "$env:USERPROFILE\AppData\Local\pnpm\store",
  "$env:USERPROFILE\AppData\Local\pip\Cache"
)
foreach($d in $cacheDirs){
  if(Test-Path $d){
    try { Remove-Item $d -Recurse -Force -ErrorAction Stop; Write-Output "REMOVED: $d" }
    catch { Write-Output ("FAIL: $d -> "+$_.Exception.Message) }
  } else { Write-Output "absent: $d" }
}
$tmp=$env:TEMP
Write-Output "--- %TEMP% cleanup ($tmp) ---"
$removed=0; $skip=0
Get-ChildItem $tmp -Force | ForEach-Object {
  try { Remove-Item $_.FullName -Recurse -Force -ErrorAction Stop; $script:removed++ }
  catch { $script:skip++; Write-Output ("locked/skip: "+$_.Name) }
}
Write-Output ("TEMP removed={0} skipped(locked)={1}" -f $removed,$skip)
$c=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
Write-Output ("C Free={0}GB ({1}%)" -f [math]::Round($c.FreeSpace/1GB,2), [math]::Round($c.FreeSpace/$c.Size*100,1))
