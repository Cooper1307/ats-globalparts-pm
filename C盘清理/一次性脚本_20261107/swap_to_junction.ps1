# swap_to_junction.ps1 - transactional migration swap (user chose KEEP backups, verify before delete)
# 2026-11-14: strict mirror -> rename C originals to .bak -> create junctions -> verify. Auto rollback on any failure.
# .bak kept => C space is NOT freed until a later, separately-authorized delete.
$ErrorActionPreference = 'Stop'
$base='C:\Users\Lenovo'
$droot='D:\AppData'
$names=@('.workbuddy','.accio')
$done=@()
function Abort($msg){ Write-Output ('ABORT: '+$msg); exit 1 }

# --- gate 1: processes ---
$accio=@(Get-Process -EA SilentlyContinue | Where-Object { $_.ProcessName -eq 'Accio' })
$wb=@(Get-Process -EA SilentlyContinue | Where-Object { $_.ProcessName -eq 'WorkBuddy' })
$cb=@(Get-Process -EA SilentlyContinue | Where-Object { $_.ProcessName -like 'CodeBuddy*' })
Write-Output ("gate: Accio="+$accio.Count+" WorkBuddy="+$wb.Count+" CodeBuddyCN="+$cb.Count)
if($accio.Count -gt 0 -or $wb.Count -gt 0){ Abort 'apps still running, close Accio/WorkBuddy first' }
if($cb.Count -eq 0){ Abort 'CodeBuddy CN.exe gone - session unsafe' }

# --- gate 2: paths ---
foreach($n in $names){
  $src=Join-Path $base $n; $dst=Join-Path $droot $n; $bak=$src+'.bak'
  if(-not (Test-Path $src)){ Abort ("missing source "+$src) }
  if(-not (Test-Path $dst)){ Abort ("missing D copy "+$dst) }
  if(Test-Path $bak){ Abort ("backup path already exists "+$bak) }
  if((Get-Item $src -Force).Attributes -band [System.IO.FileAttributes]::ReparsePoint){ Abort ("source already a junction "+$src) }
}

# --- strict mirror /MIR so D copy is byte-for-byte identical in file set ---
Write-Output '=== strict mirror ==='
foreach($n in $names){
  $src=Join-Path $base $n; $dst=Join-Path $droot $n
  $s0=@(Get-ChildItem $src -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer })
  if($s0.Count -eq 0){ Abort ("source has 0 files, refusing /MIR for "+$n) }
  & robocopy $src $dst /MIR /XJ /R:1 /W:1 /NFL /NDL /NP | Out-Null
  if($LASTEXITCODE -ge 8){ Abort ("robocopy failed "+$n+" code="+$LASTEXITCODE) }
  $sRel=@(Get-ChildItem $src -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer } | ForEach-Object { $_.FullName.Substring($src.Length) })
  $dRel=@(Get-ChildItem $dst -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer } | ForEach-Object { $_.FullName.Substring($dst.Length) })
  $diff=@(Compare-Object $sRel $dRel)
  Write-Output ($n+": src="+$sRel.Count+" dst="+$dRel.Count+" diff="+$diff.Count)
  if($diff.Count -gt 0){ Abort ("copies not identical for "+$n) }
}

# --- transactional swap ---
Write-Output '=== swap (rename -> junction) ==='
try {
  foreach($n in $names){
    $src=Join-Path $base $n; $dst=Join-Path $droot $n; $bak=$src+'.bak'
    Rename-Item -Path $src -NewName ($n+'.bak') -ErrorAction Stop
    Write-Output ("renamed: "+$src+" -> "+$bak)
    $done += $n
    New-Item -ItemType Junction -Path $src -Target $dst -ErrorAction Stop | Out-Null
    Write-Output ("junction: "+$src+" => "+$dst)
  }
} catch {
  Write-Output ("ERROR: "+$_.Exception.Message)
  Write-Output 'rolling back...'
  foreach($n in $done){
    $src=Join-Path $base $n; $bak=$src+'.bak'
    if(Test-Path $src){ & cmd /c rmdir "$src" 2>&1 | Out-Null }
    if(Test-Path $bak){ Rename-Item -Path $bak -NewName $n -ErrorAction SilentlyContinue }
    Write-Output ("rolled back: "+$n)
  }
  exit 1
}

# --- verify ---
Write-Output '=== verify junctions ==='
foreach($n in $names){
  $src=Join-Path $base $n
  $item=Get-Item $src -Force
  $cnt=@(Get-ChildItem $src -Force -EA SilentlyContinue).Count
  Write-Output ($n+": LinkType="+$item.LinkType+" Target="+($item.Target -join ',')+" topItems="+$cnt)
  if($item.LinkType -ne 'Junction'){ Write-Output ("WARNING: not a junction: "+$src) }
}
$dv=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='D:'"
$cv=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
Write-Output ("D Free="+[math]::Round($dv.FreeSpace/1GB,2)+"GB  C Free="+[math]::Round($cv.FreeSpace/1GB,2)+"GB")
Write-Output 'DONE: backups kept at .workbuddy.bak / .accio.bak; C space NOT freed yet (by user choice)'
