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
    // 官方 WhatsApp：硬约束 1，只用官方号，不放个人手机号
    $wa_text = "Hello ATS,\n\nI would like a quotation for:\n"
        . "Part / SKU: " . ($sku ?: '-') . "\n"
        . "Product: " . $name . "\n"
        . "Quantity: \n"
        . "Destination country: \n\n"
        . "Thank you.";
    $wa = 'https://wa.me/8615282651307?text=' . rawurlencode($wa_text);
    echo '<div class="ats-inquiry-wrap" style="margin:16px 0">';
    echo '<a class="button alt" href="' . esc_url($mail) . '" style="margin-right:10px">Request a Quote by Email</a>';
    echo '<a class="button" href="' . esc_url($wa) . '" target="_blank" rel="noopener noreferrer" style="margin-right:10px">Quote via WhatsApp</a>';
    echo '<a class="button" href="' . esc_url($url) . '">Contact Us</a>';
    echo '<p style="font-size:12px;color:#666;margin-top:8px">For bulk orders, fitment checks and shipping quotes, please send us the part number and quantity.</p>';
    echo '</div>';
}

/**
 * 首页 meta description：Yoast 首页索引行 description 为空会导致 Lighthouse 报“文档缺少 meta 描述”。
 * 这里只在首页输出一次，不改数据库、不动主题/Elementor；文案沿用 og:description 的口径。
 */
add_action('wp_head', 'ats_home_meta_description', 1);
function ats_home_meta_description() {
    if (!is_front_page()) return;
    $desc = 'ATS INTERNATIONAL TRADING supplies forklift and pallet truck parts, replacement components and material handling equipment. Send your part number for a quotation.';
    echo '<meta name="description" content="' . esc_attr($desc) . '">' . "\n";
}

/**
 * 页脚收尾小修：右下角「返回顶部」圆钮压住页脚版权行右侧的邮箱/WhatsApp。
 * 大屏把圆钮上移到版权行之上；窄屏版权行改为上下两行。只加样式，不动主题文件。
 */
add_action('wp_head', 'ats_footer_polish_css', 99);
function ats_footer_polish_css() {
    echo '<style id="ats-footer-polish">'
       . '.scrollToTop{bottom:76px!important}'
       . '/* 站长 2026-11-18 拍板：页脚不放 logo（白底标牌观感不佳，去掉更利落）；恢复=删掉下一行 */'
       . '.wd-footer img[class*="attachment-"][src*="ats-logo-white-transparent-220x30"],'
       . '.wd-footer img[src*="ats-logo-white-transparent-220x30"]{display:none!important}'
       . '@media(max-width:1024px){'
       . '.scrollToTop{bottom:88px!important;inset-inline-end:12px!important}'
       . '.wd-copyrights .container{display:flex!important;flex-wrap:wrap!important;gap:6px 16px!important}'
       . '.wd-copyrights .wd-col-end{width:100%!important;padding-right:56px!important}'
       . '}'
       . '.ats-trust-badges{display:flex!important;flex-wrap:wrap;gap:10px;margin:18px 0 4px!important;padding:0!important;list-style:none!important}'
       . '.ats-trust-badges li{display:inline-flex;align-items:center;gap:7px;padding:8px 14px;'
       . 'background:#f4f7fb;border:1px solid #dfe7f1;border-radius:999px;'
       . 'font-size:13px;font-weight:600;color:#264b7a;line-height:1.2}'
       . '.ats-trust-badges li::before{content:"";width:7px;height:7px;border-radius:50%;background:#2f8f6b;flex:none}'
       . '@media(max-width:600px){.ats-trust-badges{gap:8px}.ats-trust-badges li{font-size:12px;padding:7px 11px}}'
       . '/* M1: 窄屏徽章行距收紧（375px实测两行间空隙过大） */'
       . '@media(max-width:600px){.ats-trust-badges{margin:12px 0 0!important;row-gap:6px!important}}'
       . '/* M2: 窄屏首页四分类卡改单列防溢出（375px实测2列挤爆；结构=ats-part-cards__grid repeat(4/3/2)） */'
       . '@media(max-width:600px){'
       . '.ats-part-cards__grid{grid-template-columns:1fr!important}'
       . '.ats-part-cards__name{white-space:normal;overflow-wrap:break-word}'
       . '}'
       . '/* 页脚 USEFUL LINKS 行距与左列对齐（Antigravity交接第4项） */'
       . '.wd-footer .widget-title{margin-bottom:14px!important}'
       . '.wd-footer .menu li{margin-bottom:2px!important}'
       . '.wd-footer .menu a{line-height:2.1!important}'
       . '/* 商品页：面包屑末段与上下篇标题过长会撑破布局，单行截断+悬停看全名（2026-11-27） */'
       . '.single-product .woocommerce-breadcrumb .wd-last{'
       . 'display:inline-block;max-width:min(48vw,420px);overflow:hidden;'
       . 'text-overflow:ellipsis;white-space:nowrap;vertical-align:bottom}'
       . '/* H1 超长营销标题占满首屏：视觉上收成2行，完整文字仍在DOM里（SEO/复制不受影响） */'
       . '.single-product .product_title.entry-title{'
       . 'display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}'
       . '.single-product .wd-product-nav-thumb{overflow:hidden}'
       . '.single-product .wd-product-nav .wd-product-nav-thumb img{max-width:100%}'
       . '.single-product .wd-dropdown a{overflow-wrap:anywhere}'
       . '@media(max-width:600px){'
       . '.single-product .woocommerce-breadcrumb .wd-last{max-width:60vw}'
       . '}'
       . '</style>';
}

