# verify_caches.ps1 - check cache dir existence + C free space
$dirs = @('npm-cache','uv\cache','pnpm\store','pip\Cache')
foreach($p in $dirs){
  $f = Join-Path $env:USERPROFILE ('AppData\Local\'+$p)
  if(Test-Path $f){
    $s = (Get-ChildItem $f -Recurse -Force -EA SilentlyContinue | Measure-Object Length -Sum).Sum
    Write-Output ("EXISTS: "+$p+" = "+[math]::Round($s/1MB,1)+" MB")
  } else {
    Write-Output ("GONE: "+$p)
  }
}
$c = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
Write-Output ("C Free="+[math]::Round($c.FreeSpace/1GB,2)+"GB ("+[math]::Round($c.FreeSpace/$c.Size*100,1)+"%)")
