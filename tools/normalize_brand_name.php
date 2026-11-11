<?php
/**
 * 统一 Yoast 搜索简介里的品牌名写法：ATS International Trading -> ATS INTERNATIONAL TRADING
 * 只改 _yoast_wpseo_metadesc，绝不碰 post_title（标题里的 ATS 多是货号前缀，改了会毁掉商品名）。
 * 不碰政策页、不碰 8 处 [TO BE CONFIRMED]。
 *
 * 用法：wp eval-file 本脚本 --path=... --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认，只打印）/ real（写库）
 *   eval-file 下 $argv 为 null，不能用命令行参数传模式。
 * 幂等：real 之后再跑，命中数应为 0。
 */
global $wpdb;

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) { echo "MODE must be dry|real\n"; exit(2); }

$rows = $wpdb->get_results(
    "SELECT pm.meta_id, pm.post_id, pm.meta_value
     FROM {$wpdb->postmeta} pm
     JOIN {$wpdb->posts} p ON p.ID = pm.post_id
     WHERE pm.meta_key='_yoast_wpseo_metadesc'
       AND p.post_type='product' AND p.post_status='publish'
     ORDER BY pm.post_id");

$log = array();
foreach ($rows as $r) {
    $old = (string)$r->meta_value;
    // 只替换完整品牌短语，且已是全大写的不算命中
    $new = preg_replace('/ATS\s+International\s+Trading/iu', 'ATS INTERNATIONAL TRADING', $old);
    if ($new === null || $new === $old) continue;
    $log[] = array((int)$r->post_id, $old, $new);
    if ($MODE === 'real') {
        $wpdb->update($wpdb->postmeta, array('meta_value' => $new), array('meta_id' => $r->meta_id));
    }
}

echo "MODE=$MODE\n";
echo "CHANGES=" . count($log) . "\n";
echo "=== 前 8 条示例 ===\n";
$k = 0;
foreach ($log as $l) {
    printf("%d | %s\n     -> %s\n", $l[0],
        mb_substr($l[1], 0, 110, 'UTF-8'), mb_substr($l[2], 0, 110, 'UTF-8'));
    if (++$k >= 8) break;
}
echo ($MODE === 'real' ? 'NORMALIZE_DONE' : 'DRY_DONE') . "\n";
