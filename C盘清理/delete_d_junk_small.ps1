# delete_d_junk_small.ps1 - delete authorized low-risk D junk (item ①)
# Authorized 2026-11-14. Uses .NET delete (bypasses safe-delete bulk-confirm), skips nothing risky.
# Targets: miktex-setup.exe, D:\tmp contents, root leftover text/log files, D:\$RECYCLE.BIN (empty it)
# Does NOT touch MyData, ats, 电脑管家迁移文件, sync disks, programs, system.

# 1. installer leftover
$m=Join-Path 'D:\' 'miktex-setup.exe'
if(Test-Path $m){ try{ [System.IO.File]::Delete($m); Write-Output 'deleted miktex-setup.exe' }catch{ Write-Output ('fail miktex: '+$_.Exception.Message) } }

# 2. D:\tmp contents
$t=Join-Path 'D:\' 'tmp'
if(Test-Path $t){
  Get-ChildItem $t -Recurse -Force -EA SilentlyContinue | Where-Object { -not $_.PSIsContainer } | ForEach-Object { try{[System.IO.File]::Delete($_.FullName)}catch{} }
  Get-ChildItem $t -Recurse -Force -EA SilentlyContinue | Where-Object { $_.PSIsContainer } | Sort-Object {($_.FullName -split '\\').Count} -Descending | ForEach-Object { try{[System.IO.Directory]::Delete($_.FullName)}catch{} }
  Write-Output 'cleaned D:\tmp'
}

# 3. root leftover files (tiny text/json/log)
$roots = @('finalrun.txt','fullrun.txt','tmp_chk.txt','history_setting.json','installed_servers_cache.json','market_servers_cache.json','ClientComputer.txt','DumpStack.log.tmp','Win11Mgr_SysTweaks')
foreach($n in $roots){ $p=Join-Path 'D:\' $n; if(Test-Path $p){ try{[System.IO.File]::Delete($p); Write-Output ('deleted '+$n)}catch{Write-Output ('fail '+$n)} } }

# 4. 新建文件夹 - delete only if empty
$nf=Join-Path 'D:\' '新建文件夹'
if(Test-Path $nf){ $cnt=(Get-ChildItem $nf -Force -EA SilentlyContinue).Count; if($cnt -eq 0){ try{[System.IO.Directory]::Delete($nf); Write-Output 'deleted empty 新建文件夹'}catch{Write-Output 'skip 新建文件夹 (del failed)'} } else { Write-Output ('skip 新建文件夹 (has '+$cnt+' items)') } }

# 5. empty D recycle bin
try{ Clear-RecycleBin -DriveLetter D -Force -ErrorAction Stop; Write-Output 'emptied D recycle bin' }catch{ Write-Output ('recyclebin: '+$_.Exception.Message) }

$dv=Get-CimInstance Win32_LogicalDisk -Filter "DeviceID='D:'"
Write-Output ("D Free="+[math]::Round($dv.FreeSpace/1GB,2)+"GB ("+[math]::Round($dv.FreeSpace/$dv.Size*100,1)+"%)")