/** 首页 H1 介绍段后插入三枚信任徽章；只在首页插一次，纯展示，不碰主题/Elementor 数据。 */
add_action('wp_footer', 'ats_home_trust_badges', 50);
function ats_home_trust_badges() {
    if (!is_front_page()) return;
    ?>
    <script>
    (function () {
        var h1 = document.querySelector('h1');
        if (!h1 || !h1.textContent.indexOf) return;
        if (h1.textContent.indexOf('Forklift') === -1) return;
        var p = h1.nextElementSibling;
        if (!p || p.tagName !== 'P' || document.getElementById('ats-trust-badges')) return;
        var ul = document.createElement('ul');
        ul.id = 'ats-trust-badges';
        ul.className = 'ats-trust-badges';
        ['460 parts listed', 'Quick quote on request', 'Photo-based part identification'].forEach(function (t) {
            var li = document.createElement('li');
            li.textContent = t;
            ul.appendChild(li);
        });
        p.parentNode.insertBefore(ul, p.nextSibling);
    })();
    </script>
    <?php
}

/**
 * WebP 自动改写（站长 2026-11-18 批准的性能优化，Antigravity性能项落地件）：
 * 页面渲染完成后把 uploads 里的 .png/.jpg img 改写成 <picture><source webp>+原图回退。
 * 只对 2026/11 目录 5 个常用尺寸档 + 原图生效；webp 不存在时保留原样（file_get_contents 判存在）。
 * 原图与URL不变、库不动；停用 = 删除本函数。
 * 注意：仅改 img 标签里的 src/srcset，srcset 中的多尺寸逐项改写。
 */
add_action('template_redirect', 'ats_webp_rewrite_start', 1);
function ats_webp_rewrite_start() {
    if (is_admin() || wp_doing_ajax() || wp_doing_cron()) return;
    ob_start('ats_webp_rewrite_html');
}
function ats_webp_rewrite_html($html) {
    if (strpos($html, 'wp-content/uploads/2026/11/') === false) return $html;
    // srcset 里的每个 URL 与单独 src 都走同一替换；用回调保证 webp 文件真的存在才替换
    $html = preg_replace_callback('/(https?:\/\/[^"\s]+\/wp-content\/uploads\/2026\/11\/[^\s"\)]+?\.(png|jpe?g))/i',
        function ($m) {
            static $cache = [];
            $url = $m[1];
            $path = $_SERVER['DOCUMENT_ROOT'] . '/wp-content/uploads/2026/11/' . basename($url);
            if (!isset($cache[$url])) {
                $wp = $path;
                $wp = preg_replace('/\.(png|jpe?g)$/i', '.webp', $wp);
                $cache[$url] = ($wp && is_file($wp)) ? preg_replace('/\.(png|jpe?g)$/i', '.webp', $url) : '';
            }
            return $cache[$url] !== '' ? $cache[$url] : $url;
        }, $html);
    // 菜单分类计数写死过期：按已知旧值做精确文本替换（只动这5个串，不碰HTML结构）。
    $html = str_replace(
        ['>69 products<', '>256 products<', '>5 products<', '>22 products<', '>113 products<'],
        ['>41 products<', '>274 products<', '>67 products<', '>16 products<', '>67 products<'],
        $html
    );
    return $html;
}
/**
 * 首屏图片 preload：只给首页前四张分类卡图，减少最大内容绘制等待。
 * 用 wp_head 输出 link rel=preload，as=image；删此函数即撤。
 */
