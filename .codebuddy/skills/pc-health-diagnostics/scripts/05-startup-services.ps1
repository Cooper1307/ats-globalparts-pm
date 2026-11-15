# 维度 7 启动项与自动服务
# 只读：CIM 查询与分组统计，不禁用、不修改任何自启项或服务。

Write-Output '=== [7] STARTUP ITEMS ==='
$startup = @(Get-CimInstance Win32_StartupCommand -ErrorAction SilentlyContinue)
Write-Output ("Startup command count = " + $startup.Count)
$startup | Select-Object -First 60 Name,Location,Command | Format-Table -AutoSize

Write-Output '--- duplicate registrations (same Name in multiple locations) ---'
$startup | Group-Object Name | Where-Object { $_.Count -gt 1 } | ForEach-Object {
  Write-Output ("{0} registered {1} times -> {2}" -f $_.Name, $_.Count, (($_.Group.Location | Select-Object -Unique) -join '; '))
}
Write-Output 'NOTE: duplicates are common sources of repeated background writers (e.g. a cloud sync client started 3x).'

Write-Output ''
Write-Output '--- auto-start services ---'
$auto = @(Get-CimInstance Win32_Service | Where-Object { $_.StartMode -eq 'Auto' })
$running = @($auto | Where-Object { $_.State -eq 'Running' })
Write-Output ("Auto services = " + $auto.Count + " ; currently running = " + $running.Count)
Write-Output '--- auto services that are stopped (informational only) ---'
$auto | Where-Object { $_.State -ne 'Running' } | Select-Object -First 20 Name,DisplayName,State | Format-Table -AutoSize

Write-Output ''
Write-Output '=== BOOT-TIME EVIDENCE (read-only event query) ==='
Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-Diagnostics-Performance/Operational'; Id=100} -MaxEvents 5 -ErrorAction SilentlyContinue | Select-Object TimeCreated,Id,Message | Format-List
Write-Output 'If empty: the boot-performance log is not enabled/available -> mark UNAVAILABLE, do not invent a boot duration.'
