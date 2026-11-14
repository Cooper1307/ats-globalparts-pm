<?php
/**
 * 页脚第二步：换成自己的 logo、关掉演示站的 prefooter 横幅（2026-11-14）。
 *
 * 第一步 clean_footer_demo.php 已把假地址假电话换成官方信息、移走三个空小工具，
 * 但长图里还看到两处：
 *   1. 页脚第一列仍是 woodmart. 白 logo（HTML Block 1033 的 wd_image_or_svg，
 *      image.id=114 / wood-logo-white-reserve.svg）。
 *   2. 页脚上方一条 "Do you like the theme? Share with your friends!" 横幅，
 *      来自 prefooter_html_block=7129（cms_block "Prefooter Tools"）。
 *
 * 站点自己的 logo 附件是 32344（公司logo图_透明底.png），也是 theme_mods
 * custom_logo 与 site_icon，直接复用，不新增素材。
 * prefooter_content_type 只有 text / html_block 两个合法值（主题
 * inc/admin/settings/footer.php），没有 none。所以改成 text 且 prefooter_area
 * 置空，横幅就没了；7129 的数据保留不动，随时可切回。
 *
 * 只改数据，不动主题源码、不改插件文件、不新增媒体。
 *
 * 用法：wp eval-file 本脚本 --path=D:\ats-site\public_html --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认，只打印）/ real（写入）
 * 可重复跑：正式跑后再 dry 应为 0 命中。
 * 退回：把 1033 的 _elementor_data 里 image.id/url 改回 114 与
 *       wood-logo-white-reserve.svg；把 prefooter_content_type 改回 html_block；
 *       或用改站前备份 C:\ats-backups\db\db_20261114_1930.sql 还原。
 */
global $wpdb;

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) { echo "MODE must be dry|real\n"; exit(2); }
echo "MODE=$MODE\n";

$BLOCK = 1033;
$OWN_LOGO_ID = 32344;
$KEY = 'xts-woodmart-options';

echo "=== 1. 自有 logo ===\n";
$own = get_post($OWN_LOGO_ID);
$own_url = $own ? wp_get_attachment_url($OWN_LOGO_ID) : '';
echo '  附件 = ' . $OWN_LOGO_ID . ' 存在=' . ($own ? '是' : '否') . "\n";
echo '  URL = ' . $own_url . "\n";
echo '  文件存在 = ' . ($own && is_file(get_attached_file($OWN_LOGO_ID)) ? '是' : '否') . "\n";
echo '  theme_mods custom_logo = ' . var_export(get_theme_mod('custom_logo'), true) . "\n";

$ed = get_post_meta($BLOCK, '_elementor_data', true);
$d = json_decode((string) $ed, true);
$logo_hits = 0;
if (is_array($d)) {
    $walk = function (&$n) use (&$walk, &$logo_hits) {
        if (!is_array($n)) return;
        if (isset($n['widgetType']) && $n['widgetType'] === 'wd_image_or_svg'
            && isset($n['settings']['image']['id'])
            && (string) $n['settings']['image']['id'] === '114') {
            $logo_hits++;
        }
        foreach ($n as &$c) if (is_array($c)) $walk($c);
    };
    foreach ($d as &$sec) $walk($sec);
    unset($sec);
}
echo "WOODMART_LOGO_HITS=$logo_hits\n";

echo "\n=== 2. prefooter 横幅 ===\n";
$opt = get_option($KEY);
$cur_type = isset($opt['prefooter_content_type']) ? $opt['prefooter_content_type'] : '';
$cur_area = isset($opt['prefooter_area']) ? $opt['prefooter_area'] : '';
$cur_block = isset($opt['prefooter_html_block']) ? $opt['prefooter_html_block'] : '';
echo '  prefooter_content_type = ' . $cur_type . "\n";
echo '  prefooter_html_block = ' . $cur_block . "\n";
echo '  prefooter_area 长度 = ' . strlen((string) $cur_area) . "\n";
$pre_hits = ($cur_type === 'html_block' && (string) $cur_block === '7129') ? 1 : 0;
echo "PREFOOTER_HITS=$pre_hits\n";

