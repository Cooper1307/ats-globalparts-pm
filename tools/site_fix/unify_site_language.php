<?php
/**
 * 把还露在前台的中文显示名改成英文（2026-11-14）。
 *
 * 只读核实：九个主要页面剔除脚本、样式、图片文件名后可见中文基本为 0，
 * 只有商品详情页露出「材质」两字。源头是属性显示名与几个词条显示名。
 *
 * 只改「显示名」：
 *   wjp_woocommerce_attribute_taxonomies.attribute_label
 *   wjp_terms.name
 * 一律不动 attribute_name、slug、taxonomy，否则五个车种筛选网址会断。
 * 图片中文文件名（公司logo图_透明底.png 等）不动：它不显示在屏幕上，
 * 改文件名会牵动媒体库和多处引用，风险大于收益。
 * 未指派菜单 91「车种入口」及其 5 个中文项不动：前台根本不显示。
 * 后台用户 1 的 locale=zh_CN 保留，方便自己改站。
 *
 * 用法：wp eval-file 本脚本 --path=D:\ats-site\public_html --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认，只打印）/ real（写入）
 * 可重复跑：靠「当前显示名是否还是中文」判定，正式跑后再 dry 应为 0 命中。
 * 退回：按 dry 打印的原值把 name / attribute_label 改回去，或用改站前备份
 *       C:\ats-backups\db\db_20261114_2250.sql 还原。
 */
global $wpdb;

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) { echo "MODE must be dry|real\n"; exit(2); }
echo "MODE=$MODE\n";

// 目标：ID => 新显示名
$ATTR_TARGETS = array(
    3 => 'Vehicle Model',   // pa_vehicle-model 适用车型
    4 => 'Capacity',        // pa_capacity      吨位
    5 => 'Material',        // pa_material      材质
);
$TERM_TARGETS = array(
    97 => array('product_tag', 'Complete Machines'), // 整机设备，246 件挂着
    92 => array('pa_capacity', '2 Tons'),           // 2 吨，0 件
    93 => array('pa_material', 'Cast Iron'),        // 铸铁，0 件
);

$attr_tbl = $wpdb->prefix . 'woocommerce_attribute_taxonomies';
$hits = array();

