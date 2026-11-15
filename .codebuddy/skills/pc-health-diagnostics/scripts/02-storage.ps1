# 维度 5 存储：物理盘/分区映射、容量剩余、卷健康、pagefile 定位、目录联接识别
# 只读：仅 CIM 查询、Get-Item/Get-ChildItem 与 stdout 输出。
# 关键结论：整盘剩余比例（单盘双分区时，跨分区搬数据不改善整机 IO）

Write-Output '=== [5] STORAGE ==='
Write-Output '--- physical disks ---'
$disks = @(Get-CimInstance Win32_DiskDrive | Select-Object Model,MediaType,InterfaceType,Size,Status,Partitions,Index)
$disks | Format-Table -AutoSize
Write-Output ("Physical disk count = " + $disks.Count)
if($disks.Count -eq 1){ Write-Output 'NOTE: ONE physical disk. All volumes share the same IO/GC pressure; moving data between volumes does NOT improve whole-disk performance.' }
foreach($d in $disks){ Write-Output ("Disk#{0} size = {1} GiB" -f $d.Index, [math]::Round($d.Size/1GB,2)) }

Write-Output '--- logical volumes ---'
$vols = @(Get-CimInstance Win32_LogicalDisk | Where-Object { $_.DriveType -eq 3 })
$vols | Select-Object DeviceID,FileSystem,Size,FreeSpace,VolumeName | Format-Table -AutoSize
foreach($v in $vols){
  Write-Output ("{0} size = {1} GiB ; free = {2} GiB ({3}%)" -f $v.DeviceID, [math]::Round($v.Size/1GB,2), [math]::Round($v.FreeSpace/1GB,2), [math]::Round($v.FreeSpace/$v.Size*100,1))
}
$totalFree = ($vols | Measure-Object FreeSpace -Sum).Sum
$totalSize = ($disks | Measure-Object Size -Sum).Sum
if($totalSize -gt 0){ Write-Output ("WHOLE-DISK free (lettered volumes / physical disk) = {0} GiB / {1} GiB = {2}%" -f [math]::Round($totalFree/1GB,2), [math]::Round($totalSize/1GB,2), [math]::Round($totalFree/$totalSize*100,1)) }
Write-Output 'NOTE: ratio covers lettered volumes only; hidden recovery partitions are excluded.'

Write-Output '--- volume health ---'
Get-Volume -ErrorAction SilentlyContinue | Select-Object DriveLetter,FileSystem,HealthStatus,SizeRemaining,Size | Format-Table -AutoSize

Write-Output '--- pagefile allocation (read-only CIM) ---'
Get-CimInstance Win32_PageFileUsage -ErrorAction SilentlyContinue | Select-Object Name,AllocatedBaseSize,CurrentUsage,PeakUsage | Format-Table -AutoSize
Write-Output '--- pagefile.sys files present ---'
foreach($p in @('C:\pagefile.sys','D:\pagefile.sys')){
  if(Test-Path $p){ $f=Get-Item $p -Force; Write-Output ("{0} = {1} GiB" -f $p, [math]::Round($f.Length/1GB,2)) } else { Write-Output ($p + ' = absent') }
}

Write-Output '--- junctions in user profile (read-only attribute check) ---'
foreach($n in @('.workbuddy','.accio','.cache','.conda','.config')){
  $p = Join-Path $env:USERPROFILE $n
  if(Test-Path $p){
    $i = Get-Item $p -Force
    $isJ = [bool]($i.Attributes -band [System.IO.FileAttributes]::ReparsePoint)
    if($isJ){ Write-Output ("{0} = JUNCTION -> {1}" -f $p, ($i.Target -join ',')) } else { Write-Output ($p + " = normal directory") }
  }
}
Write-Output 'SAFETY: deleting a junction requires cmd /c rmdir <link> WITHOUT /s; recursive deletion would erase the target data.'
