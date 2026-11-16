<?php
/**
 * 把商品卡片样式从「信息浮在图上」换成「标题在图下方常驻」（2026-11-14）。
 *
 * 只读核实：主题选项 products_hover='info'（Full info on image），
 * 是「Home Tools」演示站留下的设置。主题源码
 *   themes/woodmart/css/parts/woo-product-loop-info.css
 * 里 .wd-product.wd-hover-info .top-information 是 position:absolute; top:25px，
 * 标题本来就浮在图片上，.bottom-information 也在 top:calc(100% - 20px)，
 * 所以分类页看起来标题与价格压在图上。**不是 CSS 坏了，是选错样式。**
 *
 * 主题自带可选值（inc/admin/settings/product-archive.php 第 141 行起）：
 *   info | info-alt | alt | icons | quick | button | base | standard | tiled
 *   | fw-button | new(buttons-on-hover)
 * 其中 standard（Standard button）把标题、价格、按钮放回图片下方常驻，
 * 最适合配件目录。配套 CSS woo-product-loop.css 等已在主题里，不需新增文件。
 *
 * 只改 xts-woodmart-options 数组里的一项，不改主题源码、不写自定义 CSS、
 * 不动商品数据。改完清主题生成的 CSS 缓存，让前台立刻生效。
 *
 * 用法：wp eval-file 本脚本 --path=D:\ats-site\public_html --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认，只打印）/ real（写入）
 * 可重复跑：正式跑后再 dry 应为 0 命中。
 * 退回：把 products_hover 改回 info，或用改站前备份 db_20261114_1841.sql 还原。
 */
global $wpdb;

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) { echo "MODE must be dry|real\n"; exit(2); }
echo "MODE=$MODE\n";

$KEY = 'xts-woodmart-options';
$FIELD = 'products_hover';
$OLD = 'info';
$NEW = 'standard';

$opt = get_option($KEY);
if (!is_array($opt)) { echo "  主题选项不是数组，停止\n"; exit(3); }

$cur = isset($opt[$FIELD]) ? (string) $opt[$FIELD] : '(缺)';
echo 'OPTIONS_COUNT=' . count($opt) . "\n";
echo 'CURRENT=' . $cur . "\n";
echo 'TARGET=' . $NEW . "\n";
echo 'HOVER_TYPE=' . (isset($opt['products_hover_type']) ? $opt['products_hover_type'] : '?') . "\n";

// 确认目标值是主题自带合法值，避免写进一个不存在的样式
$settings_file = 'D:/ats-site/public_html/wp-content/themes/woodmart/inc/admin/settings/product-archive.php';
$legal = '?';
if (is_file($settings_file)) {
    $src = file_get_contents($settings_file);
    $legal = (strpos($src, "'value' => '" . $NEW . "'") !== false) ? 'YES' : 'NO';
}
echo 'TARGET_IS_LEGAL=' . $legal . "\n";

$hits = ($cur === $OLD) ? 1 : 0;
echo "HOVER_HITS=$hits\n";
if ($hits) echo '  ' . $FIELD . ' : ' . $cur . ' -> ' . $NEW . "\n";

if ($MODE !== 'real') { echo "DRY_DONE\n"; exit(0); }

// ---- real ----
if (!$hits) { echo "  已是目标值，无需写入\n"; }
else {
    if ($legal !== 'YES') { echo "  目标样式不在主题可选值里，停止写入\n"; exit(4); }
    $opt[$FIELD] = $NEW;
    update_option($KEY, $opt);
    echo "  HOVER_UPDATED\n";

    // 主题会按选项缓存生成的 CSS，清掉让前台立刻用新样式
    $cache_keys = $wpdb->get_col(
        "SELECT option_name FROM {$wpdb->options}
         WHERE option_name LIKE 'xts-%-css-data'
            OR option_name LIKE '%transient%woodmart%'
            OR option_name LIKE '%transient%xts%'");
    $n = 0;
    foreach ((array) $cache_keys as $k) {
        $name = preg_replace('/^_transient_timeout_/', '', $k);
        $name = preg_replace('/^_transient_/', '', $name);
        delete_option($k);
        delete_transient($name);
        $n++;
    }
    echo "  CSS_CACHE_CLEARED=$n\n";
}

// 复读校验
$opt2 = get_option($KEY);
echo 'VERIFY=' . (is_array($opt2) && isset($opt2[$FIELD]) ? $opt2[$FIELD] : '?') . "\n";
echo 'VERIFY_OPTIONS_COUNT=' . (is_array($opt2) ? count($opt2) : '?') . "\n";
echo "HOVER_FIX_DONE\n";
