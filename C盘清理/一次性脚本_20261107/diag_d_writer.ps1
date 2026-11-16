# diag_d_writer.ps1 - find what is filling D: (runaway writer)
$d='D:\'
$dv=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='D:'"
Write-Output ("D Free="+[math]::Round($dv.FreeSpace/1GB,2)+"GB  Used="+[math]::Round(($dv.Size-$dv.FreeSpace)/1GB,2)+"GB")
foreach($n in @('.tmp.driveupload (under Download)','BaiduSyncdisk','CDriveOffload','AlibabaSupplierData','MyData','atslocal')){
  $p=Join-Path $d $n
  if(Test-Path $p){ $s=(Get-ChildItem $p -Recurse -Force -EA SilentlyContinue|Measure-Object Length -Sum).Sum; Write-Output ($n+' = '+[math]::Round($s/1GB,2)+' GB') } else { Write-Output ($n+' = absent') }
}
