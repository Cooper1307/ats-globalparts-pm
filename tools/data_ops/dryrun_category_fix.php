<?php
/**
 * 阶段1 dry-run：按 AI Studio 151 条纠偏映射，逐条核对主站库商品分类现状。
 * 只读：不做任何 UPDATE/INSERT/DELETE，输出报告供站长审定。
 *
 * 输入：
 *  - 外部只读映射：d:\MyData\Download\Edge\2025年12月8日~\ATS_464_Governed_Cleaned_Mapping.csv
 *    （列：SKU / 原CSV分类 / 治理后主分类 / 治理后子分类 / 是否分类纠偏）
 *  - 主站库：wp-config.php 凭据（本机 3307 / ats_restore）
 *
 * 输出：进度汇报/20261121_分类纠偏dryrun报告.md
 *  断言：目标 5 大类主分类 term 全部已存在（0 个需新建即通过）；逐条列出现挂分类 vs 目标分类。
 *
 * 运行（本机）：D:/atslocal/php/php.exe tools/data_ops/dryrun_category_fix.php
 */

if (PHP_SAPI !== 'cli') { exit("CLI only\n"); }

// ---- 读 wp-config ----
$cfg = file_get_contents('D:/ats-site/public_html/wp-config.php');
function cfgv($cfg, $k) { preg_match("/define\(\s*'" . $k . "'\s*,\s*'([^']*)'\s*\)/", $cfg, $m); return $m[1] ?? null; }
$host = cfgv($cfg, 'DB_HOST'); [$dbhost, $dbport] = array_pad(explode(':', $host), 2, '3306');
$user = cfgv($cfg, 'DB_USER'); $pass = cfgv($cfg, 'DB_PASSWORD'); $name = cfgv($cfg, 'DB_NAME');
$MYSQL = 'D:/atslocal/mariadb-11.4.8-winx64/bin/mysql.exe';

function q($MYSQL, $dbhost, $dbport, $user, $pass, $name, $sql) {
    putenv('MYSQL_PWD=' . $pass);
    $descriptors = [['pipe','r'],['pipe','w'],['pipe','w']];
    $proc = proc_open([$MYSQL, '-h', $dbhost, '-P', $dbport, '-u', $user, '--default-character-set=utf8mb4', '-N', '-B', $name, '-e', $sql], $descriptors, $pipes);
    fclose($pipes[0]);
    $out = stream_get_contents($pipes[1]); fclose($pipes[1]);
    $err = stream_get_contents($pipes[2]); fclose($pipes[2]);
    proc_close($proc);
    if ($err !== '') fwrite(STDERR, "SQL WARN: " . substr($err, 0, 200) . "\n");
    return $out;
}

// ---- 1) 读取映射 CSV（外部只读） ----
$mapFile = 'd:/MyData/Download/Edge/2025年12月8日~/ATS_464_Governed_Cleaned_Mapping.csv';
$rows = [];
if (($fh = fopen($mapFile, 'r')) !== false) {
    $header = fgetcsv($fh);
    while (($r = fgetcsv($fh)) !== false) { $rows[] = array_combine($header, $r); }
    fclose($fh);
}
echo "映射行数: " . count($rows) . "\n";
$fix = array_values(array_filter($rows, fn($r) => trim($r['是否分类纠偏']) === '已纠偏'));
echo "纠偏行数: " . count($fix) . "\n";

// 治理主分类(中文) → 主站 slug
$CN2SLUG = [
    '整机设备' => 'complete-machines',
    '电气与电池' => 'electrical-batteries',
    '轮系' => 'wheel',
    '车身' => 'body',
    '手柄' => 'handle',
];

// ---- 2) 主站 term 现状 ----
$termsRaw = q($MYSQL, $dbhost, $dbport, $user, $pass, $name,
    "SELECT t.term_id, t.slug, t.name FROM wjp_terms t JOIN wjp_term_taxonomy tt ON tt.term_id=t.term_id WHERE tt.taxonomy='product_cat'");
$terms = [];
foreach (explode("\n", trim($termsRaw)) as $line) {
    if (!trim($line)) continue;
    [$tid, $slug, $tname] = explode("\t", $line);
    $terms[$slug] = ['id' => $tid, 'name' => $tname];
}
echo "主站 product_cat terms: " . count($terms) . "\n";

// ---- 3) 逐 SKU 核对 ----
$report = [];
$newTermsNeeded = [];
$alreadyOk = 0;
$skuIndex = [];
$skuRaw = q($MYSQL, $dbhost, $dbport, $user, $pass, $name,
    "SELECT pm.meta_value AS sku, pm.post_id FROM wjp_postmeta pm JOIN wjp_posts p ON p.ID=pm.post_id WHERE pm.meta_key='_sku' AND p.post_type='product'");
foreach (explode("\n", trim($skuRaw)) as $line) {
    if (!trim($line)) continue;
    [$sku, $pid] = explode("\t", $line);
    $skuIndex[trim($sku)] = trim($pid);
}
echo "库内 SKU 商品: " . count($skuIndex) . "\n";