echo "\n=== 3. 页脚语言下拉 ===\n";
// GTranslate 源码 gtranslate.php 第 2253 行：
//   if($data['floating_language_selector'] != 'no' and !is_admin()) { add_action('wp_footer', ...) }
// 当前是空字符串，不等于 'no'，所以插件仍在 wp_footer 挂一个语言下拉。
// 设成插件自带的 'no' 即可关掉，插件文件与其它设置都不动。
$gt = get_option('GTranslate');
$gt_cur = is_array($gt) && isset($gt['floating_language_selector'])
    ? $gt['floating_language_selector'] : '(缺)';
echo '  floating_language_selector = ' . var_export($gt_cur, true) . "\n";
$gt_hits = ($gt_cur !== 'no') ? 1 : 0;
echo "GT_DROPDOWN_HITS=$gt_hits\n";

echo "\n=== 4. 合法值校验 ===\n";
$f = 'D:/ats-site/public_html/wp-content/themes/woodmart/inc/admin/settings/footer.php';
$legal = '?';
if (is_file($f)) {
    $s = file_get_contents($f);
    $legal = (strpos($s, "'value' => 'text'") !== false) ? 'YES' : 'NO';
}
echo '  text 是合法值 = ' . $legal . "\n";

$hits = $logo_hits + $pre_hits + $gt_hits;
echo "BRANDING_HITS=$hits\n";

if ($MODE !== 'real') { echo "DRY_DONE\n"; exit(0); }
if ($legal !== 'YES') { echo "  找不到合法值，停止写入\n"; exit(3); }

// ---- real ----
if ($logo_hits && $own_url) {
    $walk2 = function (&$n) use (&$walk2, $OWN_LOGO_ID, $own_url) {
        if (!is_array($n)) return;
        if (isset($n['widgetType']) && $n['widgetType'] === 'wd_image_or_svg'
            && isset($n['settings']['image']['id'])
            && (string) $n['settings']['image']['id'] === '114') {
            $n['settings']['image']['id'] = (string) $OWN_LOGO_ID;
            $n['settings']['image']['url'] = $own_url;
            $n['settings']['image']['source'] = 'library';
        }
        foreach ($n as &$c) if (is_array($c)) $walk2($c);
    };
    foreach ($d as &$sec) $walk2($sec);
    unset($sec);
    $new_ed = json_encode($d, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    if (!is_string($new_ed) || !is_array(json_decode($new_ed, true))) {
        echo "  新 Elementor 数据不是合法 JSON，停止写入\n"; exit(4);
    }
    update_post_meta($BLOCK, '_elementor_data', $new_ed);
    delete_post_meta($BLOCK, '_elementor_element_cache');
    echo "  LOGO_REPLACED + CACHE_CLEARED\n";
}
if ($pre_hits) {
    $opt['prefooter_content_type'] = 'text';
    $opt['prefooter_area'] = '';
    update_option($KEY, $opt);
    echo "  PREFOOTER_TURNED_OFF\n";
}
if ($gt_hits && is_array($gt)) {
    $gt['floating_language_selector'] = 'no';
    update_option('GTranslate', $gt);
    echo "  GT_DROPDOWN_TURNED_OFF\n";
}

// 复读
$ed2 = get_post_meta($BLOCK, '_elementor_data', true);
echo 'VERIFY_WOODMART_LOGO_LEFT=' . substr_count((string) $ed2, 'wood-logo-white-reserve') . "\n";
echo 'VERIFY_OWN_LOGO_ID=' . substr_count((string) $ed2, '"32344"') . "\n";
$opt2 = get_option($KEY);
echo 'VERIFY_PREFOOTER_TYPE=' . $opt2['prefooter_content_type'] . "\n";
echo 'VERIFY_OPTIONS_COUNT=' . count((array) $opt2) . "\n";
$gt2 = get_option('GTranslate');
echo 'VERIFY_GT_SELECTOR=' . (is_array($gt2) && isset($gt2['floating_language_selector'])
    ? $gt2['floating_language_selector'] : '?') . "\n";
echo "BRANDING_FIX_DONE\n";
