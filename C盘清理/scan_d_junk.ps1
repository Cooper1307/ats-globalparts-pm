# scan_d_junk.ps1 - read-only enumeration of D:\ cleanable candidates (no delete)
$d='D:\'
$small = @('tmp','OneDriveTemp','c','$RECYCLE.BIN')
foreach($n in $small){ $p=Join-Path $d $n; if(Test-Path $p){ $s=(Get-ChildItem $p -Recurse -Force -EA SilentlyContinue|Measure-Object Length -Sum).Sum; Write-Output ("{0} = {1} MB" -f $n,[math]::Round($s/1MB,1)) } else { Write-Output ($n+' = absent') } }
$m=Join-Path $d 'miktex-setup.exe'; if(Test-Path $m){ Write-Output ("miktex-setup.exe = "+[math]::Round((Get-Item $m).Length/1MB,1)+" MB") }
$cdo=Join-Path $d 'CDriveOffload'; if(Test-Path $cdo){ $s=(Get-ChildItem $cdo -Recurse -Force -EA SilentlyContinue|Measure-Object Length -Sum).Sum; Write-Output ("CDriveOffload = "+[math]::Round($s/1GB,2)+" GB") }
$dl=Join-Path $d 'MyData\Download'; if(Test-Path $dl){ $s=(Get-ChildItem $dl -Recurse -Force -EA SilentlyContinue|Measure-Object Length -Sum).Sum; Write-Output ("MyData\Download = "+[math]::Round($s/1GB,2)+" GB") }
Write-Output "--- D top-level (names) ---"
Get-ChildItem $d -Force -EA SilentlyContinue | ForEach-Object { $t=if($_.PSIsContainer){'dir'}else{'file'}; Write-Output ($_.Name+' ['+$t+']') }
$dv=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='D:'"
Write-Output ("D Free="+[math]::Round($dv.FreeSpace/1GB,2)+"GB ("+[math]::Round($dv.FreeSpace/$dv.Size*100,1)+"%)")
