<?php
/**
 * 摘掉 Home / Shop 菜单项上挂的「Home Tools」演示巨型菜单（2026-11-14）。
 *
 * 只读核实：cms_block 732「Menu home」含四张家居装修演示图 + 四个 Menu title；
 * cms_block 8364「Menu Shop」含六列 SHOP PAGES / PRODUCT HOVERS 等演示文字。
 * 挂接点是四个菜单项：
 *   29012 Home  Main navigation(67)  _menu_item_block=732  _menu_item_design=full-width
 *   29013 Home  Mobile navigation(68) 同上
 *   29014 Home  Main menu left(71)    同上
 *   28970 Shop  Main navigation(67)  _menu_item_block=8364  _menu_item_design=aside
 *              + dropdown-ajax / height=495 / image-type=background / style_aside=with-bg 等
 * 背景图缺失使演示内容以透明无定位的方式直接渲染在正文上。
 *
 * 手机导航的 Shop 项 28972 只有 _menu_item_design=default、无 block，显示正常，
 * 是已验证的良好状态，所以本脚本把 design 统一设成 default。
 *
 * 只改数据层：不删菜单项本身、不动 object_id / url / menu_order / post_status、
 * 不改主题源码、不改插件文件、不动五个车种真链接、
 * 不删 cms_block 732 / 8364 的数据（保持 publish，便于退回）。
 *
 * 用法：wp eval-file 本脚本 --path=D:\ats-site\public_html --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认，只打印）/ real（写入）
 * 可重复跑：靠「当前 meta 是否还存在或是否等于目标值」判定，正式跑后再 dry 应为 0 命中。
 * 退回：按 dry 打印的原值把 meta 加回去，或用改站前备份
 *       C:\ats-backups\db\db_20261114_2250.sql 还原。
 */
global $wpdb;

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) { echo "MODE must be dry|real\n"; exit(2); }
echo "MODE=$MODE\n";

// 演示设置键：除了 design 之外都要删掉
$DROP_KEYS = array(
    '_menu_item_block',
    '_menu_item_dropdown-ajax',
    '_menu_item_height',
    '_menu_item_image-type',
    '_menu_item_padding',
    '_menu_item_scroll',
    '_menu_item_style_aside',
);
$TARGETS = array(
    29012 => 'Main navigation(67) / Home',
    29013 => 'Mobile navigation(68) / Home',
    29014 => 'Main menu left(71) / Home',
    28970 => 'Main navigation(67) / Shop',
);

$hits = array();
foreach ($TARGETS as $pid => $label) {
    $rows = $wpdb->get_results($wpdb->prepare(
        "SELECT meta_key, meta_value FROM {$wpdb->postmeta}
         WHERE post_id=%d ORDER BY meta_key", $pid), ARRAY_A);
    $cur = array();
    foreach ((array) $rows as $r) $cur[$r['meta_key']] = $r['meta_value'];
    foreach ($DROP_KEYS as $k) {
        if (array_key_exists($k, $cur) && (string) $cur[$k] !== '') {
            $hits[] = array($pid, $label, $k, $cur[$k], 'DELETE');
        } elseif (array_key_exists($k, $cur)) {
            // 键在但值为空，也删掉，避免残留空键
            $hits[] = array($pid, $label, $k, '(空)', 'DELETE');
        }
    }
    $design = isset($cur['_menu_item_design']) ? $cur['_menu_item_design'] : '(无)';
    if ($design !== 'default') {
        $hits[] = array($pid, $label, '_menu_item_design', $design, 'SET default');
    }
}

echo "MEGA_HITS=" . count($hits) . "\n";
echo "  菜单项 | 位置 | meta 键 | 当前值 | 动作\n";
foreach ($hits as $h) {
    echo '  ' . $h[0] . ' | ' . $h[1] . ' | ' . $h[2] . ' | '
        . mb_substr((string) $h[3], 0, 40) . ' | ' . $h[4] . "\n";
}

if ($MODE !== 'real') { echo "DRY_DONE\n"; exit(0); }

// ---- real ----
$done = 0;
foreach ($hits as $h) {
    list($pid, $label, $key, $old, $action) = $h;
    if ($action === 'DELETE') {
        delete_post_meta((int) $pid, $key);
    } else {
        update_post_meta((int) $pid, $key, 'default');
    }
    $done++;
}
echo "  MEGA_META_WRITTEN=$done\n";

// 复读校验：四个菜单项应无 block、design 全为 default，菜单项本身还在
$bad = 0;
foreach ($TARGETS as $pid => $label) {
    $p = get_post($pid);
    $block = get_post_meta($pid, '_menu_item_block', true);
    $design = get_post_meta($pid, '_menu_item_design', true);
    $obj = get_post_meta($pid, '_menu_item_object_id', true);
    $status = $p ? $p->post_status : '?';
    $ok = ($p && $block === '' && $design === 'default');
    if (!$ok) $bad++;
    echo '  VERIFY ' . $pid . ' 存在=' . ($p ? '是' : '否')
        . ' block=' . ($block === '' ? '无' : $block)
        . ' design=' . ($design === '' ? '无' : $design)
        . ' object_id=' . $obj . ' status=' . $status
        . ($ok ? ' OK' : ' BAD') . "\n";
}

// 五个车种真链接必须原地不动
$children = $wpdb->get_results(
    "SELECT p.ID, p.post_status, pm.meta_value AS url
     FROM {$wpdb->posts} p
     INNER JOIN {$wpdb->postmeta} pm ON pm.post_id=p.ID AND pm.meta_key='_menu_item_url'
     WHERE p.post_type='nav_menu_item' AND p.ID BETWEEN 32815 AND 32824
       AND pm.meta_value LIKE '%filter_vehicle-model%'
     ORDER BY p.ID", ARRAY_A);
echo '  VERIFY_VEHICLE_LINKS=' . count((array) $children) . " (应为 10)\n";
if (count((array) $children) !== 10) $bad++;

echo 'VERIFY_BAD=' . $bad . "\n";
echo "MEGA_FIX_DONE\n";
