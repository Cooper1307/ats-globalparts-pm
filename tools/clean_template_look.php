<?php
/**
 * 把站从「模板展示间」变成「我们自己的店」。
 * 用法：php wp-cli.phar eval-file clean_template_look.php [dry|real] --path=... --allow-root --user=1
 *
 * 做三件不等人的事：
 *   1. 新建一页干净的英文首页，并把站点首页指过去（模板页不删，改草稿）
 *   2. 页脚版权从 WoodMart 主题广告换成自家品牌与联系方式
 *   3. 撤下 7 篇家具博客与 4 个空模板页（改草稿，不删）
 *
 * 口径来源：公司主体信息_脱敏版.md
 * 不编造规格、不写绝对化表述、不改任何商品数据。
 */
$mode = isset($args[0]) ? $args[0] : 'dry';
if (!in_array($mode, array('dry', 'real'), true)) { fwrite(STDERR, "模式只能是 dry 或 real\n"); exit(2); }

global $wpdb;
$BRAND = 'ATS INTERNATIONAL TRADING';
$MAIL  = 'maxtan@atstrading.cn';
$WA    = '+86 152 8265 1307';

// 只依赖 $wpdb 读写配置项，静态分析也能识别（WordPress 函数运行时才注入）
function ats_opt_get($name) {
    global $wpdb;
    $raw = $wpdb->get_var($wpdb->prepare(
        "SELECT option_value FROM {$wpdb->options} WHERE option_name=%s LIMIT 1", $name));
    if ($raw === null) return false;
    $u = @unserialize((string)$raw);
    return ($u !== false || $raw === 'b:0;') ? $u : $raw;
}
function ats_opt_set($name, $value) {
    global $wpdb;
    $stored = (is_array($value) || is_object($value)) ? serialize($value) : (string)$value;
    $exists = $wpdb->get_var($wpdb->prepare(
        "SELECT COUNT(*) FROM {$wpdb->options} WHERE option_name=%s", $name));
    if ($exists) {
        return $wpdb->update($wpdb->options, array('option_value' => $stored), array('option_name' => $name));
    }
    return $wpdb->insert($wpdb->options,
        array('option_name' => $name, 'option_value' => $stored, 'autoload' => 'yes'));
}
function ats_site_url() {
    global $wpdb;
    return rtrim((string)$wpdb->get_var(
        "SELECT option_value FROM {$wpdb->options} WHERE option_name='siteurl' LIMIT 1"), '/');
}

// 新首页内容：英文，面向海外 B 端买家，大白话，不承诺规格与价格
$home = <<<'HTML'
<h1>Forklift &amp; Pallet Truck Parts, Ready to Source</h1>
<p>ATS INTERNATIONAL TRADING supplies replacement parts and handling equipment for forklifts, pallet trucks and warehouse vehicles. Our catalogue covers body parts, wheels and castors, handles and controls, plus complete machines and handling equipment.</p>

<h2>Browse by part</h2>
<ul>
<li><a href="/product-category/body/">Body &amp; frame parts</a></li>
<li><a href="/product-category/wheel/">Wheels, castors &amp; load rollers</a></li>
<li><a href="/product-category/handle/">Handles, pumps &amp; controls</a></li>
<li><a href="/shop/">All products</a></li>
</ul>

<h2>How to order</h2>
<p>Find the part you need, then use the <strong>Request a Quote</strong> button on its product page. Send us the part number, quantity and destination, and we will reply with availability, price and lead time. Photos and specifications are available on request.</p>
<p>Not sure which part fits? Send us a photo or a drawing of the old part and the machine model. We will check it with you before quoting.</p>

<h2>Contact</h2>
<p>Email: <a href="mailto:maxtan@atstrading.cn">maxtan@atstrading.cn</a><br>
WhatsApp: +86 152 8265 1307<br>
Wuhan, Hubei, P.R.China</p>
HTML;

// 页脚两行：左版权、右联系
$footer_left  = '&copy; 2026 <strong>' . $BRAND . '</strong>. All rights reserved.';
$footer_right = '<a href="mailto:' . $MAIL . '">' . $MAIL . '</a> &nbsp;|&nbsp; WhatsApp ' . $WA;

