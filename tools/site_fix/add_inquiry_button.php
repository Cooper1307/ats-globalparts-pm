<?php
/**
 * 给商品页加「Request a Quote」按钮，链到联系页（mailto 双通道）。
 * 用 WooCommerce 钩子挂在「加入购物车」按钮后面，不改主题源码、不装插件。
 * 做法：把这段逻辑写进站点的一个小功能文件，由 wp-config 之外的 mu-plugin 加载。
 *
 * 用法：php wp-cli.phar eval-file add_inquiry_button.php [dry|real] --path=... --allow-root --user=1
 */
$mode = isset($args[0]) ? $args[0] : 'dry';
if (!in_array($mode, array('dry', 'real'), true)) { fwrite(STDERR, "模式只能是 dry 或 real\n"); exit(2); }

// 站点路径从 wp-cli 的 --path 推导，不依赖 WordPress 常量（静态分析也能通过）
$docRoot = defined('ABSPATH') ? rtrim(ABSPATH, '/\\') : '';
$dir  = $docRoot . '/wp-content/mu-plugins';
$file = $dir . '/ats-inquiry-button.php';

$code = <<<'PHP'
<?php
/**
 * ATS 询价按钮：商品页「加入购物车」下方加一个询价入口。
 * 只依赖本文件，不改主题、不装插件；停用只需删掉本文件。
 */
defined('ABSPATH') || exit;

add_action('woocommerce_single_product_summary', 'ats_render_inquiry_button', 35);
function ats_render_inquiry_button() {
    global $product;
    if (!$product instanceof WC_Product) return;
    $sku  = $product->get_sku();
    $name = $product->get_name();
    $page = get_page_by_path('contact-us', OBJECT, 'page');
    $url  = $page ? get_permalink($page->ID) : home_url('/contact-us/');
    $subject = 'Quote request: ' . ($sku ? $sku . ' - ' : '') . $name;
    $body = "Hello ATS,\n\nI would like a quotation for:\n"
        . "Part / SKU: " . ($sku ?: '-') . "\n"
        . "Product: " . $name . "\n"
        . "Quantity: \n"
        . "Destination country: \n\n"
        . "Thank you.";
    $mail = 'mailto:maxtan@atstrading.cn?subject=' . rawurlencode($subject) . '&body=' . rawurlencode($body);
    echo '<div class="ats-inquiry-wrap" style="margin:16px 0">';
    echo '<a class="button alt" href="' . esc_url($mail) . '" style="margin-right:10px">Request a Quote by Email</a>';
    echo '<a class="button" href="' . esc_url($url) . '">Contact Us</a>';
    echo '<p style="font-size:12px;color:#666;margin-top:8px">For bulk orders, fitment checks and shipping quotes, please send us the part number and quantity.</p>';
    echo '</div>';
}
PHP;

if ($mode === 'dry') {
    echo "DRY target=$file\n";
    echo "  exists=" . (file_exists($file) ? 'yes' : 'no') . "\n";
    echo "  mu-plugins dir=" . (is_dir($dir) ? 'exists' : 'will create') . "\n";
    echo "  code_bytes=" . strlen($code) . "\n";
    exit(0);
}
if (!is_dir($dir) && !mkdir($dir, 0755, true)) {
    fwrite(STDERR, "无法创建 mu-plugins 目录\n"); exit(3);
}
file_put_contents($file, $code);
echo "WROTE $file bytes=" . filesize($file) . "\n";
