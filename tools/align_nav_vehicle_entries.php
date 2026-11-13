<?php
/**
 * 一期界面基准对齐：把五个车种入口加进主导航与移动导航的顶层。
 *
 * 现状（2026-11-13 只读实测）：
 *   已有一个「车种入口」菜单（term_id 91），5 项中文标题、网址是筛选链接，
 *   但它没挂到任何主题位置，所以前台首页看不到。主题只认 main-menu(菜单 67)
 *   与 mobile-menu(菜单 68) 两个位置，分别指向「Main navigation」和「Mobile navigation」。
 * 改法：
 *   在 67 / 68 各新建 5 个自定义菜单项，英文显示名，网址沿用菜单 91 里已有的
 *   筛选链接（相对地址 /shop/?filter_vehicle-model=xxx，不写死本地回环地址），
 *   排在现有项之后。菜单 91 不删不改，留在后台当原始记录。
 * 只新增菜单项，不改商品、不改分类、不改主题源码、不装插件。
 *
 * 用法：wp eval-file 本脚本 --path=D:\ats-site\public_html --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认，只打印）/ real（写入）
 * 可重复跑：已存在同名菜单项就跳过，正式跑后再 dry 应为 0 命中。
 * 退回：删掉新建的 10 个 nav_menu_item 记录及其 postmeta 即可；
 *       或直接用改站前备份 D:\ats-site\env\backup\db_20261113_1431.sql 还原。
 */
global $wpdb;

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) {
    echo "MODE must be dry|real\n";
    exit(2);
}

require_once ABSPATH . 'wp-admin/includes/nav-menu.php';

$TARGET_MENUS = array(67 => 'Main navigation', 68 => 'Mobile navigation');

// 网址用相对地址：换正式域名时不会卡在 127.0.0.1:8080
$ENTRIES = array(
    array('Manual Pallet Truck',    '/shop/?filter_vehicle-model=manual-pallet-truck'),
    array('Electric Pallet Truck',  '/shop/?filter_vehicle-model=electric-pallet-truck'),
    array('Electric Stacker',       '/shop/?filter_vehicle-model=electric-stacker'),
    array('Reach Truck',            '/shop/?filter_vehicle-model=reach-truck'),
    array('Counterbalance Forklift','/shop/?filter_vehicle-model=counterbalance-forklift'),
);

echo "MODE=$MODE\n";
$hits = array();
foreach ($TARGET_MENUS as $menu_id => $menu_name) {
    $exists = $wpdb->get_col($wpdb->prepare(
        "SELECT p.post_title FROM {$wpdb->posts} p
         JOIN {$wpdb->term_relationships} tr ON tr.object_id=p.ID
         WHERE tr.term_taxonomy_id=(SELECT term_taxonomy_id FROM {$wpdb->term_taxonomy}
                                    WHERE term_id=%d AND taxonomy='nav_menu' LIMIT 1)
           AND p.post_type='nav_menu_item' AND p.post_status='publish'", $menu_id));
    $exists = array_map('strval', $exists);
    $max_order = (int) $wpdb->get_var($wpdb->prepare(
        "SELECT MAX(p.menu_order) FROM {$wpdb->posts} p
         JOIN {$wpdb->term_relationships} tr ON tr.object_id=p.ID
         WHERE tr.term_taxonomy_id=(SELECT term_taxonomy_id FROM {$wpdb->term_taxonomy}
                                    WHERE term_id=%d AND taxonomy='nav_menu' LIMIT 1)
           AND p.post_type='nav_menu_item'", $menu_id));
    $pos = $max_order;
    foreach ($ENTRIES as $e) {
        list($title, $url) = $e;
        if (in_array($title, $exists, true)) {
            continue;   // 已加过，不算命中
        }
        $pos++;
        $hits[] = array($menu_id, $menu_name, $title, $url, $pos);
    }
}

echo "HITS=" . count($hits) . "\n";
foreach ($hits as $h) {
    echo "  menu={$h[0]}({$h[1]}) | {$h[2]} | {$h[3]} | order={$h[4]}\n";
}

if ($MODE === 'real' && $hits) {
    foreach ($hits as $h) {
        $new_id = wp_update_nav_menu_item((int) $h[0], 0, array(
            'menu-item-title'  => $h[2],
            'menu-item-url'    => $h[3],
            'menu-item-type'   => 'custom',
            'menu-item-status' => 'publish',
            'menu-item-position' => (int) $h[4],
        ));
        if (is_wp_error($new_id) || ! $new_id) {
            echo "  写入失败: {$h[2]} @ {$h[1]}\n";
        } else {
            echo "  OK id=$new_id | {$h[2]} @ {$h[1]}\n";
        }
    }
    // 菜单项计数与网址由 WordPress 自己维护，这里只清一下菜单缓存
    clean_term_cache(array_keys($TARGET_MENUS), 'nav_menu');
}

echo ($MODE === 'real' ? 'NAV_DONE' : 'DRY_DONE') . "\n";
