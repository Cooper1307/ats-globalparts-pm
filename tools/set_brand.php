<?php
/**
 * 换站名与 logo：把品牌名写进站点设置，把 logo 图导入媒体库并挂到所有 header。
 * 用法（wp eval-file，额外参数在 $args）：
 *   php wp-cli.phar eval-file set_brand.php <logo图片路径> [dry|real] --path=... --allow-root --user=1
 *
 * 说明：Woodmart 的 logo 存在 Header Builder 结构 option（whb_header_*）里
 * 每个 type=logo 元素的 params.image.value 上，不是 WordPress 的 custom_logo。
 */
$logo = isset($args[0]) ? $args[0] : '';
$mode = isset($args[1]) ? $args[1] : 'dry';
if (!in_array($mode, array('dry', 'real'), true)) {
    fwrite(STDERR, "模式只能是 dry 或 real\n");
    exit(2);
}
if ($logo === '' || !file_exists($logo)) {
    fwrite(STDERR, "logo 文件不存在: [$logo]\n");
    exit(2);
}

$brand = 'ATS INTERNATIONAL TRADING';
echo "MODE=$mode\n";
echo "LOGO=$logo\n";
echo "BRAND=$brand\n";
echo "CURRENT_BLOGNAME=" . get_option('blogname') . "\n";

// 找出所有 header 结构里 type=logo 的元素路径
$headers = array('whb_header_383034', 'whb_header_589950', 'whb_header_764078', 'whb_default_header');
$logo_count = 0;
foreach ($headers as $opt) {
    $raw = get_option($opt);
    if (!$raw) continue;
    $arr = is_array($raw) ? $raw : json_decode($raw, true);
    if (!is_array($arr)) continue;
    $is_json = !is_array($raw);
    $n = 0;
    $walk = function (&$node) use (&$walk, &$n) {
        if (!is_array($node)) return;
        if (isset($node['type']) && $node['type'] === 'logo') $n++;
        foreach ($node as $k => &$child) {
            if (is_array($child)) $walk($child);
        }
    };
    $walk($arr);
    echo "HEADER $opt : logo元素=$n\n";
    $logo_count += $n;
}
if ($mode === 'dry') {
    echo "DRY_DONE\n";
    exit(0);
}

// 1. 站名与简介
update_option('blogname', $brand);
echo "SET blogname = " . get_option('blogname') . "\n";

// 2. 图片导入媒体库（复用已有附件则跳过）
require_once ABSPATH . 'wp-admin/includes/media.php';
require_once ABSPATH . 'wp-admin/includes/file.php';
require_once ABSPATH . 'wp-admin/includes/image.php';
$existing = get_posts(array('post_type'=>'attachment','post_status'=>'inherit',
    'name'=>sanitize_title(pathinfo($logo, PATHINFO_FILENAME)), 'posts_per_page'=>1));
if ($existing) {
    $attach_id = $existing[0]->ID;
    echo "REUSE attachment id=$attach_id\n";
} else {
    $file = array('name'=>basename($logo), 'tmp_name'=>$logo);
    $upload = wp_handle_sideload($file, array('test_form'=>false));
    if (isset($upload['error'])) {
        fwrite(STDERR, "图片上传失败: " . $upload['error'] . "\n");
        exit(3);
    }
    $attach_id = wp_insert_attachment(array(
        'guid'=>$upload['url'], 'post_mime_type'=>$upload['type'],
        'post_title'=>preg_replace('/\.[^.]+$/', '', basename($logo)),
        'post_content'=>'', 'post_status'=>'inherit',
    ), $upload['file']);
    $meta = wp_generate_attachment_metadata($attach_id, $upload['file']);
    wp_update_attachment_metadata($attach_id, $meta);
    echo "UPLOAD attachment id=$attach_id url=" . $upload['url'] . "\n";
}
$url = wp_get_attachment_url($attach_id);
if (!$url) { fwrite(STDERR, "取不到附件地址\n"); exit(3); }

// 3. WordPress 标准 custom_logo 与站点图标
set_theme_mod('custom_logo', $attach_id);
update_option('site_icon', $attach_id);
echo "SET custom_logo / site_icon = $attach_id\n";

// 4. 写进每个 header 的 logo 元素
$image_value = array('id' => (string)$attach_id, 'url' => $url, 'thumbnail' => $url);
foreach ($headers as $opt) {
    $raw = get_option($opt);
    if (!$raw) continue;
    $is_json = !is_array($raw);
    $arr = $is_json ? json_decode($raw, true) : $raw;
    if (!is_array($arr)) continue;
    $n = 0;
    $walk = function (&$node) use (&$walk, &$n, $image_value) {
        if (!is_array($node)) return;
        if (isset($node['type']) && $node['type'] === 'logo') {
            if (!isset($node['params'])) $node['params'] = array();
            $default = isset($node['params']['image']['default']) ? $node['params']['image']['default'] : '';
            $node['params']['image'] = array(
                'id'    => 'image',
                'value' => $image_value,
                'type'  => 'image',
            );
            if ($default !== '') $node['params']['image']['default'] = $default;
            $n++;
        }
        foreach ($node as $k => &$child) {
            if (is_array($child)) $walk($child);
        }
    };
    $walk($arr);
    if ($n === 0) { echo "SKIP $opt (无 logo 元素)\n"; continue; }
    update_option($opt, $is_json ? wp_json_encode($arr) : $arr);
    echo "SET $opt : $n 个 logo 元素\n";
}
echo "DONE brand=$brand logo_url=$url\n";
