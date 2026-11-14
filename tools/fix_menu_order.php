<?php
/**
 * 修正主导航与手机导航的菜单项排序（2026-11-14）。
 *
 * 只读核实发现：11-13 补的五个车种项挂在父项 Shop by Vehicle 下，
 * 但父项 menu_order=9 排在五个子项（4~8）之后；手机导航里 Contact Us
 * 也夹在子项中间。WordPress 后台与部分主题按 menu_order 取菜单，
 * 顺序存错会导致展开顺序不清、以后维护容易踩坑。
 *
 * 目标顺序（两个菜单同口径）：
 *   1 Home
 *   2 Shop
 *   3 Shop by Vehicle      （父项）
 *   4 Manual Pallet Truck
 *   5 Electric Pallet Truck
 *   6 Electric Stacker
 *   7 Reach Truck
 *   8 Counterbalance Forklift
 *   9 Contact Us
 *
 * 只改 menu_order 字段，不调用 wp_update_nav_menu_item（它会触发重排、
 * 还会顺带改 parent/type 等）。草稿项不动，不影响前台。
 *
 * 用法：wp eval-file 本脚本 --path=D:\ats-site\public_html --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认，只打印）/ real（写入）
 * 可重复跑：正式跑后再 dry 应为 0 命中。
 * 退回：按 dry 打印的「旧排序」逐项改回，或用改站前备份 db_20261114_1726.sql 还原。
 */
global $wpdb;

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) { echo "MODE must be dry|real\n"; exit(2); }
echo "MODE=$MODE\n";

// 菜单 term ID => 期望顺序（菜单项 ID => 新排序值）
$TARGET = array(
    67 => array(                    // main-menu
        29012 => 1,                 // Home
        28970 => 2,                 // Shop
        32825 => 3,                 // Shop by Vehicle（父项）
        32815 => 4,                 // Manual Pallet Truck
        32816 => 5,                 // Electric Pallet Truck
        32817 => 6,                 // Electric Stacker
        32818 => 7,                 // Reach Truck
        32819 => 8,                 // Counterbalance Forklift
        28982 => 9,                 // Contact Us
    ),
    68 => array(                    // mobile-menu
        29013 => 1,                 // Home
        28972 => 2,                 // Shop
        32826 => 3,                 // Shop by Vehicle（父项）
        32820 => 4,                 // Manual Pallet Truck
        32821 => 5,                 // Electric Pallet Truck
        32822 => 6,                 // Electric Stacker
        32823 => 7,                 // Reach Truck
        32824 => 8,                 // Counterbalance Forklift
        28992 => 9,                 // Contact Us
    ),
);

$hits = array();          // 需要改的项
$missing = array();       // 目标里写了但库里找不到的项
$parent_bad = array();    // 父项归属不对的项

foreach ($TARGET as $tid => $want_map) {
    $tax = $wpdb->get_var($wpdb->prepare(
        "SELECT term_taxonomy_id FROM {$wpdb->term_taxonomy}
         WHERE term_id=%d AND taxonomy='nav_menu'", $tid));
    if (!$tax) { echo "  菜单 term $tid 不存在\n"; continue; }

    // 当前发布项：ID => 数组
    $rows = $wpdb->get_results($wpdb->prepare(
        "SELECT p.ID, p.menu_order, p.post_title, p.post_status
         FROM {$wpdb->posts} p
         INNER JOIN {$wpdb->term_relationships} tr ON tr.object_id=p.ID
         WHERE tr.term_taxonomy_id=%d AND p.post_type='nav_menu_item'
           AND p.post_status='publish'", $tax), ARRAY_A);
    $current = array();
    foreach ((array) $rows as $r) $current[(int) $r['ID']] = $r;

    // 父项 ID（按标题找，避免写死）
    $parent_id = 0;
    foreach ($want_map as $id => $ord) {
        if ($ord === 3) $parent_id = (int) $id;
    }

    echo "=== 菜单 term $tid ===\n";
    foreach ($want_map as $id => $want_order) {
        if (!isset($current[$id])) {
            $missing[] = array($tid, $id, $want_order);
            echo "  缺项 ID=$id（目标排序 $want_order）\n";
            continue;
        }
        $r = $current[$id];
        $title = $r['post_title'];
        if ($title === '') {
            $obj = (int) get_post_meta($id, '_menu_item_object_id', true);
            if ($obj) $title = get_the_title($obj);
        }
        $old = (int) $r['menu_order'];
        $pid = (int) get_post_meta($id, '_menu_item_menu_item_parent', true);

        // 子项（排序 4~8）必须挂在父项下
        if ($want_order >= 4 && $want_order <= 8 && $pid !== $parent_id) {
            $parent_bad[] = array($tid, $id, $title, $pid, $parent_id);
        }
        if ($old !== $want_order) {
            $hits[] = array($tid, (int) $id, $title, $old, $want_order);
        }
    }
}

echo "MISSING=" . count($missing) . "\n";
echo "PARENT_BAD=" . count($parent_bad) . "\n";
foreach ($parent_bad as $p) {
    echo "  term {$p[0]} ID={$p[1]} {$p[2]} 当前父={$p[3]} 应为={$p[4]}\n";
}
echo "MENU_ORDER_HITS=" . count($hits) . "\n";
echo "  term | ID    | 标题                        | 旧 | 新\n";
foreach ($hits as $h) {
    printf("  %-4d | %-5d | %-26s | %-2d | %d\n", $h[0], $h[1], mb_substr($h[2], 0, 26), $h[3], $h[4]);
}

if ($MODE !== 'real') { echo "DRY_DONE\n"; exit(0); }

// ---- real ----
if ($missing || $parent_bad) {
    echo "  存在缺项或父项归属异常，停止写入（先看上面清单）\n";
    exit(3);
}
$done = 0;
foreach ($hits as $h) {
    $r = $wpdb->update($wpdb->posts, array('menu_order' => $h[4]), array('ID' => $h[1]));
    if ($r !== false) { clean_post_cache($h[1]); $done++; }
    else { echo "  写入失败 ID={$h[1]}\n"; }
}
echo "MENU_ORDER_UPDATED=$done\n";

// 复读校验
$bad = 0;
foreach ($TARGET as $tid => $want_map) {
    foreach ($want_map as $id => $want_order) {
        $got = (int) $wpdb->get_var($wpdb->prepare(
            "SELECT menu_order FROM {$wpdb->posts} WHERE ID=%d", $id));
        if ($got !== $want_order) { $bad++; echo "  复核不符 ID=$id got=$got want=$want_order\n"; }
    }
}
echo "VERIFY_BAD=$bad\n";
echo "MENU_FIX_DONE\n";
