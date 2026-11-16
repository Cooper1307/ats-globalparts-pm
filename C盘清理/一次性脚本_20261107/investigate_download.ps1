# investigate_download.ps1 - read-only breakdown of D:\MyData\Download (76GB)
# Goal: explain WHY it is 76GB and surface compressible / cleanable candidates. No delete.
$dl=Join-Path 'D:\' 'MyData\Download'
if(-not (Test-Path $dl)){ Write-Output 'absent'; exit }
Write-Output '=== top-level size (GB) ==='
Get-ChildItem $dl -Force -EA SilentlyContinue | ForEach-Object {
  if($_.PSIsContainer){ $s=(Get-ChildItem $_.FullName -Recurse -Force -EA SilentlyContinue|Measure-Object Length -Sum).Sum } else { $s=$_.Length }
  $k=if($_.PSIsContainer){'dir'}else{'file'}
  Write-Output ("{0} [{1}] = {2} GB" -f $_.Name, $k, [math]::Round($s/1GB,3))
}
$tot=(Get-ChildItem $dl -Recurse -Force -EA SilentlyContinue|Measure-Object Length -Sum).Sum
Write-Output ("TOTAL = "+[math]::Round($tot/1GB,2)+" GB")

Write-Output '=== top file types by size (GB, count) ==='
Get-ChildItem $dl -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer } | Group-Object Extension | ForEach-Object { $s=($_.Group|Measure-Object Length -Sum).Sum; [PSCustomObject]@{ext=$_.Name; gb=[math]::Round($s/1GB,2); count=$_.Count} } | Sort-Object gb -Descending | Select-Object -First 15 | ForEach-Object { Write-Output ("{0} = {1} GB ({2} files)" -f $_.ext,$_.gb,$_.count) }

Write-Output '=== largest 15 files (GB) ==='
Get-ChildItem $dl -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer } | Sort-Object Length -Descending | Select-Object -First 15 | ForEach-Object { Write-Output ("{0} = {1} GB" -f $_.FullName,[math]::Round($_.Length/1GB,3)) }
