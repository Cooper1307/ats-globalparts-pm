# delete_uv_and_temp.ps1
# Authorized emergency cleanup (2026-11-13). Remove regenerable caches via .NET,
# skipping any file currently locked by a running process (avoids killing live apps).
# uv cache: delete all contents except the one file locked by another process.
# %TEMP%: delete whatever is not in use; locked items are skipped.
function Clear-TreeSkipLocked($root){
  if(-not (Test-Path $root)){ return }
  Get-ChildItem $root -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer } | ForEach-Object {
    try { [System.IO.File]::Delete($_.FullName) } catch {}
  }
  Get-ChildItem $root -Recurse -Force -EA SilentlyContinue | Where-Object { $_.PSIsContainer } | Sort-Object { $_.FullName.Length } -Descending | ForEach-Object {
    try { [System.IO.Directory]::Delete($_.FullName) } catch {}
  }
}

Write-Output "--- uv cache ---"
Clear-TreeSkipLocked (Join-Path $env:USERPROFILE 'AppData\Local\uv\cache')
Write-Output "--- %TEMP% ---"
Clear-TreeSkipLocked $env:TEMP

# report remaining
$uv = Join-Path $env:USERPROFILE 'AppData\Local\uv\cache'
if(Test-Path $uv){ $s=(Get-ChildItem $uv -Recurse -Force -EA SilentlyContinue|Measure-Object Length -Sum).Sum; Write-Output ("uv cache remaining = "+[math]::Round($s/1MB,1)+" MB") } else { Write-Output "uv cache GONE" }
$tmp=$env:TEMP
if(Test-Path $tmp){ $s=(Get-ChildItem $tmp -Force -EA SilentlyContinue|Measure-Object Length -Sum).Sum; Write-Output ("%TEMP% remaining = "+[math]::Round($s/1MB,1)+" MB") }
$c=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
Write-Output ("C Free="+[math]::Round($c.FreeSpace/1GB,2)+"GB ("+[math]::Round($c.FreeSpace/$c.Size*100,1)+"%)")