// 1. 属性显示名
foreach ($ATTR_TARGETS as $id => $want) {
    $r = $wpdb->get_row($wpdb->prepare(
        "SELECT attribute_id, attribute_name, attribute_label FROM {$attr_tbl}
         WHERE attribute_id=%d", $id), ARRAY_A);
    if (!$r) { echo "  ATTR $id 不存在\n"; continue; }
    echo '  ATTR ' . $id . ' name=' . $r['attribute_name']
        . ' label=' . $r['attribute_label'] . "\n";
    if ($r['attribute_label'] !== $want) {
        $hits[] = array('attr', (int) $id, $r['attribute_label'], $want);
    }
}

// 2. 词条显示名（顺带核一下 slug，写入时一个字节都不动）
foreach ($TERM_TARGETS as $tid => $spec) {
    list($tax, $want) = $spec;
    $r = $wpdb->get_row($wpdb->prepare(
        "SELECT t.term_id, t.name, t.slug FROM {$wpdb->terms} t
         INNER JOIN {$wpdb->term_taxonomy} tt ON tt.term_id=t.term_id
         WHERE t.term_id=%d AND tt.taxonomy=%s", $tid, $tax), ARRAY_A);
    if (!$r) { echo "  TERM $tid 不存在或分类法不符\n"; continue; }
    echo '  TERM ' . $tid . ' [' . $tax . '] name=' . $r['name']
        . ' slug=' . $r['slug'] . "\n";
    if ($r['name'] !== $want) {
        $hits[] = array('term', (int) $tid, $r['name'], $want, $tax);
    }
}

// 3. 未动项如实登记
$menu_terms = $wpdb->get_var(
    "SELECT COUNT(*) FROM {$wpdb->terms} t
     INNER JOIN {$wpdb->term_taxonomy} tt ON tt.term_id=t.term_id
     WHERE tt.taxonomy='nav_menu' AND t.name REGEXP '[一-龥]'");
echo "  KEEP 中文菜单名(未指派,前台不显示) = $menu_terms\n";
echo '  KEEP WPLANG = ' . var_export(get_option('WPLANG'), true)
    . ' 后台 locale = ' . var_export(get_user_meta(1, 'locale', true), true) . "\n";

echo "LANG_HITS=" . count($hits) . "\n";
foreach ($hits as $h) {
    echo '  ' . $h[0] . ' ' . $h[1] . ' : ' . $h[2] . ' -> ' . $h[3] . "\n";
}

if ($MODE !== 'real') { echo "DRY_DONE\n"; exit(0); }

// ---- real ----
// 写入前记下每个词条的 slug，写完好逐个核对没被动过
$slug_before = array();
foreach ($TERM_TARGETS as $tid => $spec) {
    $slug_before[$tid] = $wpdb->get_var($wpdb->prepare(
        "SELECT slug FROM {$wpdb->terms} WHERE term_id=%d", $tid));
}
$done = 0;
foreach ($hits as $h) {
    if ($h[0] === 'attr') {
        $wpdb->update($attr_tbl, array('attribute_label' => $h[3]),
            array('attribute_id' => $h[1]), array('%s'), array('%d'));
    } else {
        // 只更新 name 一列，slug 完全不碰
        $wpdb->update($wpdb->terms, array('name' => $h[3]),
            array('term_id' => $h[1]), array('%s'), array('%d'));
        clean_term_cache(array($h[1]), $h[4]);
    }
    $done++;
}
echo "  LANG_WRITTEN=$done\n";

// 属性表缓存要让 WooCommerce 重新读
delete_transient('wc_attribute_taxonomies');
wp_cache_flush();

// 复读：显示名到位，内部名与 slug 一个没变
$bad = 0;
foreach ($ATTR_TARGETS as $id => $want) {
    $r = $wpdb->get_row($wpdb->prepare(
        "SELECT attribute_name, attribute_label FROM {$attr_tbl} WHERE attribute_id=%d", $id), ARRAY_A);
    $ok = ($r && $r['attribute_label'] === $want && preg_match('/^[a-z0-9\-]+$/', $r['attribute_name']));
    if (!$ok) $bad++;
    echo '  VERIFY ATTR ' . $id . ' name=' . ($r['attribute_name'] ?? '?')
        . ' label=' . ($r['attribute_label'] ?? '?') . ($ok ? ' OK' : ' BAD') . "\n";
}
foreach ($TERM_TARGETS as $tid => $spec) {
    list($tax, $want) = $spec;
    $r = $wpdb->get_row($wpdb->prepare(
        "SELECT t.name, t.slug FROM {$wpdb->terms} t
         INNER JOIN {$wpdb->term_taxonomy} tt ON tt.term_id=t.term_id
         WHERE t.term_id=%d AND tt.taxonomy=%s", $tid, $tax), ARRAY_A);
    $slug_ok = ($r && isset($slug_before[$tid]) && $r['slug'] === $slug_before[$tid]);
    $ok = ($r && $r['name'] === $want && $slug_ok);
    if (!$ok) $bad++;
    echo '  VERIFY TERM ' . $tid . ' name=' . ($r['name'] ?? '?')
        . ' slug=' . ($r['slug'] ?? '?') . ' slug未改=' . ($slug_ok ? '是' : '否')
        . ($ok ? ' OK' : ' BAD') . "\n";
}

// 五个车种筛选页仍要有货，商品总数不变
$slugs = array('manual-pallet-truck', 'electric-pallet-truck', 'electric-stacker',
    'reach-truck', 'counterbalance-forklift');
foreach ($slugs as $s) {
    $h = @file_get_contents('http://127.0.0.1:8080/shop/?filter_vehicle-model=' . $s);
    $n = $h ? substr_count($h, 'product type-product') : -1;
    echo '  VERIFY FILTER ' . $s . ' 商品标记=' . $n . "\n";
    if ($n < 1) $bad++;
}
$total = $wpdb->get_var("SELECT COUNT(*) FROM {$wpdb->posts} WHERE post_type='product' AND post_status='publish'");
echo "  VERIFY 商品总数=$total\n";
if ((int) $total !== 465) $bad++;

echo 'VERIFY_BAD=' . $bad . "\n";
echo "LANG_FIX_DONE\n";
