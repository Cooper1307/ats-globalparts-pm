<?php
/**
 * 线上只读探针 #2（一次性，跑完立刻删）。
 *
 * 目的：核实两个异常——
 *   a) 探针 #1 读到 WP_VERSION=7.1.4，这个正式版本号不存在，需交叉取证
 *   b) 线上商品只有 12 件，需看它们到底是什么
 *
 * 全部只读：只 SELECT 和读文件，不写库、不改配置。
 * 输出不含任何口令、密钥、路径细节；主题/插件只列名字与版本。
 */
header('Content-Type: text/plain; charset=utf-8');

require_once dirname(__FILE__) . '/wp-load.php';

global $wpdb;

echo "ATS_FACTS_OK\n";

// ── 1. 版本三重取证 ──
echo 'BLOGINFO_VERSION=' . get_bloginfo('version') . "\n";
// 从核心文件读真实版本常量（绕开任何对 get_bloginfo 的干预）
$ver_file = dirname(__FILE__) . '/wp-includes/version.php';
if (file_exists($ver_file)) {
    $src = file_get_contents($ver_file);
    if (preg_match("/\\\$wp_version\s*=\s*'([^']+)'/", $src, $m)) {
        echo 'VERSION_PHP=' . $m[1] . "\n";
    }
}
// ABSPATH 也能说明装在哪
if (defined('ABSPATH')) {
    echo 'ABSPATH_SET=' . (strlen(ABSPATH) > 0 ? 'yes' : 'no') . "\n";
}

// ── 2. 主题与插件 ──
echo 'THEME=' . wp_get_theme()->get('Name') . ' ' . wp_get_theme()->get('Version') . "\n";
$plugins = get_plugins();
$active = (array) get_option('active_plugins');
echo 'PLUGIN_COUNT=' . count($plugins) . ' ACTIVE=' . count($active) . "\n";
foreach ($plugins as $file => $info) {
    $on = in_array($file, $active, true) ? 'ON' : 'off';
    echo 'PLUGIN|' . $on . '|' . $info['Name'] . '|' . $info['Version'] . "\n";
}

// ── 3. 12 件商品到底是什么 ──
$prods = $wpdb->get_results(
    "SELECT ID, post_title, post_status, post_date
     FROM {$wpdb->posts}
     WHERE post_type = 'product'
     ORDER BY post_date LIMIT 30"
);
echo 'PRODUCT_ROWS=' . count($prods) . "\n";
foreach ($prods as $p) {
    echo 'PROD|' . $p->ID . '|' . $p->post_status . '|' . $p->post_date . '|' . $p->post_title . "\n";
}
// 各状态计数
$st = $wpdb->get_results(
    "SELECT post_status, COUNT(*) c FROM {$wpdb->posts}
     WHERE post_type = 'product' GROUP BY post_status"
);
foreach ($st as $s) {
    echo 'PROD_STAT|' . $s->post_status . '|' . $s->c . "\n";
}

// ── 4. 站点基本盘 ──
echo 'SITE_NAME=' . get_option('blogname') . "\n";
echo 'USERS=' . (int) $wpdb->get_var("SELECT COUNT(*) FROM {$wpdb->users}") . "\n";
echo 'ORDERS=' . (int) $wpdb->get_var(
    "SELECT COUNT(*) FROM {$wpdb->posts} WHERE post_type IN ('shop_order','shop_order_placehold')"
) . "\n";
// WooCommerce 是否激活（决定商品表结构）
echo 'WC_ACTIVE=' . (in_array('woocommerce/woocommerce.php', $active, true) ? 'yes' : 'no') . "\n";
// 通用选项里存的版本号
echo 'OPT_WP_VERSION=' . (string) get_option('wp_version') . "\n";

echo "ATS_FACTS_END\n";
