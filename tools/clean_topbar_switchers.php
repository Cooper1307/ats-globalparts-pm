<?php
/**
 * 清掉顶栏假语言/币种切换器：把 Top Bar Left 菜单里 7 个 publish 的假项转草稿。
 * 不删除（留得回来），不动其他菜单，不动主题配置，不碰 8 处 [TO BE CONFIRMED]。
 * 实测（2026-11-11）：该菜单 8 项全为模板占位，网址均为 #，无真实内容。
 *
 * 用法：wp eval-file 本脚本 --path=... --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认）/ real
 * 幂等：real 之后再跑，命中数应为 0。
 */
global $wpdb;

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) { echo "MODE must be dry|real\n"; exit(2); }

$FAKE = array('English', 'Deutsch', 'French', 'Country',
              'United States (USD)', 'Deutschland (EUR)', 'Japan (JPY)');

// 只针对 Top Bar Left 菜单里的这 7 个标题，避免误伤别处同名的项
$ttid = (int)$wpdb->get_var(
    "SELECT tt.term_taxonomy_id FROM {$wpdb->term_taxonomy} tt
     JOIN {$wpdb->terms} t ON t.term_id=tt.term_id
     WHERE tt.taxonomy='nav_menu' AND t.name='Top Bar Left' LIMIT 1");
if (!$ttid) { echo "Top Bar Left 菜单不存在，退出\n"; exit(3); }

$ids = array();
foreach ($FAKE as $title) {
    $id = (int)$wpdb->get_var($wpdb->prepare(
        "SELECT p.ID FROM {$wpdb->posts} p
         JOIN {$wpdb->term_relationships} tr ON tr.object_id=p.ID
         WHERE tr.term_taxonomy_id=%d AND p.post_type='nav_menu_item'
           AND p.post_title=%s AND p.post_status='publish' LIMIT 1", $ttid, $title));
    if ($id) $ids[$id] = $title;
}

echo "MODE=$MODE\n";
echo "HITS=" . count($ids) . "\n";
foreach ($ids as $id => $title) echo "  $id | $title -> draft\n";
if ($MODE === 'real' && $ids) {
    $in = implode(',', array_map('intval', array_keys($ids)));
    $wpdb->query("UPDATE {$wpdb->posts} SET post_status='draft' WHERE ID IN ($in)");
}
echo ($MODE === 'real' ? 'TOPBAR_DONE' : 'DRY_DONE') . "\n";