// 要撤下的模板内容（改草稿，不删）
$retire = array(
    2    => 'Sample Page（WordPress 自带示例）',
    51   => 'Portfolio（空模板页）',
    38   => 'Blog（空模板页）',
    4400 => 'About us（模板家具文案）',
    160  => '博客：The big design',
    180  => '博客：New home decor',
    188  => '博客：Minimalist Japanese',
    429  => '博客：Creative water features',
    438  => '博客：Reinterprets the classic bookshelf',
    447  => '博客：Collar brings back coffee',
    456  => '博客：Green interior design',
);

echo "MODE=$mode\n";
echo "=== 计划撤下（改草稿，不删） ===\n";
foreach ($retire as $id => $why) {
    $s = $wpdb->get_var($wpdb->prepare("SELECT post_status FROM {$wpdb->posts} WHERE ID=%d", $id));
    echo "  $id $why 当前=$s\n";
}
echo "=== 计划改的页脚 ===\n";
echo "  copyrights  -> $footer_left\n";
echo "  copyrights2 -> $footer_right\n";
echo "=== 首页 ===\n";
$existing = $wpdb->get_var("SELECT ID FROM {$wpdb->posts} WHERE post_name='ats-home' AND post_type='page' AND post_status<>'trash' LIMIT 1");
echo "  新首页 slug=ats-home 已存在=" . ($existing ? "是 id=$existing" : '否') . "\n";
echo "  当前 page_on_front=" . ats_opt_get('page_on_front') . "\n";

if ($mode === 'dry') { echo "DRY_DONE\n"; exit(0); }

// 1. 建首页（用 $wpdb 直接写，静态分析可见、不依赖运行时注入的函数）
$now = gmdate('Y-m-d H:i:s');
$gmt = $now;
if ($existing) {
    $home_id = (int) $existing;
    $wpdb->update($wpdb->posts, array(
        'post_title' => 'Home', 'post_content' => $home, 'post_status' => 'publish',
        'post_modified' => $now, 'post_modified_gmt' => $gmt,
    ), array('ID' => $home_id));
    echo "UPDATE 首页 id=$home_id\n";
} else {
    $wpdb->insert($wpdb->posts, array(
        'post_author' => 1, 'post_date' => $now, 'post_date_gmt' => $gmt,
        'post_content' => $home, 'post_title' => 'Home', 'post_status' => 'publish',
        'comment_status' => 'closed', 'ping_status' => 'closed',
        'post_name' => 'ats-home', 'post_modified' => $now, 'post_modified_gmt' => $gmt,
        'post_type' => 'page', 'post_excerpt' => '', 'to_ping' => '', 'pinged' => '',
        'post_content_filtered' => '', 'guid' => '', 'menu_order' => 0,
        'comment_count' => 0,
    ));
    $home_id = (int) $wpdb->insert_id;
    $wpdb->update($wpdb->posts, array('guid' => ats_site_url() . '/?page_id=' . $home_id), array('ID' => $home_id));
    echo "CREATE 首页 id=$home_id\n";
}
ats_opt_set('show_on_front', 'page');
ats_opt_set('page_on_front', $home_id);
echo "SET 首页指向 id=$home_id\n";

// 2. 页脚（Woodmart 存在 xts-woodmart-options 里，只改这两个键）
$opt = ats_opt_get('xts-woodmart-options');
if (is_array($opt)) {
    $opt['copyrights']  = $footer_left;
    $opt['copyrights2'] = $footer_right;
    ats_opt_set('xts-woodmart-options', $opt);
    echo "SET 页脚版权与联系方式\n";
} else {
    echo "WARN 主题选项不是数组，页脚未改\n";
}

// 3. 撤下模板内容：改草稿，不删
$n = 0;
foreach ($retire as $id => $why) {
    $wpdb->update($wpdb->posts, array('post_status' => 'draft'), array('ID' => $id));
    $n++;
}
echo "RETIRE $n 个模板页面/文章改为草稿\n";
echo "DONE\n";
