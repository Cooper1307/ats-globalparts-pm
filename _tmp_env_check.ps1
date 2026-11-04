$ErrorActionPreference = 'SilentlyContinue'

Write-Output "=== 系统 ==="
Get-CimInstance Win32_OperatingSystem | Select-Object Caption, Version, BuildNumber, OSArchitecture | Format-List
Write-Output ("PowerShell: " + $PSVersionTable.PSVersion)
Write-Output ("当前用户: " + $env:USERNAME + "  管理员: " + ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator))

Write-Output "=== 运行时 ==="
foreach ($c in @('node','npm','bun','python','python3','git','docker','wsl','uv','pip')) {
  $x = Get-Command $c -ErrorAction SilentlyContinue
  if ($x) {
    $v = ''
    try { $v = (& $c --version 2>&1 | Select-Object -First 1) } catch { $v = '?' }
    Write-Output ("  {0,-8} {1,-40} {2}" -f $c, $x.Source, $v)
  } else {
    Write-Output ("  {0,-8} 未安装" -f $c)
  }
}

Write-Output "=== WSL 发行版 ==="
wsl -l -v 2>&1 | Select-Object -First 8

Write-Output "=== 本地已开的 OpenAI 兼容服务（常见端口） ==="
$ports = 3425, 3000, 3001, 8080, 8000, 11434, 1234, 5000, 8317
foreach ($p in $ports) {
  $conn = Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue
  if ($conn) {
    $proc = Get-Process -Id $conn[0].OwningProcess -ErrorAction SilentlyContinue
    Write-Output ("  端口 {0,-6} PID {1,-7} {2}" -f $p, $conn[0].OwningProcess, $proc.ProcessName)
  }
}

Write-Output "=== 是否已有 new-api / one-api / LiteLLM 类中转 ==="
Get-Process | Where-Object { $_.ProcessName -match 'new-api|one-api|litellm|oneapi|newapi|openai-forward' } | Select-Object Id, ProcessName | Format-Table -AutoSize
Get-ChildItem 'D:\MyData\tools' -Directory -Depth 0 | Select-Object Name | Format-Table -AutoSize

Write-Output "=== 现有 AI 相关环境变量（只看键名） ==="
Get-ChildItem Env: | Where-Object { $_.Name -match 'API_KEY|BASE_URL|OPENAI|ANTHROPIC|PROXY|TOKEN' } | Select-Object -ExpandProperty Name

Write-Output "=== 代理设置 ==="
Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings' | Select-Object ProxyEnable, ProxyServer, ProxyOverride | Format-List
Write-Output ("HTTP_PROXY=" + $env:HTTP_PROXY + "  HTTPS_PROXY=" + $env:HTTPS_PROXY)
