# rollback_swap.ps1 - NOT EXECUTED. Only run if app verification after the swap FAILS.
# Restores: delete the two junctions (link only, D data untouched) and rename .bak back to original names.
# Prerequisite: close WorkBuddy / Accio again before running (open handles block rename). Do NOT close CodeBuddy CN.exe.
$ErrorActionPreference='Stop'
$base='C:\Users\Lenovo'
$names=@('.workbuddy','.accio')
$accio=@(Get-Process -EA SilentlyContinue | Where-Object { $_.ProcessName -eq 'Accio' })
$wb=@(Get-Process -EA SilentlyContinue | Where-Object { $_.ProcessName -eq 'WorkBuddy' })
if($accio.Count -gt 0 -or $wb.Count -gt 0){ Write-Output 'ABORT: close Accio/WorkBuddy first'; exit 1 }
foreach($n in $names){
  $src=Join-Path $base $n
  $bak=$src+'.bak'
  $item=Get-Item $src -Force
  if($item.LinkType -ne 'Junction'){ Write-Output ('ABORT: '+$src+' is not a junction, refusing'); exit 1 }
  if(-not (Test-Path $bak)){ Write-Output ('ABORT: backup missing: '+$bak); exit 1 }
}
foreach($n in $names){
  $src=Join-Path $base $n
  $bak=$src+'.bak'
  & cmd /c rmdir "$src"
  if(Test-Path $src){ Write-Output ('ABORT: junction still present: '+$src); exit 1 }
  Rename-Item -Path $bak -NewName $n -ErrorAction Stop
  $item=Get-Item $src -Force
  Write-Output ("restored: "+$src+"  isReparsePoint="+[bool]($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint))
}
Write-Output 'ROLLBACK DONE: C originals restored; D:\AppData copies left intact (harmless)'
$c=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
Write-Output ("C Free="+[math]::Round($c.FreeSpace/1GB,2)+"GB")