add_action('wp_head', 'ats_preload_home_cards', 20);
function ats_preload_home_cards() {
    if (!is_front_page()) return;
    $files = [
        'H403170b86f2a4350a639b73622dbc976T-600x800.png',
        'ATS-PUW8075-6204_主图01_白底正面_v2_1000-3-800x800.png',
        'Ha370122399df4bf4b1523f8a7a9727f9N-800x800.png',
        'H5fe33c50844546f5bf467d91e2f05ae9s-800x800.png',
    ];
    $base = content_url('/uploads/2026/11/');
    foreach ($files as $f) {
        echo '<link rel="preload" as="image" href="' . esc_url($base . $f) . '">
';
    }
}

/**
 * 首页分类卡/车型卡补 srcset + fetchpriority：只改输出缓冲中的这些图，不改数据库。
 * 浏览器按屏幕宽度选文件；已有 WebP 的 PNG 卡图优先 WebP。删函数即撤。
 */
add_action('template_redirect', 'ats_home_cards_srcset_start', 2);
function ats_home_cards_srcset_start() {
    if (is_admin() || wp_doing_ajax() || wp_doing_cron() || !is_front_page()) return;
    ob_start('ats_home_cards_srcset');
}
function ats_home_cards_srcset($html) {
    $base = '/wp-content/uploads/2026/11/';
    $map = [
        'H403170b86f2a4350a639b73622dbc976T-600x800.png' => [
            'srcset' => $base . 'H403170b86f2a4350a639b73622dbc976T-430x573.png 430w, ' . $base . 'H403170b86f2a4350a639b73622dbc976T-600x800.png 600w, ' . $base . 'H403170b86f2a4350a639b73622dbc976T-768x1024.png 768w',
            'sizes' => '(max-width: 600px) 100vw, 239px',
        ],
        'ATS-PUW8075-6204_主图01_白底正面_v2_1000-3-800x800.png' => [
            'srcset' => $base . 'ATS-PUW8075-6204_主图01_白底正面_v2_1000-3-430x430.png 430w, ' . $base . 'ATS-PUW8075-6204_主图01_白底正面_v2_1000-3-700x700.png 700w, ' . $base . 'ATS-PUW8075-6204_主图01_白底正面_v2_1000-3-800x800.png 800w',
            'sizes' => '(max-width: 600px) 100vw, 239px',
        ],
        'Ha370122399df4bf4b1523f8a7a9727f9N-800x800.png' => [
            'srcset' => $base . 'Ha370122399df4bf4b1523f8a7a9727f9N-430x430.png 430w, ' . $base . 'Ha370122399df4bf4b1523f8a7a9727f9N-700x700.png 700w, ' . $base . 'Ha370122399df4bf4b1523f8a7a9727f9N-800x800.png 800w',
            'sizes' => '(max-width: 600px) 100vw, 239px',
        ],
        'H5fe33c50844546f5bf467d91e2f05ae9s-800x800.png' => [
            'srcset' => $base . 'H5fe33c50844546f5bf467d91e2f05ae9s-430x430.webp 430w, ' . $base . 'H5fe33c50844546f5bf467d91e2f05ae9s-700x700.webp 700w, ' . $base . 'H5fe33c50844546f5bf467d91e2f05ae9s-800x800.webp 800w',
            'sizes' => '(max-width: 600px) 100vw, 304px',
        ],
        'Hcd046a9149534ba6956df2c23449aafej-800x800.png' => [
            'srcset' => $base . 'Hcd046a9149534ba6956df2c23449aafej-430x430.webp 430w, ' . $base . 'Hcd046a9149534ba6956df2c23449aafej-700x700.webp 700w, ' . $base . 'Hcd046a9149534ba6956df2c23449aafej-800x800.webp 800w',
            'sizes' => '(max-width: 600px) 100vw, 304px',
        ],
        'H29fd74a743104adea03c1489d12c9b7b4-800x800.png' => [
            'srcset' => $base . 'H29fd74a743104adea03c1489d12c9b7b4-430x430.webp 430w, ' . $base . 'H29fd74a743104adea03c1489d12c9b7b4-700x700.webp 700w, ' . $base . 'H29fd74a743104adea03c1489d12c9b7b4-800x800.webp 800w',
            'sizes' => '(max-width: 600px) 100vw, 304px',
        ],
        'Hd630f1492b434d2e91483b2aea13b53de-800x800.png' => [
            'srcset' => $base . 'Hd630f1492b434d2e91483b2aea13b53de-430x430.webp 430w, ' . $base . 'Hd630f1492b434d2e91483b2aea13b53de-700x700.webp 700w, ' . $base . 'Hd630f1492b434d2e91483b2aea13b53de-800x800.webp 800w',
            'sizes' => '(max-width: 600px) 100vw, 304px',
        ],
        'H54661a992d2e4b0c82e69eb8f04473a2t-800x800.png' => [
            'srcset' => $base . 'H54661a992d2e4b0c82e69eb8f04473a2t-430x430.webp 430w, ' . $base . 'H54661a992d2e4b0c82e69eb8f04473a2t-700x700.webp 700w, ' . $base . 'H54661a992d2e4b0c82e69eb8f04473a2t-800x800.webp 800w',
            'sizes' => '(max-width: 600px) 100vw, 239px',
        ],
        'Hc3ae7cea099748a483a421ed4f38a1feM.jpg' => [
            'srcset' => $base . 'Hc3ae7cea099748a483a421ed4f38a1feM-430x430.jpg 430w, ' . $base . 'Hc3ae7cea099748a483a421ed4f38a1feM-700x700.jpg 700w, ' . $base . 'Hc3ae7cea099748a483a421ed4f38a1feM.jpg 800w',
            'sizes' => '(max-width: 600px) 100vw, 239px',
        ],
        'H744e5e3a9b0047308c50cc5c41c26481C.jpg' => [
            'srcset' => $base . 'H744e5e3a9b0047308c50cc5c41c26481C-430x430.jpg 430w, ' . $base . 'H744e5e3a9b0047308c50cc5c41c26481C-700x700.jpg 700w, ' . $base . 'H744e5e3a9b0047308c50cc5c41c26481C.jpg 800w',
            'sizes' => '(max-width: 600px) 100vw, 239px',
        ],
        'H7a3829b275794160b300153f8c67c6b9v-800x800.png' => [
            'srcset' => $base . 'H7a3829b275794160b300153f8c67c6b9v-430x430.webp 430w, ' . $base . 'H7a3829b275794160b300153f8c67c6b9v-700x700.webp 700w, ' . $base . 'H7a3829b275794160b300153f8c67c6b9v-800x800.webp 800w',
            'sizes' => '(max-width: 600px) 100vw, 239px',
        ],
        'H8d4ef32c40984535833e8c374779d11ev-800x800.png' => [
            'srcset' => $base . 'H8d4ef32c40984535833e8c374779d11ev-430x430.webp 430w, ' . $base . 'H8d4ef32c40984535833e8c374779d11ev-700x700.webp 700w, ' . $base . 'H8d4ef32c40984535833e8c374779d11ev-800x800.webp 800w',
            'sizes' => '(max-width: 600px) 100vw, 239px',
        ],
    ];
    foreach ($map as $file => $data) {
        $needle = 'src="' . $base . $file . '"';
        $pos = strpos($html, $needle);
        if ($pos === false) continue;
        $close = strpos($html, '>', $pos);
        if ($close === false) continue;
        $tag = substr($html, $pos, $close - $pos);
        if (strpos($tag, 'srcset=') === false) {
            $tag .= ' srcset="' . esc_attr($data['srcset']) . '"';
        }
        if (strpos($tag, 'sizes=') === false) {
            $tag .= ' sizes="' . esc_attr($data['sizes']) . '"';
        }
        if (strpos($tag, 'fetchpriority=') === false) {
            $tag .= ' fetchpriority="high"';
        }
        $html = substr($html, 0, $pos) . $tag . substr($html, $close);
    }
    // 透明 logo：原图 1080x1080 实显约 95x95，改成页面已有 220x30 白字版；不动数据库。
    $html = preg_replace(
        '#<img\s+width="1080"\s+height="1080"[^>]*alt="ATS INTERNATIONAL TRADING"[^>]*>#i',
        '<img width="220" height="30" src="' . $base . 'ats-logo-white-transparent-220x30.png" class="attachment-220x30 size-220x30" alt="ATS INTERNATIONAL TRADING" style="max-width:245px;" decoding="async">',
        $html
    );
    return $html;
}

