#Requires -Version 5.1
<#
  停本地数据库。
  先尝试正常关机（mariadb-admin shutdown），失败才强制结束进程。
  不认识的进程一律不动。
#>

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '_common.ps1')

$cfg = Get-AtsConfig
$rt  = $cfg.runtime
$pidFile = Get-AtsPidFile -Config $cfg -Name 'mariadb'

$running = Read-AtsPid -Path $pidFile
if (-not (Test-AtsProcess -ProcessId $running -ExpectedName 'mariadbd')) {
    Write-Host "[跳过] 没有本脚本记录的数据库进程在跑" -ForegroundColor Yellow
    Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
    exit 0
}

$adminExe = Join-Path (Split-Path $rt.dbExe -Parent) 'mariadb-admin.exe'
if (Test-Path -LiteralPath $adminExe) {
    $secrets = Get-AtsDotEnv
    $pwd = $secrets['DB_PASSWORD']
    if ($pwd) {
        Write-Host "正常关机中（mariadb-admin shutdown）…" -ForegroundColor Cyan
        & $adminExe --host=127.0.0.1 --port=$($rt.dbPort) --user=$($rt.dbUser) --password=$pwd shutdown 2>$null | Out-Null
        $deadline = (Get-Date).AddSeconds(30)
        while ((Get-Date) -lt $deadline) {
            if (-not (Test-AtsProcess -ProcessId $running -ExpectedName 'mariadbd')) { break }
            Start-Sleep -Milliseconds 500
        }
    }
}

if (Test-AtsProcess -ProcessId $running -ExpectedName 'mariadbd') {
    Write-Host "正常关机未完成，强制结束 PID $running" -ForegroundColor Yellow
    Stop-Process -Id $running -Force -ErrorAction Stop
    Start-Sleep -Seconds 2
}

Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
Write-Host "[OK] 数据库已停止" -ForegroundColor Green
