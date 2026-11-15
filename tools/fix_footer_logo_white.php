<?php
/**
 * 把页脚 logo 换成白色透明底版（2026-11-15）。
 *
 * 用户反馈：页脚深蓝底上，原深蓝色 ATS logo 与背景混成一片看不见。
 * 只读核实：页脚 cms_block 1033 的图片组件（widget id 7341eac）用附件
 * 32344「公司logo图_透明底.png」，1080x1080 RGBA，透明底，图形是
 * RGB(0,32,96) 深蓝。页头是白底、同一个原文件显示正常，所以不能改原文件。
 *
 * 做法：
 *   1. 生成白色版 PNG（把非透明像素改成白色，alpha 与形状一点不动），
 *      文件由 tools 外的临时脚本产出，落在本站 uploads/2026/11/。
 *   2. 把白色版注册为媒体库附件，照旧附件登记同样的 8 个尺寸。
 *   3. 只改 cms_block 1033 的 _elementor_data 里那一个 image 的 id / url，
 *      其余组件、文字、链接一字不动。
 *   4. 删掉 _elementor_element_cache，否则前台仍读旧缓存看不到变化。
 *
 * 不动：原附件 32344、页头、网站图标 site_icon、主题源码、插件文件。
 * 不联网、不装插件、不新增字体配色。
 *
 * 用法：wp eval-file 本脚本 --path=D:\ats-site\public_html --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认，只打印）/ real（写入）
 *   ATS_RESET=1 & REVIEW_MODE=real：把页脚图片换回原附件 32344
 * 可重复跑：靠「页脚 image.id 是否已经是白色版」判定，正式跑后再 dry 为 0。
 * 退回：ATS_RESET=1 换回，或用改站前备份
 *       C:\ats-backups\db\db_20261115_1345.sql 还原。
 */
global $wpdb;

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) { echo "MODE must be dry|real\n"; exit(2); }
echo "MODE=$MODE\n";

$BLOCK = 1033;
$OLD_ID = 32344;
$OLD_FILE = '公司logo图_透明底.png';
$NEW_FILE = 'ats-logo-white-transparent.png';
$NEW_TITLE = 'ATS logo 白色透明底（页脚用）';
$UPLOAD_SUB = '2026/11/';
$WIDGET_ID = '7341eac';

$uploads = wp_upload_dir();
$base_dir = $uploads['basedir'] . '/' . $UPLOAD_SUB;
$base_url = $uploads['baseurl'] . '/' . $UPLOAD_SUB;
// 前台一贯用 127.0.0.1:8080，这里跟旧 URL 保持同一域名写法
$new_url = 'http://127.0.0.1:8080/wp-content/uploads/' . $UPLOAD_SUB . $NEW_FILE;

echo "=== 文件检查 ===\n";
$files_ok = is_file($base_dir . $NEW_FILE);
echo '  白色版主文件 = ' . ($files_ok ? '在' : '缺') . ' ' . $base_dir . $NEW_FILE . "\n";
if (!$files_ok) { echo "ABORT：白色版文件不在，先跑生成脚本\n"; exit(3); }
$SIZES = array(
    'medium' => array(300, 300), 'large' => array(800, 800),
    'thumbnail' => array(150, 150), 'medium_large' => array(768, 768),
    'woocommerce_thumbnail' => array(430, 430),
    'woocommerce_single' => array(700, 700),
    'woocommerce_gallery_thumbnail' => array(150, 150),
    '220x30' => array(220, 30),
);
foreach ($SIZES as $name => $dim) {
    $f = 'ats-logo-white-transparent-' . $dim[0] . 'x' . $dim[1] . '.png';
    $ok = is_file($base_dir . $f);
    echo '  ' . str_pad($name, 34) . ($ok ? '在' : '缺') . "\n";
    if (!$ok) $files_ok = false;
}
if (!$files_ok) { echo "ABORT：有尺寸文件缺失\n"; exit(3); }