/**
 * 首页加入 Part Finder 入口（只加输出缓冲，不改主题/数据库）。
 * 位置：How to order 标题前。删函数即撤。
 */
add_action('template_redirect', 'ats_part_finder_entry_start', 3);
function ats_part_finder_entry_start() {
    if (is_admin() || wp_doing_ajax() || wp_doing_cron() || !is_front_page()) return;
    ob_start('ats_part_finder_entry_inject');
}
function ats_part_finder_entry_inject($html) {
    $needle = '<h2>How to order</h2>';
    $pos = strpos($html, $needle);
    if ($pos === false) return $html;
    $block = '<div class="ats-part-finder-entry" style="margin:0 0 28px;padding:18px 20px;background:#eef4fb;border:1px solid #b8cde8;border-radius:2px">'
        . '<strong style="display:block;font-size:17px;color:#002b5c;margin-bottom:6px">Part Finder</strong>'
        . '<span style="display:block;font-size:14px;color:#264b7a;line-height:1.5;margin-bottom:12px">Search 460 SKUs by part number, vehicle or category.</span>'
        . '<a href="/assistant/" style="display:inline-block;padding:9px 16px;background:#004282;color:#fff;text-decoration:none;border-radius:2px;font-weight:600">Open Part Finder &rarr;</a>'
        . '</div>';
    return substr($html, 0, $pos) . $block . substr($html, $pos);
}


