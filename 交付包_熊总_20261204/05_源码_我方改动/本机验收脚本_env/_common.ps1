#Requires -Version 5.1
<#
  env 目录下所有脚本共用的工具函数。不含任何口令。
  不要单独运行本文件，由其它脚本 dot-source 引入。
#>

function Get-AtsConfig {
    $file = Join-Path $PSScriptRoot 'env.json'
    if (-not (Test-Path -LiteralPath $file)) {
        throw "找不到配置文件：$file"
    }
    return (Get-Content -LiteralPath $file -Raw -Encoding UTF8 | ConvertFrom-Json)
}

function Get-AtsDotEnv {
    $file = Join-Path $PSScriptRoot '.env.local'
    $map = @{}
    if (-not (Test-Path -LiteralPath $file)) { return $map }
    foreach ($line in (Get-Content -LiteralPath $file -Encoding UTF8)) {
        $t = $line.Trim()
        if ($t -eq '' -or $t.StartsWith('#')) { continue }
        $i = $t.IndexOf('=')
        if ($i -lt 1) { continue }
        $k = $t.Substring(0, $i).Trim()
        $v = $t.Substring($i + 1).Trim().Trim('"').Trim("'")
        $map[$k] = $v
    }
    return $map
}

function Test-AtsPort {
    param(
        [string]$TargetHost = '127.0.0.1',
        [int]$Port,
        [int]$TimeoutMs = 700
    )
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $task = $client.ConnectAsync($TargetHost, $Port)
        if (-not $task.Wait($TimeoutMs)) { return $false }
        return $client.Connected
    } catch {
        return $false
    } finally {
        $client.Dispose()
    }
}

function Wait-AtsPort {
    param(
        [string]$TargetHost = '127.0.0.1',
        [int]$Port,
        [int]$Seconds = 60
    )
    $deadline = (Get-Date).AddSeconds($Seconds)
    while ((Get-Date) -lt $deadline) {
        if (Test-AtsPort -TargetHost $TargetHost -Port $Port) { return $true }
        Start-Sleep -Milliseconds 500
    }
    return $false
}

function Get-AtsPidFile {
    param($Config, [string]$Name)
    return (Join-Path $Config.runtime.runDir "$Name.pid")
}

function Read-AtsPid {
    param([string]$Path)
    if (-not (Test-Path -LiteralPath $Path)) { return 0 }
    $raw = (Get-Content -LiteralPath $Path -Raw -ErrorAction SilentlyContinue)
    if (-not $raw) { return 0 }
    $n = 0
    if ([int]::TryParse($raw.Trim(), [ref]$n)) { return $n }
    return 0
}

function Write-AtsPid {
    param([string]$Path, [int]$ProcessId)
    $dir = Split-Path -Parent $Path
    if (-not (Test-Path -LiteralPath $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }
    Set-Content -LiteralPath $Path -Value $ProcessId -Encoding ASCII
}

function Test-AtsProcess {
    param([int]$ProcessId, [string]$ExpectedName)
    if ($ProcessId -le 0) { return $false }
    $p = Get-Process -Id $ProcessId -ErrorAction SilentlyContinue
    if (-not $p) { return $false }
    if ($ExpectedName -and $p.ProcessName -ne $ExpectedName) { return $false }
    return $true
}

function Get-AtsPortOwners {
    param([int]$Port)
    $ids = @()
    try {
        $conns = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
        if ($conns) { $ids = $conns | Select-Object -ExpandProperty OwningProcess -Unique }
    } catch { }
    if (-not $ids -or $ids.Count -eq 0) {
        try {
            $ids = netstat -ano | Select-String ":$Port\s" | ForEach-Object {
                ($_ -split '\s+') | Where-Object { $_ -match '^\d+$' } | Select-Object -Last 1
            } | Select-Object -Unique
        } catch { }
    }
    if (-not $ids) { return '未知' }
    return ($ids -join ', ')
}

function Show-AtsTail {
    param([string]$Path, [int]$Lines = 20)
    if (-not (Test-Path -LiteralPath $Path)) { return }
    Write-Host "  ── 日志尾部（$Path）──" -ForegroundColor DarkGray
    Get-Content -LiteralPath $Path -Tail $Lines -Encoding UTF8 | ForEach-Object {
        Write-Host "  $_" -ForegroundColor DarkGray
    }
}
