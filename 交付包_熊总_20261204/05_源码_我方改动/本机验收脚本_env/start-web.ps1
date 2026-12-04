#Requires -Version 5.1
<#
  起本地站点（PHP 内置服务器 + router.php 模拟伪静态）。
  只监听 127.0.0.1，外部访问不到。
#>

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '_common.ps1')

$cfg = Get-AtsConfig
$rt  = $cfg.runtime
$repoRoot = Split-Path $PSScriptRoot -Parent
$docRoot  = Join-Path $repoRoot $cfg.site.webRoot
$router   = Join-Path $PSScriptRoot 'router.php'
$pidFile  = Get-AtsPidFile -Config $cfg -Name 'php-web'
$baseUrl  = $cfg.site.baseUrl

if (-not (Test-Path -LiteralPath $rt.phpExe)) { throw "找不到 PHP：$($rt.phpExe)" }
if (-not (Test-Path -LiteralPath $docRoot))   { throw "找不到站点目录：$docRoot" }
if (-not (Test-Path -LiteralPath (Join-Path $docRoot 'wp-config.php'))) {
    Write-Host "[中止] 站点目录里没有 wp-config.php。" -ForegroundColor Red
    Write-Host "       本地配置由 env\restore.ps1 生成；模板在 env\wp-config.local.template.php。" -ForegroundColor Red
    exit 1
}
if (-not (Test-AtsPort -TargetHost '127.0.0.1' -Port $rt.dbPort)) {
    Write-Host "[提醒] 数据库没在跑（端口 $($rt.dbPort)），页面会报数据库连接错误。先跑 .\start-db.ps1" -ForegroundColor Yellow
}

$running = Read-AtsPid -Path $pidFile
if ((Test-AtsProcess -ProcessId $running -ExpectedName 'php')) {
    Write-Host "[跳过] 站点已在运行（PID $running）→ $baseUrl" -ForegroundColor Yellow
    exit 0
}
if ($running -gt 0) { Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue }

if (Test-AtsPort -TargetHost '127.0.0.1' -Port $cfg.site.port) {
    $owners = Get-AtsPortOwners -Port $cfg.site.port
    Write-Host "[中止] 端口 $($cfg.site.port) 已被占用（PID: $owners），但不是本脚本启动的。" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path -LiteralPath $rt.runDir)) {
    New-Item -ItemType Directory -Path $rt.runDir -Force | Out-Null
}
$outLog = Join-Path $rt.runDir 'web-out.log'
$errLog = Join-Path $rt.runDir 'web-err.log'

$argList = @('-c', $rt.phpIni, '-S', "$($cfg.site.bindHost):$($cfg.site.port)", '-t', $docRoot, $router)

Write-Host "启动站点：$($cfg.site.bindHost):$($cfg.site.port)（根目录 $docRoot）" -ForegroundColor Cyan
$proc = Start-Process -FilePath $rt.phpExe -ArgumentList $argList `
    -WorkingDirectory $docRoot `
    -RedirectStandardOutput $outLog `
    -RedirectStandardError $errLog `
    -PassThru -WindowStyle Hidden

Write-AtsPid -Path $pidFile -ProcessId $proc.Id

if (-not (Wait-AtsPort -TargetHost '127.0.0.1' -Port $cfg.site.port -Seconds 30)) {
    Write-Host "[失败] 30 秒内端口 $($cfg.site.port) 没有起来" -ForegroundColor Red
    Show-AtsTail -Path $errLog -Lines 25
    exit 1
}

try {
    $resp = Invoke-WebRequest -Uri "$baseUrl/" -UseBasicParsing -TimeoutSec 30
    if ($resp.StatusCode -eq 200) {
        Write-Host "[OK] 站点就绪：$baseUrl（HTTP 200，$($resp.RawContentLength) 字节）" -ForegroundColor Green
        exit 0
    }
    Write-Host "[异常] 首页返回 $($resp.StatusCode)" -ForegroundColor Red
    exit 1
} catch {
    Write-Host "[异常] 首页请求失败：$($_.Exception.Message)" -ForegroundColor Red
    Show-AtsTail -Path $errLog -Lines 25
    exit 1
}
