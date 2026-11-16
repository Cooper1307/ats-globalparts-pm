<?php
/**
 * 把模板留下的假菜单收拾成真实可用的导航。
 * 用法：php wp-cli.phar eval-file clean_template_menu.php [dry|real] --path=... --allow-root --user=1
 *
 * 做法：假的改草稿（不删，随时能恢复），保留的把网址指对，
 * 页脚菜单改成能直接找货的真实入口。
 */
$mode = isset($args[0]) ? $args[0] : 'dry';
if (!in_array($mode, array('dry', 'real'), true)) { fwrite(STDERR, "模式只能是 dry 或 real\n"); exit(2); }

global $wpdb;
$base = rtrim((string)$wpdb->get_var(
    "SELECT option_value FROM {$wpdb->options} WHERE option_name='siteurl' LIMIT 1"), '/') . '/';

// 只依赖 $wpdb 写菜单网址，静态分析也能识别
function ats_set_menu_url($post_id, $url) {
    global $wpdb;
    $exists = $wpdb->get_var($wpdb->prepare(
        "SELECT meta_id FROM {$wpdb->postmeta} WHERE post_id=%d AND meta_key='_menu_item_url' LIMIT 1", $post_id));
    if ($exists) {
        $wpdb->update($wpdb->postmeta, array('meta_value' => $url), array('meta_id' => $exists));
    } else {
        $wpdb->insert($wpdb->postmeta,
            array('post_id' => $post_id, 'meta_key' => '_menu_item_url', 'meta_value' => $url));
    }
}

// 1. 改草稿隐藏的模板假菜单项（ID => 原因）
$hide = array(
    // 页脚三组：假社交/女装促销、假门店、占位链接
    28951 => 'Instagram 占位', 28952 => 'New Collection', 28953 => 'Woman Dress',
    28954 => 'Contact Us 占位', 28955 => 'Latest News 占位', 28956 => 'Purchase Theme',
    28965 => '假门店 New York', 28966 => '假门店 London', 28949 => '假门店 Edinburgh',
    28950 => '假门店 Los Angeles', 28967 => '假门店 Chicago', 28968 => '假门店 Las Vegas',
    28989 => 'Newsletter 占位', 28991 => 'FAQs 占位',
    28998 => 'Requires WPML plugin 穿帮文字',
    // 顶部右侧：卖主题的外链
    28973 => 'SPECIAL OFFER 占位', 28979 => 'PURCHASE THEME 外链',
    // 主导航里的模板演示子项与已撤下页面
    28983 => 'Shop Pages', 28984 => 'Product Loop', 28985 => 'Single Product', 28986 => 'Features',
    29003 => 'Shop Pages', 29004 => 'Product Loop', 29005 => 'Single Product', 29010 => 'Features',
    28971 => 'Blog（空）', 29007 => 'Blog（空）', 28987 => 'Blog（空）',
    28969 => 'Portfolio（空）', 28994 => 'Portfolio（空）', 29006 => 'Pages（空）',
    28978 => 'About us（模板）', 28993 => 'About us（模板）', 29008 => 'About us（模板）',
);

// 2. 网址指对（ID => 新网址）
$fix_url = array(
    29012 => $base, 29014 => $base, 29013 => $base,           // Home 三个菜单
    28990 => $base . 'contact-us/',                            // 顶栏 Contact Us
    28977 => $base . 'contact-us/',                            // 页脚 Contact Us
);

// 3. 页脚「useful links」六个占位改成真实入口（ID => 标题 + 网址）
$rewrite = array(
    28974 => array('Shop All Parts',     $base . 'shop/'),
    28975 => array('Body & Frame Parts', $base . 'product-category/body/'),
    28976 => array('Wheels & Castors',   $base . 'product-category/wheel/'),
    28980 => array('Handles & Controls', $base . 'product-category/handle/'),
    28981 => array('Track Your Order',   $base . 'parcel-panel/'),
);

echo "MODE=$mode\n隐藏假项=" . count($hide) . " 修网址=" . count($fix_url) . " 改造页脚=" . count($rewrite) . "\n";
if ($mode === 'dry') {
    echo "--- 隐藏样例 ---\n";
    foreach (array_slice($hide, 0, 3, true) as $id => $why) echo "  $id $why\n";
    echo "--- 首页指向 ---\n";
    foreach ($fix_url as $id => $u) echo "  $id -> $u\n";
    echo "DRY_DONE\n";
    exit(0);
}

$n_hide = 0;
foreach ($hide as $id => $why) {
    $r = $wpdb->update($wpdb->posts, array('post_status' => 'draft'), array('ID' => $id, 'post_type' => 'nav_menu_item'));
    if ($r !== false) $n_hide++;
}
echo "HIDE $n_hide 个假菜单项\n";

$n_url = 0;
foreach ($fix_url as $id => $u) {
    ats_set_menu_url($id, $u);
    $n_url++;
}
echo "FIX_URL $n_url 个网址\n";

$n_rw = 0;
foreach ($rewrite as $id => $pair) {
    $wpdb->update($wpdb->posts, array('post_title' => $pair[0], 'post_status' => 'publish'), array('ID' => $id));
    ats_set_menu_url($id, $pair[1]);
    $n_rw++;
}
echo "REWRITE $n_rw 个页脚入口\n";
echo "DONE\n";
