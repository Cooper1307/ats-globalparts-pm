# 维度 9 网络状况
# 只读：网卡/IP/连接查询 + ICMP 探测（不修改系统配置）。

Write-Output '=== [9] NETWORK ==='
Write-Output '--- active adapters ---'
Get-NetAdapter -ErrorAction SilentlyContinue | Where-Object { $_.Status -eq 'Up' } | Select-Object Name,LinkSpeed,MacAddress,InterfaceDescription | Format-Table -AutoSize

Write-Output '--- IP configuration ---'
Get-NetIPConfiguration -ErrorAction SilentlyContinue | Select-Object InterfaceAlias,IPv4Address,IPv4DefaultGateway | Format-List

Write-Output '--- virtual / tunnel adapters (proxy & remote-control stacks) ---'
Get-NetAdapter -ErrorAction SilentlyContinue | Where-Object { $_.InterfaceDescription -match 'TAP|TUN|Virtual|Mihomo|Lets|Wintun' -or $_.Name -match 'Mihomo|Lets|TAP|ZeroTier' } | Select-Object Name,Status,LinkSpeed,InterfaceDescription | Format-Table -AutoSize
Write-Output 'NOTE: stacked TUN/TAP adapters plus proxy clients can add CPU overhead and TLS handshake errors; they do not by themselves mean the link is slow.'

Write-Output '--- established TCP connections ---'
$conn = @(Get-NetTCPConnection -State Established -ErrorAction SilentlyContinue)
Write-Output ("Established connection count = " + $conn.Count)

Write-Output '--- connectivity probe: 223.5.5.5 (2 ICMP packets) ---'
$ok = Test-Connection -ComputerName 223.5.5.5 -Count 2 -Quiet -ErrorAction SilentlyContinue
Write-Output ("Test-Connection reachable = " + $ok)
& ping -n 2 223.5.5.5

Write-Output 'NOTE: judge connectivity by packet loss and RTT, not by Schannel/TLS event noise. This probe sends 2 ICMP packets only.'
