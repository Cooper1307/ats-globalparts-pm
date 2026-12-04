#Requires -Version 5.1
<#
  起本地数据库（MariaDB，端口 3307）。
  - 已经在跑就跳过，不重复启动
  - 端口被别人占着就报明是谁，不盲目结束进程
  - 起不来把错误日志尾部打出来，不让你只看一句"失败"
#>

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '_common.ps1')

$cfg = Get-AtsConfig
$rt  = $cfg.runtime
$pidFile = Get-AtsPidFile -Config $cfg -Name 'mariadb'

if (-not (Test-Path -LiteralPath $rt.dbExe)) { throw "找不到数据库程序：$($rt.dbExe)" }
if (-not (Test-Path -LiteralPath $rt.dbMyIni)) { throw "找不到配置文件：$($rt.dbMyIni)" }
if (-not (Test-Path -LiteralPath $rt.dbDataDir)) { throw "找不到数据目录：$($rt.dbDataDir)" }

$running = Read-AtsPid -Path $pidFile
if ((Test-AtsProcess -ProcessId $running -ExpectedName 'mariadbd')) {
    Write-Host "[跳过] 数据库已在运行（PID $running，端口 $($rt.dbPort)）" -ForegroundColor Yellow
    exit 0
}
if ($running -gt 0) { Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue }

if (Test-AtsPort -TargetHost '127.0.0.1' -Port $rt.dbPort) {
    $owners = Get-AtsPortOwners -Port $rt.dbPort
    Write-Host "[中止] 端口 $($rt.dbPort) 已被占用（PID: $owners），但不是本脚本启动的。" -ForegroundColor Red
    Write-Host "       先确认那是什么进程。要接管的话：先手动停掉它，再跑本脚本。" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path -LiteralPath $rt.runDir)) {
    New-Item -ItemType Directory -Path $rt.runDir -Force | Out-Null
}
$outLog = Join-Path $rt.runDir 'db-out.log'
$errLog = Join-Path $rt.runDir 'db-err.log'

Write-Host "启动数据库：$($rt.dbExe)" -ForegroundColor Cyan
$proc = Start-Process -FilePath $rt.dbExe `
    -ArgumentList @("--defaults-file=$($rt.dbMyIni)") `
    -RedirectStandardOutput $outLog `
    -RedirectStandardError $errLog `
    -PassThru -WindowStyle Hidden

Write-AtsPid -Path $pidFile -ProcessId $proc.Id

if (Wait-AtsPort -TargetHost '127.0.0.1' -Port $rt.dbPort -Seconds 60) {
    Write-Host "[OK] 数据库就绪：127.0.0.1:$($rt.dbPort)（PID $($proc.Id)）" -ForegroundColor Green
    exit 0
}

Write-Host "[失败] 60 秒内端口 $($rt.dbPort) 没有起来（PID $($proc.Id)）" -ForegroundColor Red
if (-not (Test-AtsProcess -ProcessId $proc.Id -ExpectedName 'mariadbd')) {
    Write-Host "  进程已退出，说明启动参数或数据目录有问题。" -ForegroundColor Red
}
Show-AtsTail -Path $errLog -Lines 25
exit 1
