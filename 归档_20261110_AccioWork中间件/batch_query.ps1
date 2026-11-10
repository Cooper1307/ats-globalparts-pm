# 批量导出取数：220 件配件逐一 product_query_information，结果落盘 raw_export\<id>.json
# 重试规则：每件最多 3 次尝试；失败记录进 failed.csv；进度写 progress.log
$ErrorActionPreference = "Continue"
$base = "D:\MyData\projects\02_独立站\raw_export"
New-Item -ItemType Directory -Force -Path $base | Out-Null
$progress = Join-Path $base "progress.log"
$failedFile = Join-Path $base "failed.csv"
"start $(Get-Date -Format o)" | Out-File -Encoding utf8 $progress
if (Test-Path $failedFile) { Remove-Item $failedFile }

# 复用样例已有结果，不重复查询
$sampleId = "1601851587117"
$sampleSrc = "C:\Users\Lenovo\.accio\accounts\1789756650\agents\MID-13756650U1789119-D6A076-6967-501B52\agent-core\tool-results\CID-03756650U1794207-D6A076-7304-187294\bash_call_a365d447f1cc4af9bfacc846.json"
Copy-Item $sampleSrc (Join-Path $base "$sampleId.json") -Force

$cf = Get-Content "D:\MyData\projects\02_独立站\classify_final.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$ids = $cf.parts_ids | Where-Object { $_ -ne $sampleId }
$total = $ids.Count
"total_to_query=$total" | Out-File -Append -Encoding utf8 $progress

$i = 0
foreach ($id in $ids) {
    $i++
    $outPath = Join-Path $base "$id.json"
    if (Test-Path $outPath) { continue }   # 断点续跑：已完成不重复
    $ok = $false
    for ($try = 1; $try -le 3; $try++) {
        $qdir = Join-Path $base "_q"
        New-Item -ItemType Directory -Force -Path $qdir | Out-Null
        $qf = Join-Path $qdir ("q_{0}_{1}.json" -f $id, $try)
        @{ productId = [long]$id; queryType = "draftFirst"; componentList = @("productTitle","attr","images","sku","ladderPrices","moq","inventory","priceUnit","saleType") } | ConvertTo-Json -Depth 10 -Compress | Out-File $qf -Encoding utf8NoBOM
        & accio-mcp-cli call product_query_information --json-file $qf > $outPath 2>$null
        $exitCode = $LASTEXITCODE
        Remove-Item $qf -EA SilentlyContinue
        if ($exitCode -eq 0 -and (Test-Path $outPath) -and (Get-Item $outPath).Length -gt 50) {
            try {
                $j = Get-Content $outPath -Raw -Encoding UTF8 | ConvertFrom-Json
                if ($j.success -eq $true -and $null -ne $j.data) { $ok = $true; break }
            } catch { }
        }
        "id=$id try=$try failed" | Out-File -Append -Encoding utf8 $progress
        Start-Sleep -Seconds 4
    }
    if (-not $ok) {
        "$id,query_failed_3_times" | Out-File -Append -Encoding utf8 $failedFile
        Copy-Item $outPath (Join-Path $base "failed_$id.json") -Force -EA SilentlyContinue
        Remove-Item $outPath -Force -EA SilentlyContinue
    }
    if ($i % 10 -eq 0) { "$(Get-Date -Format o) processed=$i/$total ok_if_missing_no_failed_line" | Out-File -Append -Encoding utf8 $progress }
    Start-Sleep -Milliseconds 800
}
"done $(Get-Date -Format o) attempted=$i" | Out-File -Append -Encoding utf8 $progress
