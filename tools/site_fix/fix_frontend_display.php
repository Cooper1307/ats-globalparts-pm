<?php
/**
 * 修首页与标题栏的显示问题（2026-11-13 浏览器实测后）。
 *
 * 浏览器无头渲染看到四处一眼不对的地方：
 *  1. 主导航被五个车种入口撑成两行，Reach Truck 与 Counterbalance Forklift 掉到第二行
 *  2. 首页顶着一块大蓝横幅写着「Home」，占首屏近三分之一
 *  3. 左下角浮着 EN 英国旗切换器（gtranslate 插件的浮动模式），盖住正文
 *  4. 顶栏右侧 Kent 5491 W 6th St / (480) 555-0103 是模板假地址假电话
 *
 * 改法（只改本地数据库，不改主题源码、不改线上）：
 *  1. 五个车种项改挂到新建父项「Shop by Vehicle」下做二级菜单，主导航一行放得下
 *  2. 首页写 _woodmart_title_off=1（首页未用 Elementor 构建，WoodMart 走 postmeta）
 *  3. gtranslate 的浮动模式关掉，保留插件本身与其它功能
 *  4. Header Builder 里两个 infobox 的假文字清空，图标与位置留着，不编造新值
 *
 * 用法：wp eval-file 本脚本 --path=D:\ats-site\public_html --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认，只打印）/ real（写入）
 * 可重复跑：正式跑后再 dry 应为 0 命中。
 * 退回：用改站前备份 D:\ats-site\env\backup\db_20261113_1828.sql 还原；
 *       每项的退回办法写在 进度汇报/20261113_前端显示问题修复记录.md。
 */
global $wpdb;

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) {
    echo "MODE must be dry|real\n";
    exit(2);
}

echo "MODE=$MODE\n";

// ---------- 1. 导航：五个车种并入一个父项 ----------
$VEHICLE_TITLES = array('Manual Pallet Truck', 'Electric Pallet Truck',
    'Electric Stacker', 'Reach Truck', 'Counterbalance Forklift');
$PARENT_TITLE = 'Shop by Vehicle';
$MENUS = array(67 => 'Main navigation', 68 => 'Mobile navigation');

$nav_hits = array();
foreach ($MENUS as $menu_id => $menu_name) {
    $items = wp_get_nav_menu_items($menu_id, array('post_status' => 'publish'));
    $parent = null;
    $children = array();
    foreach ($items as $it) {
        if ($it->title === $PARENT_TITLE && (int) $it->menu_item_parent === 0) {
            $parent = $it;
        }
        if (in_array($it->title, $VEHICLE_TITLES, true)) {
            $children[$it->ID] = $it;
        }
    }
    $need_parent = ($parent === null);
    $need_move = array();
    foreach ($children as $it) {
        if (!$parent || (int) $it->menu_item_parent !== (int) $parent->ID) {
            $need_move[] = $it;
        }
    }
    if ($need_parent || $need_move) {
        $nav_hits[] = array('menu_id' => $menu_id, 'menu_name' => $menu_name,
            'need_parent' => $need_parent, 'need_move' => $need_move,
            'parent_id' => $parent ? (int) $parent->ID : 0,
            'max_order' => max(array_map(function ($x) { return (int) $x->menu_order; },
                                        (array) $items)));
    }
}
echo "NAV_HITS=" . count($nav_hits) . "\n";
foreach ($nav_hits as $h) {
    echo "  menu={$h['menu_id']}({$h['menu_name']}) | 建父项="
        . ($h['need_parent'] ? '是' : '否') . " | 需改挂 " . count($h['need_move']) . " 项\n";
    foreach ($h['need_move'] as $it) {
        echo "    {$it->ID} | {$it->title} -> $PARENT_TITLE 下级\n";
    }
}

// ---------- 2. 首页标题栏 ----------
$front = (int) get_option('page_on_front');
$title_off = get_post_meta($front, '_woodmart_title_off', true);
$title_hits = array();
if ((string) $title_off !== '1' && $front) {
    $title_hits[] = array($front, $title_off, '1');
}
echo "TITLE_OFF_HITS=" . count($title_hits) . "\n";
foreach ($title_hits as $t) {
    echo "  首页 {$t[0]} | _woodmart_title_off 现在=" . var_export($t[1], true) . " -> 1\n";
}

