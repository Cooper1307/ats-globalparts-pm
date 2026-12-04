#Requires -Version 5.1
<#
  停本地站点。只结束本脚本记录的那个 php 进程。
#>

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '_common.ps1')

$cfg = Get-AtsConfig
$pidFile = Get-AtsPidFile -Config $cfg -Name 'php-web'

$running = Read-AtsPid -Path $pidFile
if (-not (Test-AtsProcess -ProcessId $running -ExpectedName 'php')) {
    Write-Host "[跳过] 没有本脚本记录的站点进程在跑" -ForegroundColor Yellow
    Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
    exit 0
}

Stop-Process -Id $running -ErrorAction Stop
Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
Write-Host "[OK] 站点已停止（PID $running）" -ForegroundColor Green