// 已注册的白色版附件（按标题找，避免每次 real 重复注册）
$new_id = (int) $wpdb->get_var($wpdb->prepare(
    "SELECT ID FROM {$wpdb->posts} WHERE post_type='attachment'
     AND post_title=%s ORDER BY ID DESC LIMIT 1", $NEW_TITLE));
echo '  已注册白色版附件 ID = ' . ($new_id ?: '无') . "\n";

$ed_raw = (string) get_post_meta($BLOCK, '_elementor_data', true);
$data = json_decode($ed_raw, true);
if (!is_array($data)) { echo "ABORT：页脚 _elementor_data 解析失败\n"; exit(4); }

// 只读查找图片 widget：不用引用，避免 foreach 生成副本后改不到原数组
$find_widget = function ($nodes) use (&$find_widget, $WIDGET_ID) {
    foreach ((array) $nodes as $n) {
        if (!is_array($n)) continue;
        if (($n['id'] ?? '') === $WIDGET_ID) return $n;
        if (!empty($n['elements'])) {
            $r = $find_widget($n['elements']);
            if ($r !== null) return $r;
        }
    }
    return null;
};
// 递归返回改过图片 id / url 的整棵数组
$set_widget_image = function ($nodes, $id, $url) use (&$set_widget_image, $WIDGET_ID) {
    foreach ((array) $nodes as $i => $n) {
        if (!is_array($n)) continue;
        if (($n['id'] ?? '') === $WIDGET_ID) {
            $nodes[$i]['settings']['image']['id'] = (string) $id;
            $nodes[$i]['settings']['image']['url'] = $url;
            return $nodes;
        }
        if (!empty($n['elements'])) {
            $nodes[$i]['elements'] = $set_widget_image($n['elements'], $id, $url);
        }
    }
    return $nodes;
};
$widget = $find_widget($data);
if ($widget === null) { echo "ABORT：找不到图片组件 $WIDGET_ID\n"; exit(4); }
$cur_id = (string) ($widget['settings']['image']['id'] ?? '');
$cur_url = (string) ($widget['settings']['image']['url'] ?? '');
echo "\n=== 页脚图片组件现状 ===\n";
echo '  widget = ' . $WIDGET_ID . '  image.id = ' . $cur_id . "\n";
echo '  image.url = ' . $cur_url . "\n";
echo '  image_size = ' . ($found['settings']['image_size'] ?? '?') . "\n";
echo '  _elementor_element_cache = '
    . (metadata_exists('post', $BLOCK, '_elementor_element_cache') ? '有' : '无') . "\n";

// 特殊模式：换回原附件
if (getenv('ATS_RESET') === '1') {
    echo "RESET_MODE=1\n";
    if ($MODE !== 'real') { echo "  设 REVIEW_MODE=real 才执行\nDRY_DONE\n"; exit(0); }
    $data = $set_widget_image($data, $OLD_ID,
        'http://127.0.0.1:8080/wp-content/uploads/' . $UPLOAD_SUB . $OLD_FILE);
    update_post_meta($BLOCK, '_elementor_data', wp_slash(json_encode($data, JSON_UNESCAPED_UNICODE)));
    delete_post_meta($BLOCK, '_elementor_element_cache');
    echo "  RESET_TO_ORIGINAL\nRESET_DONE\n";
    exit(0);
}

// 判定是否还需要改。
// 静态缓存会在前台访问时被 Elementor 自动重建，所以不能按「缓存键在不在」判，
// 要看缓存内容里是否还残留旧深蓝图。重建出来的缓存已经是白色版，就不算命中。
$cache_raw = metadata_exists('post', $BLOCK, '_elementor_element_cache')
    ? (string) get_post_meta($BLOCK, '_elementor_element_cache', true) : '';
$cache_stale = ($cache_raw !== ''
    && (strpos($cache_raw, $OLD_FILE) !== false || strpos($cache_raw, (string) $OLD_ID) !== false));
$need_swap = ($cur_id !== (string) $new_id || $new_id === 0);
$need_cache = $cache_stale;
echo "\nLOGO_HITS=" . (($need_swap ? 1 : 0) + ($need_cache ? 1 : 0)
    + ($new_id ? 0 : 1)) . "\n";
echo '  待注册附件 = ' . ($new_id ? '否' : '是') . "\n";
echo '  待换页脚图片 = ' . ($need_swap ? '是' : '否') . "\n";
echo '  待清静态缓存 = ' . ($need_cache ? '是（含旧图）' : '否') . "\n";
echo '  缓存里白色版 = ' . (strpos($cache_raw, $NEW_FILE) !== false ? '是' : '否') . "\n";

if ($MODE !== 'real') { echo "DRY_DONE\n"; exit(0); }

// ---- real ----
if (!$new_id) {
    require_once ABSPATH . 'wp-admin/includes/image.php';
    $attachment = array(
        'post_mime_type' => 'image/png',
        'post_title' => $NEW_TITLE,
        'post_content' => '',
        'post_status' => 'inherit',
        'guid' => $new_url,
    );
    $new_id = wp_insert_attachment($attachment, $base_dir . $NEW_FILE, 0, true);
    if (is_wp_error($new_id) || !$new_id) {
        echo 'ABORT：附件注册失败 ' . (is_wp_error($new_id) ? $new_id->get_error_message() : '') . "\n";
        exit(5);
    }
    echo "  ATTACHMENT_CREATED=$new_id\n";
    // 手工登记尺寸：文件已由生成脚本备好，不调用 wp_generate_attachment_metadata
    // 以免重新生成出深蓝色缩略图或改动已有文件。
    $meta = array(
        'width' => 1080, 'height' => 1080,
        'file' => $UPLOAD_SUB . $NEW_FILE,
        'filesize' => filesize($base_dir . $NEW_FILE),
        'sizes' => array(),
        'image_meta' => array(),
    );
    foreach ($SIZES as $name => $dim) {
        $f = 'ats-logo-white-transparent-' . $dim[0] . 'x' . $dim[1] . '.png';
        $meta['sizes'][$name] = array(
            'file' => $f, 'width' => $dim[0], 'height' => $dim[1],
            'mime-type' => 'image/png', 'filesize' => filesize($base_dir . $f),
        );
    }
    update_post_meta($new_id, '_wp_attachment_metadata', $meta);
    update_post_meta($new_id, '_wp_attached_file', $UPLOAD_SUB . $NEW_FILE);
    update_post_meta($new_id, '_wp_attachment_image_alt', 'ATS INTERNATIONAL TRADING');
    echo '  ATTACHMENT_SIZES=' . count($meta['sizes']) . "\n";
}

if ($need_swap) {
    $data = $set_widget_image($data, $new_id, $new_url);
    update_post_meta($BLOCK, '_elementor_data', wp_slash(json_encode($data, JSON_UNESCAPED_UNICODE)));
    echo "  FOOTER_IMAGE_SWAPPED=$new_id\n";
}
if ($need_cache) {
    delete_post_meta($BLOCK, '_elementor_element_cache');
    echo "  ELEMENTOR_CACHE_DELETED\n";
}

// 复读校验
$ed2 = json_decode((string) get_post_meta($BLOCK, '_elementor_data', true), true);
$widget2 = $find_widget($ed2);
$vid = (string) ($widget2['settings']['image']['id'] ?? '');
$vurl = (string) ($widget2['settings']['image']['url'] ?? '');
echo '  VERIFY image.id = ' . $vid . "\n";
echo '  VERIFY 含白色文件名 = ' . (strpos($vurl, $NEW_FILE) !== false ? '是' : '否') . "\n";
echo '  VERIFY 页脚文字仍在 = ' . (strpos(json_encode($ed2, JSON_UNESCAPED_UNICODE), 'Replacement parts') !== false ? '是' : '否') . "\n";
echo '  VERIFY 页头原附件未动 = ' . (get_post_meta($OLD_ID, '_wp_attached_file', true) === $UPLOAD_SUB . $OLD_FILE ? '是' : '否') . "\n";

// 前台实测
$h = @file_get_contents('http://127.0.0.1:8080/?v=logo-white');
if ($h) {
    $white = substr_count($h, 'ats-logo-white-transparent-220x30.png');
    $dark_footer = substr_count($h, '公司logo图_透明底-220x30.png');
    echo "  FRONT 白色版 220x30 = $white  旧深蓝 220x30 = $dark_footer\n";
    echo '  FRONT 页头原图仍在 = ' . (substr_count($h, '公司logo图_透明底.png') > 0 ? '是' : '否') . "\n";
} else {
    echo "  FRONT 抓取失败（需人工复核）\n";
}
echo "FOOTER_LOGO_DONE\n";