// ---------- 3. gtranslate 浮动切换器 ----------
$gt = get_option('GTranslate');
$gt_hits = array();
if (is_array($gt)) {
    // 浮动模式常见键：float / widget_style / flags_location，逐个列出候选
    $candidates = array();
    foreach ($gt as $k => $v) {
        if (preg_match('/float|position|widget|style|show|display|flag/i', $k)) {
            $candidates[$k] = $v;
        }
    }
    echo "GTRANSLATE_CANDIDATES=" . json_encode($candidates, JSON_UNESCAPED_UNICODE) . "\n";
    // 实测键名：floating_language_selector=bottom_left 与 widget_look=float。
    // 只改这两个：把位置置空、外观改回普通下拉，插件与其它设置一律不动。
    if (isset($gt['floating_language_selector']) && $gt['floating_language_selector'] !== '') {
        $gt_hits[] = array('floating_language_selector', $gt['floating_language_selector'], '');
    }
    if (isset($gt['widget_look']) && (string) $gt['widget_look'] === 'float') {
        $gt_hits[] = array('widget_look', $gt['widget_look'], 'dropdown');
    }
} else {
    echo "GTRANSLATE_OPTION=不是数组(" . gettype($gt) . ")\n";
}
echo "GTRANSLATE_HITS=" . count($gt_hits) . "\n";
foreach ($gt_hits as $g) {
    echo "  {$g[0]} : " . var_export($g[1], true) . " -> " . var_export($g[2], true) . "\n";
}

// ---------- 4. Header Builder 里的假地址假电话 ----------
$FAKE = array('Kent 5491 W 6th St', '(480) 555-0103');
$header_key = 'whb_header_' . str_replace('header_', '', (string) get_option('whb_main_header'));
if (!$header_key || $header_key === 'whb_header_') $header_key = 'whb_header_383034';
$header = get_option($header_key);
$fake_hits = array();
if (is_array($header) && isset($header['structure'])) {
    $walk = function (&$node, $path) use (&$walk, &$fake_hits, $FAKE) {
        if (!is_array($node)) return;
        if (isset($node['title']) && is_array($node['title'])
            && isset($node['title']['value'])
            && in_array($node['title']['value'], $FAKE, true)) {
            $fake_hits[] = array($path, $node['title']['value']);
        }
        foreach ($node as $k => &$v) {
            if (is_array($v)) $walk($v, $path . '/' . $k);
        }
    };
    $walk($header, '');
}
echo "HEADER_KEY=$header_key\n";
echo "FAKE_INFOBOX_HITS=" . count($fake_hits) . "\n";
foreach ($fake_hits as $f) echo "  {$f[0]} | 假值 = {$f[1]} -> 清空\n";

if ($MODE !== 'real') {
    echo "DRY_DONE\n";
    exit(0);
}

// ================= real =================
// 1. 导航
foreach ($nav_hits as $h) {
    $parent_id = $h['parent_id'];
    if ($h['need_parent']) {
        $new = wp_update_nav_menu_item($h['menu_id'], 0, array(
            'menu-item-title'  => $PARENT_TITLE,
            'menu-item-url'    => '',
            'menu-item-status' => 'publish',
            'menu-item-type'   => 'custom',
            'menu-item-position' => $h['max_order'] + 1,
        ));
        if (is_wp_error($new)) {
            echo "  建父项失败: " . $new->get_error_message() . "\n";
            continue;
        }
        $parent_id = (int) $new;
        echo "  CREATED parent {$h['menu_id']} id=$parent_id\n";
    }
    foreach ($h['need_move'] as $it) {
        $res = wp_update_nav_menu_item($h['menu_id'], (int) $it->ID, array(
            'menu-item-parent-id' => $parent_id,
            'menu-item-title'     => $it->title,
            'menu-item-url'       => $it->url,
            'menu-item-status'    => 'publish',
            'menu-item-type'      => $it->type,
            'menu-item-position'  => (int) $it->menu_order,
        ));
        echo "  MOVED {$it->ID} {$it->title} -> parent $parent_id : "
            . (is_wp_error($res) ? '失败' : 'OK') . "\n";
    }
}

// 2. 首页标题栏
foreach ($title_hits as $t) {
    update_post_meta($t[0], '_woodmart_title_off', '1');
    echo "  TITLE_OFF 首页 {$t[0]} 已关\n";
}

// 3. gtranslate
if ($gt_hits && is_array($gt)) {
    foreach ($gt_hits as $g) $gt[$g[0]] = $g[2];
    update_option('GTranslate', $gt);
    echo "  GTRANSLATE 浮动已关（改了 " . count($gt_hits) . " 个键）\n";
}

// 4. 假地址假电话
if ($fake_hits && is_array($header)) {
    $clear = function (&$node) use (&$clear, $FAKE) {
        if (!is_array($node)) return;
        if (isset($node['title']) && is_array($node['title'])
            && isset($node['title']['value'])
            && in_array($node['title']['value'], $FAKE, true)) {
            $node['title']['value'] = '';
        }
        foreach ($node as &$v) if (is_array($v)) $clear($v);
    };
    $clear($header);
    update_option($header_key, $header);
    echo "  FAKE_INFOBOX 已清空 " . count($fake_hits) . " 处\n";
}

echo "FRONTEND_FIX_DONE\n";
