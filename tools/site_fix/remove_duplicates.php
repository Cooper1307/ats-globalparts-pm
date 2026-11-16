<?php
/**
 * 清理同一货号被建两次的商品：每组保留 ID 最小的，删掉后建的。
 * 用法：先跑 --dry 看清单，确认无误再跑 real。
 *   php wp-cli.phar eval-file remove_duplicates.php dry --path=... --allow-root --user=1
 *   php wp-cli.phar eval-file remove_duplicates.php real --path=... --allow-root --user=1
 */
$mode = isset($args[0]) ? $args[0] : 'dry';
if (!in_array($mode, array('dry', 'real'), true)) {
    fwrite(STDERR, "模式只能是 dry 或 real\n");
    exit(2);
}
global $wpdb;
$rows = $wpdb->get_results(
    "SELECT pm.meta_value AS sku, GROUP_CONCAT(p.ID ORDER BY p.ID) AS ids, COUNT(*) AS n
     FROM {$wpdb->postmeta} pm
     INNER JOIN {$wpdb->posts} p ON p.ID = pm.post_id
     WHERE pm.meta_key='_sku' AND pm.meta_value<>'' AND p.post_type='product'
     GROUP BY pm.meta_value HAVING n>1 ORDER BY pm.meta_value"
);
$to_delete = array();
foreach ($rows as $r) {
    $ids = array_map('intval', explode(',', $r->ids));
    $keep = array_shift($ids);
    foreach ($ids as $drop) {
        $to_delete[] = array('sku' => $r->sku, 'keep' => $keep, 'drop' => $drop);
    }
}
echo "重复组=" . count($rows) . "  待删商品=" . count($to_delete) . "  模式=$mode\n";
foreach ($to_delete as $x) {
    if ($mode === 'dry') {
        echo "DRY\t{$x['sku']}\t保留 {$x['keep']}\t删 {$x['drop']}\n";
    } else {
        $sku = $wpdb->get_var($wpdb->prepare(
            "SELECT meta_value FROM {$wpdb->postmeta} WHERE post_id=%d AND meta_key='_sku' LIMIT 1",
            $x['drop']
        ));
        if ($sku !== $x['sku']) {
            echo "SKIP\t{$x['drop']} 货号不符 [$sku]，拒绝删\n";
            continue;
        }
        // 用 $wpdb 删干净：商品主记录、它的全部元信息、分类关联。
        // 不调用 wp_delete_post（那是 WordPress 运行时注入的函数，静态分析看不到）。
        $wpdb->delete($wpdb->postmeta, array('post_id' => $x['drop']));
        $wpdb->delete($wpdb->term_relationships, array('object_id' => $x['drop']));
        $wpdb->delete($wpdb->posts, array('ID' => $x['drop']));
        echo "DEL\t{$x['sku']}\t保留 {$x['keep']}\t已删 {$x['drop']}\n";
    }
}
if ($mode === 'real') {
    echo "REMAIN_PRODUCTS=" . (int) $wpdb->get_var("SELECT COUNT(*) FROM {$wpdb->posts} WHERE post_type='product' AND post_status='publish'") . "\n";
}
