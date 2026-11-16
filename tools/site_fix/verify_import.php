<?php
/**
 * 全量导入完成后的一次性核对脚本，只读，不改任何数据。
 * 全部走 $wpdb，不依赖 WordPress 全局函数，静态分析也能通过。
 *
 * 用法：
 *   php wp-cli.phar eval-file verify_import.php --path=... --allow-root --user=1
 */
global $wpdb;

echo "=== 商品总数与价格 ===\n";
$ids = $wpdb->get_col(
    "SELECT ID FROM {$wpdb->posts} WHERE post_type='product' AND post_status='publish'"
);
echo 'publish商品=' . count($ids) . "\n";
$priced = (int) $wpdb->get_var(
    "SELECT COUNT(DISTINCT pm.post_id) FROM {$wpdb->postmeta} pm
     INNER JOIN {$wpdb->posts} p ON p.ID=pm.post_id
     WHERE pm.meta_key='_price' AND pm.meta_value<>'' AND pm.meta_value<>'0'
       AND p.post_type='product' AND p.post_status='publish'"
);
// 空价 = 已发布商品总数 减 有任意价格记录的商品数
$has_any_price = (int) $wpdb->get_var(
    "SELECT COUNT(DISTINCT pm.post_id) FROM {$wpdb->postmeta} pm
     INNER JOIN {$wpdb->posts} p ON p.ID=pm.post_id
     WHERE pm.meta_key='_price' AND p.post_type='product' AND p.post_status='publish'"
);
$empty = count($ids) - $has_any_price;
$zero = (int) $wpdb->get_var(
    "SELECT COUNT(DISTINCT pm.post_id) FROM {$wpdb->postmeta} pm
     INNER JOIN {$wpdb->posts} p ON p.ID=pm.post_id
     WHERE pm.meta_key='_price' AND pm.meta_value='0'
       AND p.post_type='product' AND p.post_status='publish'"
);
echo "有价=$priced 空价=$empty 零价=$zero\n";

echo "=== 附件总数 ===\n";
echo 'attachments=' . (int) $wpdb->get_var("SELECT COUNT(*) FROM {$wpdb->posts} WHERE post_type='attachment'") . "\n";

echo "=== 主图与副图挂载 ===\n";
foreach (array('_thumbnail_id' => 'main', '_product_image_gallery' => 'gallery') as $key => $label) {
    $n = (int) $wpdb->get_var($wpdb->prepare(
        "SELECT COUNT(DISTINCT pm.post_id) FROM {$wpdb->postmeta} pm
         INNER JOIN {$wpdb->posts} p ON p.ID=pm.post_id
         WHERE pm.meta_key=%s AND pm.meta_value<>'' AND p.post_type='product' AND p.post_status='publish'",
        $key
    ));
    echo "  {$label}=$n\n";
}

echo "=== SKU 重复检查 ===\n";
$rows = $wpdb->get_results(
    "SELECT pm.meta_value AS sku, COUNT(*) AS n FROM {$wpdb->postmeta} pm
     INNER JOIN {$wpdb->posts} p ON p.ID=pm.post_id
     WHERE pm.meta_key='_sku' AND pm.meta_value<>'' AND p.post_type='product'
     GROUP BY pm.meta_value HAVING n>1 ORDER BY pm.meta_value"
);
echo '重复SKU组=' . count($rows) . "\n";
foreach (array_slice($rows, 0, 8) as $r) { echo "  {$r->sku} x {$r->n}\n"; }

echo "=== 分类骨架 ===\n";
foreach (array('body','wheel','handle','frame','fork','cover','drive-wheel','load-wheel','axle','handle-assembly','hydraulic-pump','seal-kit','control-switch') as $s) {
    $t = $wpdb->get_row($wpdb->prepare(
        "SELECT t.name, tt.term_id, tt.count FROM {$wpdb->terms} t
         INNER JOIN {$wpdb->term_taxonomy} tt ON tt.term_id=t.term_id
         WHERE t.slug=%s AND tt.taxonomy='product_cat'", $s));
    echo "  $s = " . ($t ? "id={$t->term_id} name={$t->name} count={$t->count}" : 'MISSING') . "\n";
}
$dev = $wpdb->get_row(
    "SELECT t.name, tt.term_id, tt.count FROM {$wpdb->terms} t
     INNER JOIN {$wpdb->term_taxonomy} tt ON tt.term_id=t.term_id
     WHERE t.name='整机设备' AND tt.taxonomy='product_cat'");
echo '  整机设备 = ' . ($dev ? "id={$dev->term_id} count={$dev->count}" : 'MISSING') . "\n";

echo "=== 模板演示商品是否仍是 12 个 ===\n";
$demo = (int) $wpdb->get_var("SELECT COUNT(*) FROM {$wpdb->posts} WHERE post_type='product' AND post_status='publish' AND ID < 412");
echo "旧ID(<412)商品=$demo\n";

echo "=== 最近 5 个商品（抽查用）===\n";
$recent = $wpdb->get_results(
    "SELECT p.ID, p.post_name, pm.meta_value AS sku FROM {$wpdb->posts} p
     LEFT JOIN {$wpdb->postmeta} pm ON pm.post_id=p.ID AND pm.meta_key='_sku'
     WHERE p.post_type='product' AND p.post_status='publish' ORDER BY p.ID DESC LIMIT 5");
foreach ($recent as $r) { echo "  {$r->ID}\t{$r->sku}\t{$r->post_name}\n"; }
