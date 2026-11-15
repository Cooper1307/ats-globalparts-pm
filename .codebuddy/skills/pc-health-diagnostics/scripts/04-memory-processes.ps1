# 维度 6 内存占用 + 维度 8 后台程序
# 只读：Get-CimInstance / Get-Process + stdout 输出。刻意限流：进程只取 Top 25。

Write-Output '=== [6] MEMORY PRESSURE ==='
$os = Get-CimInstance Win32_OperatingSystem
Write-Output ("Physical: total {0} GB, free {1} GB ({2}%)" -f [math]::Round($os.TotalVisibleMemorySize/1MB,2), [math]::Round($os.FreePhysicalMemory/1MB,2), [math]::Round($os.FreePhysicalMemory/$os.TotalVisibleMemorySize*100,1))
Write-Output ("Commit: total {0} GB, free {1} GB -> committed about {2} GB" -f [math]::Round($os.TotalVirtualMemorySize/1MB,2), [math]::Round($os.FreeVirtualMemory/1MB,2), [math]::Round(($os.TotalVirtualMemorySize-$os.FreeVirtualMemory)/1MB,2))
$commitRatio = ($os.TotalVirtualMemorySize-$os.FreeVirtualMemory)/$os.TotalVisibleMemorySize
Write-Output ("Commit / physical RAM = " + [math]::Round($commitRatio,2) + "x  (>1.5x means heavy paging)")
if($commitRatio -gt 1.5){ Write-Output 'INFERENCE: commit far exceeds physical RAM, so heavy paging is likely. Verify against the disk section: if the pagefile sits on a nearly-full volume, paging becomes the main lag amplifier.' }

Write-Output ''
Write-Output '=== [8] BACKGROUND PROCESSES ==='
$all = @(Get-Process -ErrorAction SilentlyContinue)
Write-Output ("Process count = " + $all.Count)

Write-Output '--- top 25 by working set ---'
Get-Process -ErrorAction SilentlyContinue | Sort-Object WorkingSet64 -Descending | Select-Object -First 25 ProcessName,Id,WorkingSet64,CPU | Format-Table -AutoSize

Write-Output '--- top 15 by cumulative CPU (long-running hogs) ---'
Get-Process -ErrorAction SilentlyContinue | Sort-Object CPU -Descending | Select-Object -First 15 ProcessName,Id,CPU,WorkingSet64 | Format-Table -AutoSize

Write-Output '--- per-process-name memory rollup (top 12) ---'
$all | Group-Object ProcessName | ForEach-Object {
  [PSCustomObject]@{ Name=$_.Name; Count=$_.Count; MemGB=[math]::Round((($_.Group | Measure-Object WorkingSet64 -Sum).Sum)/1GB,2) }
} | Sort-Object MemGB -Descending | Select-Object -First 12 | Format-Table -AutoSize

$mc = @($all | Where-Object { $_.ProcessName -eq 'Memory Compression' })
if($mc.Count -gt 0){
  Write-Output ("Memory Compression resident = " + [math]::Round(($mc | Measure-Object WorkingSet64 -Sum).Sum/1MB,1) + " MB -> Windows is compressing memory, a confirmed sign of RAM pressure.")
} else { Write-Output 'Memory Compression: not present.' }
