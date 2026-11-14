<?php
/**
 * 把「整机设备」分类的网址别名从中文编码改成英文（2026-11-14）。
 *
 * 只读核实：term 96 的 name 已是 Complete Machines，但 slug 仍是
 * %e6%95%b4%e6%9c%ba%e8%ae%be%e5%a4%87（解码为「整机设备」），
 * 256 件商品共用这串乱码网址，前台页脚与分类页都显示它。
 * 全站 posts / postmeta / options 里没有写死旧别名的链接，
 * 也没有菜单项直接指向 term 96，所以只改词条本身即可。
 *
 * 本地站没有外部流量，不做跳转规则。改完核对件数、父级、商品归属数。
 *
 * 用法：wp eval-file 本脚本 --path=D:\ats-site\public_html --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认，只打印）/ real（写入）
 * 可重复跑：正式跑后再 dry 应为 0 命中。
 * 退回：把 slug 改回旧值（脚本会打印），或用改站前备份 db_20261114_1726.sql 还原。
 */
global $wpdb;

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) { echo "MODE must be dry|real\n"; exit(2); }
echo "MODE=$MODE\n";

$TERM_ID = 96;
$NEW_SLUG = 'complete-machines';
$OLD_SLUG = '%e6%95%b4%e6%9c%ba%e8%ae%be%e5%a4%87';

$t = get_term($TERM_ID, 'product_cat');
if (!$t || is_wp_error($t)) { echo "  term 96 不存在，停止\n"; exit(3); }

echo "TERM_ID=$TERM_ID\n";
echo 'NAME=' . $t->name . "\n";
echo 'CURRENT_SLUG=' . $t->slug . "\n";
echo 'TARGET_SLUG=' . $NEW_SLUG . "\n";
echo 'COUNT=' . $t->count . ' PARENT=' . $t->parent . "\n";

// 目标别名是否被别的词条占用
$occupied = get_term_by('slug', $NEW_SLUG, 'product_cat');
$occupied_id = ($occupied && !is_wp_error($occupied)) ? (int) $occupied->term_id : 0;
echo 'TARGET_OCCUPIED_BY=' . $occupied_id . "\n";

// 该分类下实际挂了多少件已发布商品（改前基准）
$tax = $wpdb->get_var($wpdb->prepare(
    "SELECT term_taxonomy_id FROM {$wpdb->term_taxonomy}
     WHERE term_id=%d AND taxonomy='product_cat'", $TERM_ID));
$before_count = (int) $wpdb->get_var($wpdb->prepare(
    "SELECT COUNT(DISTINCT p.ID) FROM {$wpdb->posts} p
     INNER JOIN {$wpdb->term_relationships} tr ON tr.object_id=p.ID
     WHERE tr.term_taxonomy_id=%d AND p.post_type='product' AND p.post_status='publish'", $tax));
echo 'PUBLISHED_PRODUCTS_IN_CAT=' . $before_count . "\n";

$hits = array();
if ($t->slug !== $NEW_SLUG) {
    $hits[] = array('slug', $t->slug, $NEW_SLUG);
}

// 全站仍引用旧别名的位置（dry 与 real 都打印，供人工确认）
$refs = array();
foreach (array(
    array($wpdb->posts, 'post_content', 'ID', 'posts.post_content'),
    array($wpdb->postmeta, 'meta_value', 'meta_id', 'postmeta.meta_value'),
    array($wpdb->options, 'option_value', 'option_name', 'options.option_value'),
) as $spec) {
    list($table, $col, $keycol, $label) = $spec;
    $n = (int) $wpdb->get_var($wpdb->prepare(
        "SELECT COUNT(*) FROM {$table} WHERE {$col} LIKE %s",
        '%' . $wpdb->esc_like($OLD_SLUG) . '%'));
    if ($n) $refs[] = array($label, $n);
}
echo "OLD_SLUG_REFS=" . count($refs) . "\n";
foreach ($refs as $r) echo '  ' . $r[0] . ' = ' . $r[1] . " 处\n";

echo "SLUG_HITS=" . count($hits) . "\n";
foreach ($hits as $h) echo '  ' . $h[0] . ' : ' . $h[1] . ' -> ' . $h[2] . "\n";

if ($occupied_id && $occupied_id !== $TERM_ID) {
    echo "  目标别名已被 term $occupied_id 占用，停止写入\n";
    exit(4);
}
if ($MODE !== 'real') { echo "DRY_DONE\n"; exit(0); }

// ---- real ----
if (!$hits) { echo "  已是目标值，无需写入\n"; }
else {
    $res = wp_update_term($TERM_ID, 'product_cat', array('slug' => $NEW_SLUG));
    if (is_wp_error($res)) {
        echo '  写入失败: ' . $res->get_error_message() . "\n";
        exit(5);
    }
    echo "  SLUG_UPDATED\n";
    clean_term_cache(array($TERM_ID), 'product_cat', true);
}

// 复读校验
$t2 = get_term($TERM_ID, 'product_cat');
echo 'VERIFY_SLUG=' . ($t2 && !is_wp_error($t2) ? $t2->slug : '?') . "\n";
echo 'VERIFY_NAME=' . ($t2 && !is_wp_error($t2) ? $t2->name : '?') . "\n";
echo 'VERIFY_COUNT=' . ($t2 && !is_wp_error($t2) ? $t2->count : '?') . "\n";
echo 'VERIFY_PARENT=' . ($t2 && !is_wp_error($t2) ? $t2->parent : '?') . "\n";

$tax2 = $wpdb->get_var($wpdb->prepare(
    "SELECT term_taxonomy_id FROM {$wpdb->term_taxonomy}
     WHERE term_id=%d AND taxonomy='product_cat'", $TERM_ID));
$after_count = (int) $wpdb->get_var($wpdb->prepare(
    "SELECT COUNT(DISTINCT p.ID) FROM {$wpdb->posts} p
     INNER JOIN {$wpdb->term_relationships} tr ON tr.object_id=p.ID
     WHERE tr.term_taxonomy_id=%d AND p.post_type='product' AND p.post_status='publish'", $tax2));
echo 'VERIFY_PRODUCTS_IN_CAT=' . $after_count . "\n";
echo 'PRODUCTS_UNCHANGED=' . ($after_count === $before_count ? 'YES' : 'NO') . "\n";

$url = $t2 && !is_wp_error($t2) ? get_term_link($t2) : '';
echo 'VERIFY_URL=' . (is_string($url) ? $url : 'ERR') . "\n";
echo "SLUG_FIX_DONE\n";
