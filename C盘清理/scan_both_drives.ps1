# scan_both_drives.ps1
# READ-ONLY dual-drive junk survey for C: and D:.
# No deletes, no file writes, no config changes. Output goes to stdout only.
$ErrorActionPreference = 'SilentlyContinue'

function Size-Gb($bytes){ if($null -eq $bytes -or $bytes -eq 0){0}else{[math]::Round($bytes/1GB,2)} }
function Size-Mb($bytes){ if($null -eq $bytes -or $bytes -eq 0){0}else{[math]::Round($bytes/1MB,1)} }

function Get-Size($path){
  if(-not (Test-Path $path)){ return 0 }
  $s = (Get-ChildItem $path -Recurse -Force -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
  if($null -eq $s){0}else{$s}
}
function Get-Count($path){
  if(-not (Test-Path $path)){ return 0 }
  (Get-ChildItem $path -Recurse -Force -ErrorAction SilentlyContinue).Count
}
function Get-SizeFilter($path,$filter){
  if(-not (Test-Path $path)){ return 0 }
  $s = (Get-ChildItem $path -Filter $filter -Force -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum
  if($null -eq $s){0}else{$s}
}

$home = $env:USERPROFILE

Write-Output "=== DRIVE SUMMARY ==="
foreach($L in @('C','D')){
  $d = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='${L}:'"
  Write-Output ("{0}: Total={1}GB Used={2}GB Free={3}GB ({4}%)" -f $L, (Size-Gb $d.Size), (Size-Gb ($d.Size-$d.FreeSpace)), (Size-Gb $d.FreeSpace), [math]::Round(($d.FreeSpace/$d.Size)*100,1))
}

# ---- C: breakdown ----
Write-Output "`n=== C: BREAKDOWN ==="
$cUsers   = Get-Size "C:\Users"
$cProgData= Get-Size "C:\ProgramData"
$cD = Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='C:'"
$cUsed = $cD.Size - $cD.FreeSpace
$cOther = $cUsed - $cUsers - $cProgData
if($cOther -lt 0){ $cOther = 0 }
Write-Output ("Users (incl app data/caches)={0}GB" -f (Size-Gb $cUsers))
Write-Output ("ProgramData={0}GB" -f (Size-Gb $cProgData))
Write-Output ("System & Programs (Windows + Program Files + rest)={0}GB [excluded: system/apps]" -f (Size-Gb $cOther))

# ---- C: cleanup candidates ----
Write-Output "`n=== C: CLEANUP CANDIDATES ==="
$cands = @(
  @{p=$env:TEMP; n='%TEMP% user temp'},
  @{p='C:\Windows\Temp'; n='Windows\Temp'},
  @{p="$home\AppData\Local\npm-cache"; n='npm cache'},
  @{p="$home\AppData\Local\uv\cache"; n='uv cache'},
  @{p="$home\AppData\Local\pnpm\store"; n='pnpm store'},
  @{p="$home\AppData\Local\pip\Cache"; n='pip cache'},
  @{p="$home\AppData\Local\Microsoft\Windows\Explorer"; n='thumbnail db dir (thumbcache_*.db)'},
  @{p='C:\Windows\SoftwareDistribution\Download'; n='Windows Update download cache'},
  @{p='C:\ProgramData\Microsoft\Windows\WER'; n='Windows Error Reports (WER)'}
)
foreach($c in $cands){
  $sz = Get-Size $c.p
  $cnt = Get-Count $c.p
  Write-Output ("{0}: {1}MB / {2} files  @ {3}" -f $c.n, (Size-Mb $sz), $cnt, $c.p)
}
$th = Get-SizeFilter "$home\AppData\Local\Microsoft\Windows\Explorer" "thumbcache_*.db"
Write-Output ("thumbcache_*.db only: {0}MB" -f (Size-Mb $th))
$rbC = Get-Size "C:\`$Recycle.Bin"
Write-Output ("Recycle Bin C: {0}GB  @ C:\`$Recycle.Bin" -f (Size-Gb $rbC))

# ---- D: top-level ----
Write-Output "`n=== D: TOP-LEVEL ==="
Get-ChildItem "D:\" -Force | ForEach-Object { $t=if($_.PSIsContainer){'dir'}else{'file'}; "$($_.Name) [$t]" }

# ---- D: junk candidates (sized) ----
Write-Output "`n=== D: JUNK CANDIDATES ==="
$dCands = @(
  @{p='D:\tmp'; n='D:\tmp'},
  @{p='D:\OneDriveTemp'; n='D:\OneDriveTemp'},
  @{p='D:\c'; n='D:\c (suspected C-root mirror)'},
  @{p='D:\$Recycle.Bin'; n='Recycle Bin D'}
)
foreach($c in $dCands){ $sz=Get-Size $c.p; Write-Output ("{0}: {1}GB  @ {2}" -f $c.n, (Size-Gb $sz), $c.p) }
$leftovers = @('finalrun.txt','fullrun.txt','tmp_chk.txt','history_setting.json','installed_servers_cache.json','market_servers_cache.json','Win11Mgr_SysTweaks','ClientComputer.txt','DumpStack.log.tmp','miktex-setup.exe','新建文件夹')
foreach($f in $leftovers){
  $p = "D:\$f"
  if(Test-Path $p){ $it=Get-Item $p -Force; $sz=$it.Length; $t=if($it.PSIsContainer){'dir'}else{'file'}; Write-Output ("{0}: {1}MB [{2}]  @ {3}" -f $f, (Size-Mb $sz), $t, $p) } else { Write-Output ("{0}: (not found)" -f $f) }
}

Write-Output "`n=== D: EXCLUDED REAL DATA (NOT junk) ==="
Write-Output "D:\MyData, D:\atslocal, D:\BaiduSyncdisk, OneDrive, WeChat backup, project data -> excluded, never flagged"
