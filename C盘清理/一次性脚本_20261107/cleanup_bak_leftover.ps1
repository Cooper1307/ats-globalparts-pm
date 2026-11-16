# cleanup_bak_leftover.ps1 - finish the 3 locked files in .accio.bak, report any that remain locked
$bak='C:\Users\Lenovo\.accio.bak'
if(-not (Test-Path $bak)){ Write-Output 'already gone'; exit }
$files=@(Get-ChildItem $bak -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer })
Write-Output ("remaining files: "+$files.Count+"  size: "+[math]::Round((($files|Measure-Object Length -Sum).Sum)/1MB,2)+" MB")
$del=0
foreach($f in $files){
  try{ [System.IO.File]::Delete($f.FullName); $del++ }
  catch{ Write-Output ("LOCKED: "+$f.FullName.Substring($bak.Length)+"  ("+[math]::Round($f.Length/1MB,2)+" MB)") }
}
Write-Output ("deleted this pass: "+$del)
Get-ChildItem $bak -Recurse -Force -EA SilentlyContinue | Where-Object { $_.PSIsContainer } | Sort-Object {($_.FullName -split '\\').Count} -Descending | ForEach-Object { try{ [System.IO.Directory]::Delete($_.FullName) }catch{} }
try{ [System.IO.Directory]::Delete($bak) }catch{}
Write-Output (".accio.bak stillExists="+(Test-Path $bak))
$c=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
Write-Output ("C Free="+[math]::Round($c.FreeSpace/1GB,2)+"GB")
