# 支撑维度：蓝屏与系统事件日志证据（近 30 天）
# 只读：Get-WinEvent 与 Get-ChildItem 查询，用 -MaxEvents 限流，不清理任何日志。

Write-Output '=== [SUPPORT] BSOD / UNEXPECTED SHUTDOWN EVIDENCE (last 30 days) ==='
$since = (Get-Date).AddDays(-30)
$bsod = @(Get-WinEvent -FilterHashtable @{LogName='System'; Id=41,1001,6008; StartTime=$since} -MaxEvents 15 -ErrorAction SilentlyContinue)
Write-Output ("BugCheck(1001) / Kernel-Power(41) / unexpected shutdown(6008) events = " + $bsod.Count)
if($bsod.Count -gt 0){ $bsod | Select-Object TimeCreated,Id,ProviderName,LevelDisplayName | Format-Table -AutoSize }
else { Write-Output 'NO BSOD EVIDENCE in the last 30 days.' }

Write-Output '--- dump files ---'
$dumps = @(Get-ChildItem 'C:\Windows\Minidump' -ErrorAction SilentlyContinue)
Write-Output ("Minidump files = " + $dumps.Count)
if($dumps.Count -gt 0){ $dumps | Select-Object -First 20 Name,Length,LastWriteTime | Format-Table -AutoSize }
if(Test-Path 'C:\Windows\MEMORY.DMP'){ $f=Get-Item 'C:\Windows\MEMORY.DMP'; Write-Output ("MEMORY.DMP present = {0} GiB, modified {1}" -f [math]::Round($f.Length/1GB,2), $f.LastWriteTime) }
else { Write-Output 'MEMORY.DMP = absent' }

Write-Output '--- Critical/Error system events (last 30 days, max 25) ---'
$errs = @(Get-WinEvent -FilterHashtable @{LogName='System'; Level=1,2; StartTime=$since} -MaxEvents 25 -ErrorAction SilentlyContinue)
if($errs.Count -eq 0){ Write-Output 'none' }
else {
  $errs | Select-Object TimeCreated,Id,ProviderName,LevelDisplayName | Format-Table -AutoSize
  Write-Output '--- error provider frequency ---'
  $errs | Group-Object ProviderName,Id | Sort-Object Count -Descending | Select-Object -First 10 Count,Name | Format-Table -AutoSize
  Write-Output 'NOTE: Schannel 36871 = TLS handshake failure alert, usually proxy/certificate-chain related. Paired repetitions are NOT evidence of a BSOD or network outage.'
}

Write-Output ''
Write-Output 'ADJUDICATION: with zero BugCheck/41/6008 events AND no dump files, the correct wording is "no BSOD evidence in the last 30 days".'
Write-Output 'Do NOT claim "never crashed": dumps may have been cleared by cleanup tools, or the event may predate the window. Ask the user to recall the date.'