foreach ($fix as $r) {
    $sku = trim($r['SKU']);
    $targetCN = trim($r['治理后主分类']);
    $targetSlug = $CN2SLUG[$targetCN] ?? null;
    if (!$targetSlug) { $newTermsNeeded[] = $targetCN; continue; }
    if (!isset($terms[$targetSlug])) { $newTermsNeeded[] = $targetSlug; continue; }
    $pid = $skuIndex[$sku] ?? null;
    if (!$pid) { $report[] = [$sku, $targetCN, $targetSlug, '(SKU未找到商品)', '', 'NO_PRODUCT']; continue; }
    // 现挂分类
    $curRaw = q($MYSQL, $dbhost, $dbport, $user, $pass, $name,
        "SELECT t.slug, t.name FROM wjp_terms t JOIN wjp_term_taxonomy tt ON tt.term_id=t.term_id JOIN wjp_term_relationships tr ON tr.term_taxonomy_id=tt.term_taxonomy_id WHERE tr.object_id={$pid} AND tt.taxonomy='product_cat'");
    $cur = [];
    foreach (explode("\n", trim($curRaw)) as $line) {
        if (!trim($line)) continue;
        [$cslug, $cname] = explode("\t", $line);
        $cur[$cslug] = $cname;
    }
    if (isset($cur[$targetSlug])) { $alreadyOk++; continue; } // 已在目标分类（多分类挂靠），无需改
    $curStr = implode(', ', array_keys($cur));
    $report[] = [$sku, $targetCN, $targetSlug, $curStr, 'PID ' . $pid, 'NEED_CHANGE'];
}

echo "\n==== 汇总 ====\n";
echo "纠偏行: " . count($fix) . "\n";
echo "已在目标分类(无需改): {$alreadyOk}\n";
echo "需改主分类挂靠: " . count(array_filter($report, fn($x) => $x[5] === 'NEED_CHANGE')) . "\n";
echo "SKU 无对应商品: " . count(array_filter($report, fn($x) => $x[5] === 'NO_PRODUCT')) . "\n";
echo "需新建 term: " . count(array_unique($newTermsNeeded)) . (empty($newTermsNeeded) ? " （通过：0 新建）" : " ！！需先建: " . implode(',', array_unique($newTermsNeeded))) . "\n";

// ---- 4) 写报告 ----
$out = ['# 分类纠偏 dry-run 报告（2026-11-21）', '',
    '> 只读核查，未写库。数据源：AI Studio 映射 CSV 151 条「已纠偏」行 + 本机库实际挂靠。',
    '', '## 汇总', '',
    '- 纠偏行：' . count($fix),
    '- 已在目标分类（无需改）：' . $alreadyOk,
    '- 需改主分类挂靠：' . count(array_filter($report, fn($x) => $x[5] === 'NEED_CHANGE')),
    '- SKU 无对应商品：' . count(array_filter($report, fn($x) => $x[5] === 'NO_PRODUCT')),
    '- 需新建 term：' . count(array_unique($newTermsNeeded)) . (empty($newTermsNeeded) ? ' ✅ 通过（0 新建，全部目标分类已存在）' : ' ❌ 需先建：' . implode(', ', array_unique($newTermsNeeded))),
    '', '## 逐条明细（NEED_CHANGE ' . count(array_filter($report, fn($x) => $x[5] === 'NEED_CHANGE')) . ' 条）', '',
    '| SKU | 目标分类 | 现挂分类 | 商品ID |', '|---|---|---|---|'];
foreach ($report as $x) {
    if ($x[5] !== 'NEED_CHANGE') continue;
    $out[] = '| ' . $x[0] . ' | ' . $x[1] . ' (' . $x[2] . ') | ' . $x[3] . ' | ' . $x[4] . ' |';
}
$noProd = array_filter($report, fn($x) => $x[5] === 'NO_PRODUCT');
if ($noProd) {
    $out[] = '', '## SKU 未找到商品（' . count($noProd) . ' 条）', '';
    foreach ($noProd as $x) $out[] = '- ' . $x[0] . ' → 目标 ' . $x[1];
}
$out[] = '', '## 回滚方案（写库时执行）', '',
    '- 写库前快照：`SELECT * FROM wjp_term_relationships WHERE object_id IN (…)` 入备份表 `ats_bak_termrels_YYYYMMDD`',
    '- 反向还原：按快照逐条 `wp_set_object_terms(pid, [原分类们], "product_cat")`',
    '- 执行器（阶段1批准后写）：`tools/data_ops/apply_category_fix.php`，支持 DRY=1 只打印 SQL';

$dest = 'd:/MyData/projects/02_独立站/进度汇报/20261121_分类纠偏dryrun报告.md';
file_put_contents($dest, implode("\n", $out));
echo "\n报告: {$dest}\n";
