#Requires -Version 5.1
<#
  一键体检 —— 看不懂代码也能用。
  只做检查，不改任何东西。全部 PASS 才算环境正常。
  用法：在 env 目录下执行  .\health.ps1
#>

$ErrorActionPreference = 'Continue'
. (Join-Path $PSScriptRoot '_common.ps1')

$cfg = Get-AtsConfig
$rt  = $cfg.runtime
$repoRoot = Split-Path $PSScriptRoot -Parent
$docRoot  = Join-Path $repoRoot $cfg.site.webRoot
$baseUrl  = $cfg.site.baseUrl
$secrets  = Get-AtsDotEnv
$results  = New-Object System.Collections.ArrayList

function Add-Check {
    param([string]$Item, [bool]$Ok, [string]$Detail)
    [void]$results.Add([pscustomobject]@{
        '检查项' = $Item
        '结果'   = $(if ($Ok) { 'PASS' } else { 'FAIL' })
        '说明'   = $Detail
    })
}

Write-Host ""
Write-Host "════ ATS 本地环境体检 ════" -ForegroundColor Cyan

# 1 数据库端口
$dbUp = Test-AtsPort -TargetHost '127.0.0.1' -Port $rt.dbPort
Add-Check '数据库在跑' $dbUp $(if ($dbUp) { "127.0.0.1:$($rt.dbPort)" } else { '未监听，先跑 .\start-db.ps1' })

# 2 站点端口
$webUp = Test-AtsPort -TargetHost '127.0.0.1' -Port $cfg.site.port
Add-Check '站点在跑' $webUp $(if ($webUp) { "127.0.0.1:$($cfg.site.port)" } else { '未监听，先跑 .\start-web.ps1' })

# 3 四个页面
if ($webUp) {
    $urls = @(
        @{ Path = '/';           Name = '首页' },
        @{ Path = '/shop/';      Name = '商品列表' },
        @{ Path = '/wp-login.php'; Name = '后台登录页' },
        @{ Path = '/wp-json/';   Name = '站点接口' }
    )
    foreach ($u in $urls) {
        $url = $baseUrl + $u.Path
        try {
            $r = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 30
            Add-Check "$($u.Name) 可访问" ($r.StatusCode -eq 200) "HTTP $($r.StatusCode)，$($r.RawContentLength) 字节"
        } catch {
            Add-Check "$($u.Name) 可访问" $false $_.Exception.Message
        }
    }
} else {
    Add-Check '页面可访问' $false '站点没跑，跳过'
}

# 4 关键文件
Add-Check '本地 wp-config 存在' (Test-Path -LiteralPath (Join-Path $docRoot 'wp-config.php')) '由 restore.ps1 生成'
Add-Check '本地数据库口令已配置' ([bool]$secrets['DB_PASSWORD']) 'env\.env.local 里的 DB_PASSWORD'

# 5 版本控制
Push-Location $repoRoot
try {
    $head = (git rev-parse --short HEAD 2>$null)
    Add-Check 'git 仓库可用' ([bool]$head) $(if ($head) { "当前版本 $head" } else { '不是 git 仓库或没有提交' })
    $dirty = @(git status --porcelain 2>$null).Count
    Add-Check '工作区干净' ($dirty -eq 0) $(if ($dirty -eq 0) { '没有未保存改动' } else { "有 $dirty 处改动未提交" })
    $tag = (git describe --tags --exact-match 2>$null)
    if ($tag) { Add-Check '当前在基线标签上' $true $tag }
} finally {
    Pop-Location
}

# 6 磁盘
foreach ($d in @('C', 'D')) {
    try {
        $drv = Get-PSDrive -Name $d -ErrorAction Stop
        $freeGb = [math]::Round($drv.Free / 1GB, 1)
        Add-Check "磁盘 $d 可用空间" ($freeGb -gt 2) "$freeGb GB"
    } catch { }
}

$results | Format-Table -AutoSize | Out-String | Write-Host

$fail = @($results | Where-Object { $_.'结果' -eq 'FAIL' }).Count
Write-Host ""
if ($fail -eq 0) {
    Write-Host "结论：全部 PASS，环境正常。" -ForegroundColor Green
    exit 0
} else {
    Write-Host "结论：$fail 项 FAIL，按「说明」列逐条处理。" -ForegroundColor Red
    exit 1
}
