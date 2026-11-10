# 指令B批量取数：243 件（整机+其他）product_query_information → raw_export\<id>.json
# 已有结果文件自动跳过（断点续跑）；每件最多 3 次尝试；失败记 failed_b.csv
$ErrorActionPreference = "Continue"
$base = "D:\MyData\projects\02_独立站\raw_export"
$qdir = Join-Path $base "_q"
New-Item -ItemType Directory -Force -Path $qdir | Out-Null
$progress = Join-Path $base "progress_b.log"
"start $(Get-Date -Format o)" | Out-File -Encoding utf8 $progress
$failedFile = Join-Path $base "failed_b.csv"

$ids = (Get-Content "D:\MyData\projects\02_独立站\batch_b_ids.json" -Raw -Encoding UTF8 | ConvertFrom-Json)
$total = $ids.Count
"total=$total" | Out-File -Append -Encoding utf8 $progress

$i = 0
foreach ($id in $ids) {
    $i++
    $outPath = Join-Path $base "$id.json"
    if ((Test-Path $outPath) -and (Get-Item $outPath).Length -gt 50) { continue }
    $ok = $false
    for ($try = 1; $try -le 3; $try++) {
        $qf = Join-Path $qdir ("b_{0}_{1}.json" -f $id, $try)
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
        Remove-Item $outPath -Force -EA SilentlyContinue
    }
    if ($i % 20 -eq 0) { "$(Get-Date -Format o) loop_index=$i/$total" | Out-File -Append -Encoding utf8 $progress }
    Start-Sleep -Milliseconds 600
}
"done $(Get-Date -Format o) loop_index=$i" | Out-File -Append -Encoding utf8 $progress