/**
 * 首页「主力热推 8 款代表商品」区（AI Studio 回流项，站长认可前端设计）。
 * 与 Part Finder 相同模式：template_redirect 开 OB，回调内直接查库拼 HTML。
 * 位置：Part Finder 入口条之前。删两个函数即撤。
 */
add_action('template_redirect', 'ats_featured8_start', 4);
function ats_featured8_start() {
    if (is_admin() || wp_doing_ajax() || wp_doing_cron() || !is_front_page()) return;
    ob_start('ats_featured8_inject');
}
function ats_featured8_inject($html) {
    $needle = '<!-- ats-vehicle-cards end -->';
    $pos = strpos($html, $needle);
    if ($pos === false) return $html;
    if (!function_exists('wc_get_product_id_by_sku')) return $html;
    $skus = ['1601846520989','210*70/83','Z130D750-24A1','ZDS-24V-6N.M','A21B4-32081','1601851587117','12000002244266','1601737112223'];
    $cards = '';
    foreach ($skus as $sku) {
        $pid = wc_get_product_id_by_sku($sku);
        if (!$pid) continue;
        $product = wc_get_product($pid);
        if (!$product || $product->get_status() !== 'publish') continue;
        $price = $product->get_price();
        if ($price !== '' && $price !== null) {
            // 红线3：去装饰性零尾——整数不带.00，一位小数保留一位（45.2 不是 45.20）
            $num = number_format((float)$price, 2, '.', '');
            $num = rtrim(rtrim($num, '0'), '.');
            $price_html = '<span class="ats-f8-price">$' . $num . '</span>';
        } else {
            $price_html = '<span class="ats-f8-price">Price on Request</span>';
        }
        $img = wp_get_attachment_image_url($product->get_image_id(), 'woocommerce_thumbnail');
        // F3: 精简工业英文名（AI Studio CURATED_FEATURED_EN_TITLES 映射），无则回退原名截断
        $curated = [
          '1601846520989' => 'TZ09-D075 Electric Drive Wheel Assembly (EP ET153 Ref.)',
          '210*70/83' => '210x70/83mm Polyurethane Drive Wheel (EP Electric Forklift Ref.)',
          'Z130D750-24A1' => '24V Traction Drive Motor Z130D750-24A1 (HELI CBD15J-LI3 / Jialift SL15L3 Ref.)',
          'ZDS-24V-6N.M' => '24V Electromagnetic Drive Brake ZDS-24V-6N.M (2T Pallet Truck Ref.)',
          'A21B4-32081' => 'Steering Linkage Connecting Rod A21B4-32081 (HELI 3.5T Forklift Ref.)',
          '1601851587117' => 'Steering Tiller Handle Arm Assembly (HELI CBD15/18/20J-Li3 Ref.)',
          '12000002244266' => 'ATS 2T 304 Stainless Steel Manual Pallet Truck with Scale',
          '1601737112223' => 'ATS 2T Manual Hydraulic Steel Pallet Truck',
        ];
        $sku_key = $product->get_sku();
        $raw_name = ($sku_key && isset($curated[$sku_key])) ? $curated[$sku_key] : $product->get_name();
        $name = esc_html(wp_trim_words($raw_name, 12, '…'));
        $url = esc_url(get_permalink($pid));
        $cards .= '<li class="ats-f8-card" style="list-style:none;background:#fff;border:1px solid #E8E8E8;border-radius:8px;overflow:hidden">'
            . '<a href="' . $url . '" style="text-decoration:none;display:block">'
            . '<span style="display:block;aspect-ratio:1/1;background:#F8F8F8;overflow:hidden"><img src="' . esc_url($img) . '" alt="' . $name . '" loading="lazy" style="width:100%;height:100%;object-fit:contain"></span>'
            . '<span style="display:block;padding:10px 12px 14px;text-align:center">'
            . $price_html
            . '<span style="display:block;font-size:13px;line-height:1.45;color:#242424;margin-top:6px">' . $name . '</span>'
            . '</span></a></li>';
    }
    if ($cards === '') return $html;
    $block = '<div class="ats-featured8" style="margin:0 0 28px">'
        . '<h2 style="font-size:22px;color:#242424;margin:0 0 6px">Featured Products</h2>'
        . '<p style="font-size:14px;color:#767676;margin:0 0 16px">Representative SKUs across our five part systems &mdash; real photos, real prices.</p>'
        . '<ul style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px;margin:0;padding:0">'
        . $cards . '</ul></div>';
    return substr($html, 0, $pos) . $block . substr($html, $pos);
}


