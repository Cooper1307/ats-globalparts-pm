# 维度 1 硬件配置 + 维度 2 系统状态
# 只读：仅 CIM 查询与 stdout 输出，不写文件、不改配置。
# 可独立运行：powershell -NoProfile -ExecutionPolicy Bypass -File 01-hardware-system.ps1

Write-Output '=== [1] HARDWARE ==='
Get-CimInstance Win32_ComputerSystem | Select-Object Manufacturer,Model,SystemType,TotalPhysicalMemory,NumberOfLogicalProcessors | Format-List
Get-CimInstance Win32_Processor | Select-Object Name,NumberOfCores,NumberOfLogicalProcessors,MaxClockSpeed,CurrentClockSpeed,L2CacheSize,L3CacheSize | Format-List

Write-Output '--- physical memory modules ---'
Get-CimInstance Win32_PhysicalMemory | ForEach-Object {
  Write-Output ("{0} | {1} GB | {2} MT/s | {3} | {4}" -f $_.BankLabel, [math]::Round($_.Capacity/1GB,2), $_.ConfiguredClockSpeed, $_.Manufacturer, $_.PartNumber)
}

Write-Output '--- BIOS / baseboard ---'
Get-CimInstance Win32_BIOS | Select-Object Manufacturer,SMBIOSBIOSVersion,ReleaseDate | Format-List
Get-CimInstance Win32_BaseBoard | Select-Object Manufacturer,Product | Format-List

Write-Output '--- display adapters (watch for virtual ones) ---'
Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM,DriverVersion,CurrentHorizontalResolution,CurrentVerticalResolution | Format-Table -AutoSize

Write-Output ''
Write-Output '=== [2] SYSTEM STATE ==='
$os = Get-CimInstance Win32_OperatingSystem
$os | Select-Object Caption,Version,BuildNumber,OSArchitecture,LastBootUpTime,TotalVisibleMemorySize,FreePhysicalMemory,TotalVirtualMemorySize,FreeVirtualMemory | Format-List
Write-Output ("Uptime = " + [math]::Round(((Get-Date) - $os.LastBootUpTime).TotalHours,1) + " hours")
Write-Output ("Physical RAM total = " + [math]::Round($os.TotalVisibleMemorySize/1MB,2) + " GB ; free = " + [math]::Round($os.FreePhysicalMemory/1MB,2) + " GB ; free ratio = " + [math]::Round($os.FreePhysicalMemory/$os.TotalVisibleMemorySize*100,1) + "%")
Write-Output ("Commit (virtual) total = " + [math]::Round($os.TotalVirtualMemorySize/1MB,2) + " GB ; free = " + [math]::Round($os.FreeVirtualMemory/1MB,2) + " GB")

Write-Output '--- active power scheme (query only) ---'
& powercfg /getactivescheme
