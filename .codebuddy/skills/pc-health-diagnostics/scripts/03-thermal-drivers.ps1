# 维度 3 温度 + 维度 4 驱动
# 只读：CIM/WMI 查询 + stdout 输出。
# 硬规则：传感器读不到就输出 UNAVAILABLE，绝不填任何数值。

Write-Output '=== [3] THERMAL ==='
$zones = @(Get-CimInstance -Namespace root/WMI -ClassName MSAcpi_ThermalZoneTemperature -ErrorAction SilentlyContinue)
if($zones.Count -eq 0){
  Write-Output 'UNAVAILABLE: MSAcpi_ThermalZoneTemperature returned no data. Windows does not expose thermal sensors on this machine.'
  Write-Output 'NO TEMPERATURE NUMBERS IN THIS REPORT. Optional manual check: HWiNFO64 or Lenovo Vantage (third-party, not installed by this skill).'
} else {
  foreach($z in $zones){
    $k = [math]::Round(($z.CurrentTemperature/10) - 273.15, 1)
    Write-Output ("{0} = {1} C (measured)" -f $z.InstanceName, $k)
  }
}

Write-Output ''
Write-Output '=== [4] DRIVERS / DEVICE HEALTH ==='
Write-Output '--- SMART failure prediction ---'
$smart = @(Get-CimInstance -Namespace root/WMI -ClassName MSStorageDriver_FailurePredictStatus -ErrorAction SilentlyContinue)
if($smart.Count -eq 0){ Write-Output 'UNAVAILABLE: MSStorageDriver_FailurePredictStatus returned no data (no SMART prediction exposed).' }
else { $smart | Select-Object InstanceName,PredictFailure,Reason | Format-Table -AutoSize }

Write-Output '--- devices with problems (ConfigManagerErrorCode != 0) ---'
$bad = @(Get-CimInstance Win32_PnPEntity | Where-Object { $_.ConfigManagerErrorCode -ne 0 })
if($bad.Count -eq 0){ Write-Output 'none' }
else {
  $bad | Select-Object Name,ConfigManagerErrorCode,Status,PNPClass | Format-Table -AutoSize
  Write-Output 'Codes: 22 = disabled, 28 = driver not installed, 31 = driver failed to load. Empty Name usually means a hidden/leftover virtual device.'
}

Write-Output '--- display driver versions ---'
Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion,DriverDate,VideoProcessor | Format-Table -AutoSize

Write-Output '--- battery ---'
$batt = @(Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue)
if($batt.Count -eq 0){ Write-Output 'UNAVAILABLE: no battery reported (desktop or WMI not exposed).' }
else { $batt | Select-Object Name,EstimatedChargeRemaining,BatteryStatus,DesignCapacity,FullChargeCapacity | Format-Table -AutoSize }

Write-Output '--- BIOS / OS build (for update-age judgement) ---'
Get-CimInstance Win32_BIOS | Select-Object SMBIOSBIOSVersion,ReleaseDate | Format-List
Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,BuildNumber | Format-List