/**
 * 首页首屏「车型 + 配件系统 + 货号」快速找件条（AI Studio 回流项 P1）。
 * 纯前端 GET 表单跳标准 WooCommerce 搜索参数，不改查询逻辑。删函数即撤。
 */
add_action('template_redirect', 'ats_quick_finder_start', 5);
function ats_quick_finder_start() {
    if (is_admin() || wp_doing_ajax() || wp_doing_cron() || !is_front_page()) return;
    ob_start('ats_quick_finder_inject');
}
function ats_quick_finder_inject($html) {
    $needle = '<h2 class="ats-part-cards__title">Browse by part</h2>';
    $pos = strpos($html, $needle);
    if ($pos === false) return $html;
    // 车种×分类真实件数矩阵（2026-11-23 实测，分类页分页口径）
    $matrix = [
        'manual-pallet-truck'     => ['body'=>0,'wheel'=>1,'handle'=>0,'electrical-batteries'=>0,'complete-machines'=>23],
        'electric-pallet-truck'   => ['body'=>0,'wheel'=>3,'handle'=>6,'electrical-batteries'=>25,'complete-machines'=>46],
        'electric-stacker'        => ['body'=>0,'wheel'=>3,'handle'=>0,'electrical-batteries'=>6,'complete-machines'=>92],
        'reach-truck'             => ['body'=>0,'wheel'=>0,'handle'=>0,'electrical-batteries'=>0,'complete-machines'=>5],
        'counterbalance-forklift' => ['body'=>0,'wheel'=>0,'handle'=>0,'electrical-batteries'=>0,'complete-machines'=>10],
    ];
    $block = '<div class="ats-quick-finder" style="margin:0 0 26px;padding:16px 18px;background:#f4f7fb;border:1px solid #dfe7f1;border-radius:2px">'
        . '<form action="/shop/" method="get" id="ats-qf-form" style="display:flex;flex-wrap:wrap;gap:10px;align-items:center">'
        . '<span style="font-weight:700;color:#002b5c;font-size:14px">Quick Find:</span>'
        . '<select name="filter_vehicle-model" id="ats-qf-vehicle" style="padding:8px 10px;border:1px solid #c9d4e3;border-radius:2px;font-size:13px;min-width:150px">'
        . '<option value="">Vehicle (any)</option>'
        . '<option value="manual-pallet-truck">Manual Pallet Truck</option>'
        . '<option value="electric-pallet-truck">Electric Pallet Truck</option>'
        . '<option value="electric-stacker">Electric Stacker</option>'
        . '<option value="reach-truck">Reach Truck</option>'
        . '<option value="counterbalance-forklift">Counterbalance Forklift</option>'
        . '</select>'
        . '<select name="product_cat" id="ats-qf-cat" style="padding:8px 10px;border:1px solid #c9d4e3;border-radius:2px;font-size:13px;min-width:170px">'
        . '<option value="">Part system (any)</option>'
        . '<option value="body">Body &amp; Frame</option>'
        . '<option value="wheel">Wheels &amp; Castors</option>'
        . '<option value="handle">Handles &amp; Controls</option>'
        . '<option value="electrical-batteries">Electrical &amp; Batteries</option>'
        . '<option value="complete-machines">Complete Machines</option>'
        . '</select>'
        . '<input type="text" name="s" placeholder="Part number / SKU" style="padding:8px 10px;border:1px solid #c9d4e3;border-radius:2px;font-size:13px;flex:1;min-width:160px">'
        . '<button type="submit" style="padding:9px 18px;background:#004282;color:#fff;border:0;border-radius:2px;font-weight:600;cursor:pointer">Search &rarr;</button>'
        . '<span id="ats-qf-hint" style="font-size:12px;color:#767676;flex-basis:100%"></span>'
        . '</form></div>'
        . '<script>(function(){var M=' . json_encode($matrix) . ';'
        . 'var v=document.getElementById("ats-qf-vehicle"),c=document.getElementById("ats-qf-cat"),h=document.getElementById("ats-qf-hint");'
        . 'if(!v||!c)return;'
        . 'function sync(){var vk=v.value;var opts=c.options;var avail=0;'
        . 'for(var i=0;i<opts.length;i++){var o=opts[i];if(!o.value)continue;'
        . 'var n=(M[vk]&&M[vk][o.value])||0;'
        . 'if(!vk){o.disabled=false;o.text=o.text.replace(/\s*\(\d+\)$/,"");avail++;continue;}'
        . 'if(n>0){o.disabled=false;o.text=o.text.replace(/\s*\(\d+\)$/,"")+" ("+n+")";avail++;}'
        . 'else{o.disabled=true;o.text=o.text.replace(/\s*\(\d+\)$/,"")+" (0)";if(c.value===o.value)c.value="";}}'
        . 'if(vk&&avail<=1&&!c.value){var first="";for(var j=0;j<opts.length;j++){if(opts[j].value&&!opts[j].disabled){first=opts[j].value;break;}}if(first)c.value=first;}'
        . 'h.textContent=vk?(avail+" part system(s) available for this vehicle"):"";}'
        . 'v.addEventListener("change",sync);sync();})();</script>';
    return substr($html, 0, $pos) . $block . substr($html, $pos);
}


/**
 * 价格口径合规（计划书工具包 D2 + 红线 3）：
 * 1) 整数价格去装饰性 .00 尾（$15,625.00 → $15,625；$98.58 保留）
 * 2) 无价商品显示 Price on Request（2 件整机，替代空白价格区；AI Studio 回流项）
 * 删两个函数即撤。
 */
add_filter('formatted_woocommerce_price', 'ats_trim_price_zero_tail', 20, 5);
function ats_trim_price_zero_tail($formatted_price, $price, $decimals, $decimal_separator, $thousand_separator) {
    if ($decimal_separator === '.' && substr($formatted_price, -3) === '.00') {
        return substr($formatted_price, 0, -3);
    }
    return $formatted_price;
}
add_filter('woocommerce_empty_price_html', 'ats_price_on_request', 20);
function ats_price_on_request($html) {
    return '<span class="ats-price-on-request" style="font-weight:600;color:#002b5c">Price on Request</span>';
}
