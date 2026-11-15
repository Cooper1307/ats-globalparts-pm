<?php
/**
 * 把首页「Browse by part」四条干巴巴的文字链接换成四张带图卡片（2026-11-14）。
 *
 * 用户原话：「目前需要做得更加引导用户点击一点」。
 * 只读核实：首页 32814 是普通页面内容，正文里这段是
 *   <h2>Browse by part</h2> + <ul> 四条文字链接；
 * 上一轮已在 How to order 前插入了五个车种卡片（ats-vehicle-cards）。
 * 四个部位分类件数：body 69、wheel 106、handle 5、全部商品 465。
 * 图片全部复用站内现成商品主图，不上传、不裁剪、不改文件名。
 *
 * 视觉沿用上一轮车种卡片那套：方形白底图、圆角描边、轻悬停、懒加载、
 * 等宽网格、响应式换行。只换前缀为 ats-part-cards，避免样式互相覆盖。
 * 不引入新字体、新色板、新组件库，不写主题 CSS 文件。
 *
 * 关键坑：WordPress 的 wpautop 会把正文换行转成 <br>，而 <br> 在 CSS grid
 * 里会被当成独立格子，把卡片挤成错行。所以整段 CSS 与 HTML 挤成一行输出，
 * 标签之间不留换行；注释也与标签连写，不被包成 <p>。
 *
 * 用法：wp eval-file 本脚本 --path=D:\ats-site\public_html --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认，只打印）/ real（写入）
 *   ATS_RESET=1 & REVIEW_MODE=real：把卡片区还原成原来的四条文字链接
 *   ATS_PRINT_HTML=1：打印生成的 HTML 与还原用原文
 * 可重复跑：靠「标记块是否存在且与当前生成一致」判定，正式跑后再 dry 为 0 命中。
 * 退回：ATS_RESET=1 还原，或用改站前备份
 *       C:\ats-backups\db\db_20261114_2250.sql 还原。
 */
global $wpdb;

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) { echo "MODE must be dry|real\n"; exit(2); }
echo "MODE=$MODE\n";

$FRONT = (int) get_option('page_on_front');
$MARK_BEGIN = '<style id="ats-part-cards-css">';
$MARK_END   = '<!-- ats-part-cards end -->';

// 改动前的标题与列表，一字不改留着，用于退回与比对
$ORIGINAL_SECTION = <<<'HTML'
<h2>Browse by part</h2>
<ul>
<li><a href="/product-category/body/">Body &amp; frame parts</a></li>
<li><a href="/product-category/wheel/">Wheels, castors &amp; load rollers</a></li>
<li><a href="/product-category/handle/">Handles, pumps &amp; controls</a></li>
<li><a href="/shop/">All products</a></li>
</ul>
HTML;

// 特殊模式：还原成原来的四条文字链接
if (getenv('ATS_RESET') === '1') {
    echo "RESET_MODE=1\n";
    if ($MODE !== 'real') { echo "  设 REVIEW_MODE=real 才执行还原\n"; echo "DRY_DONE\n"; exit(0); }
    $cur = (string) $wpdb->get_var($wpdb->prepare(
        "SELECT post_content FROM {$wpdb->posts} WHERE ID=%d", $FRONT));
    $mp = strpos($cur, $MARK_BEGIN);
    $ep = strpos($cur, $MARK_END);
    if ($mp === false || $ep === false || $ep <= $mp) {
        echo "  找不到卡片区标记，无需还原\nRESET_DONE\n"; exit(0);
    }
    $new = substr($cur, 0, $mp) . $ORIGINAL_SECTION . substr($cur, $ep + strlen($MARK_END));
    $wpdb->update($wpdb->posts, array('post_content' => $new), array('ID' => $FRONT));
    clean_post_cache($FRONT);
    echo '  RESET_TO_LIST=' . (strpos((string) $wpdb->get_var($wpdb->prepare(
        "SELECT post_content FROM {$wpdb->posts} WHERE ID=%d", $FRONT)),
        '<h2>Browse by part</h2>') !== false ? 'YES' : 'NO') . "\n";
    echo "RESET_DONE\n";
    exit(0);
}

// 四个部位：显示名、原链接、分类 slug、代表商品 ID（主图来源）。
// 前三个用各自分类里的实物图；「All products」用整机分类商品 29060 的主图，
// 与前三张都不重复，也正好代表「全部商品」。
// Handles 用 32315：handle 分类里多数主图带红框与 ATS 水印，这张是干净白底
// 的黑色把手，与另外三张卡片视觉一致，且语义对得上。
$PARTS = array(
    array('Body and Frame Parts', '/product-category/body/',   'body',   29130),
    array('Wheels and Castors',   '/product-category/wheel/',  'wheel',  29046),
    array('Handles and Controls', '/product-category/handle/', 'handle', 32315),
    array('All products',         '/shop/',                    '',       29060),
);

$total = (int) $wpdb->get_var(
    "SELECT COUNT(*) FROM {$wpdb->posts} WHERE post_type='product' AND post_status='publish'");

$cards = array();
foreach ($PARTS as $p) {
    list($name, $url, $slug, $pid) = $p;
    $count = $slug ? (int) ((get_term_by('slug', $slug, 'product_cat'))->count ?? 0) : $total;
    $thumb = $pid ? get_post_thumbnail_id((int) $pid) : 0;
    // All products 那张直接复用 body 的代表图附件 ID
    if (!$thumb && $pid) $thumb = (int) $pid;
    $src = $thumb ? wp_get_attachment_image_url($thumb, 'large') : '';
    $file_ok = $thumb ? is_file(get_attached_file($thumb)) : false;
    if (!$src || !$file_ok) {
        echo "  图片取不到，停止：部位=$name 商品/附件=$pid 附件=$thumb\n";
        exit(3);
    }
    $src = str_replace('http://127.0.0.1:8080', '', $src);
    $cards[] = array($name, $url, $count, $src);
}

$css = <<<'CSS'
.ats-part-cards{margin:0 0 34px;font-family:inherit}
.ats-part-cards__title{font-size:20px;font-weight:600;color:#242424;margin:0 0 6px;line-height:1.35}
.ats-part-cards__hint{font-size:14px;color:#767676;margin:0 0 18px;line-height:1.5}
.ats-part-cards__grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}
.ats-part-cards__card{display:block;text-decoration:none;border:1px solid #E8E8E8;border-radius:10px;overflow:hidden;background:#FFFFFF;transition:box-shadow .2s ease,transform .2s ease,border-color .2s ease}
.ats-part-cards__card:hover,.ats-part-cards__card:focus{box-shadow:0 8px 22px rgba(22,27,137,.13);transform:translateY(-2px);border-color:#161B89}
.ats-part-cards__imgwrap{position:relative;display:block;width:100%;aspect-ratio:1/1;background:#F8F8F8;overflow:hidden}
.ats-part-cards__img{display:block;width:100%;height:100%;object-fit:contain;background:#FFFFFF;transition:transform .25s ease}
.ats-part-cards__card:hover .ats-part-cards__img{transform:scale(1.05)}
.ats-part-cards__body{padding:12px 10px 14px;text-align:center}
.ats-part-cards__name{display:block;font-size:15px;font-weight:500;color:#242424;line-height:1.35;min-height:40px}
.ats-part-cards__meta{display:flex;align-items:center;justify-content:center;gap:6px;margin-top:5px}
.ats-part-cards__count{font-size:14px;color:#767676}
.ats-part-cards__arrow{font-size:15px;color:#161B89;line-height:1}
@media (max-width:1100px){.ats-part-cards__grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media (max-width:720px){.ats-part-cards__grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.ats-part-cards__name{font-size:14px;min-height:38px}}
@media (max-width:420px){.ats-part-cards__grid{gap:10px}.ats-part-cards__name{font-size:13px}}
CSS;
$css = str_replace(array("\r", "\n"), '', $css);

// 整段单行输出，标签之间不留换行
$html = $MARK_BEGIN . $css . '</style>';
$html .= '<div class="ats-part-cards">';
$html .= '<h2 class="ats-part-cards__title">Browse by part</h2>';
$html .= '<p class="ats-part-cards__hint">Choose a category to narrow down the parts, or send us a photo of the old part.</p>';
$html .= '<div class="ats-part-cards__grid">';
foreach ($cards as $c) {
    list($name, $url, $count, $src) = $c;
    $html .= '<a class="ats-part-cards__card" href="' . esc_url($url) . '">';
    $html .= '<span class="ats-part-cards__imgwrap">';
    $html .= '<img class="ats-part-cards__img" src="' . esc_url($src) . '"'
        . ' alt="' . esc_attr($name) . '" loading="lazy" decoding="async"'
        . ' onerror="this.style.display=\'none\'">';
    $html .= '</span><span class="ats-part-cards__body">';
    $html .= '<span class="ats-part-cards__name">' . esc_html($name) . '</span>';
    $html .= '<span class="ats-part-cards__meta">';
    $html .= '<span class="ats-part-cards__count">' . $count . ' parts</span>';
    $html .= '<span class="ats-part-cards__arrow" aria-hidden="true">&rarr;</span>';
    $html .= '</span></span></a>';
}
$html .= '</div></div>' . $MARK_END;

$content = (string) $wpdb->get_var($wpdb->prepare(
    "SELECT post_content FROM {$wpdb->posts} WHERE ID=%d", $FRONT));

echo "FRONT_ID=$FRONT\n";
echo 'CURRENT_LEN=' . strlen($content) . "\n";
echo 'CARDS=' . count($cards) . "\n";
foreach ($cards as $c) {
    echo '  ' . str_pad($c[0], 26) . ' 件数=' . $c[2] . ' -> ' . $c[1] . "\n";
    echo '     img = ' . $c[3] . "\n";
}
echo 'GENERATED_HTML_LEN=' . strlen($html) . "\n";

// 定位旧区块：标题 + ul，容忍 CRLF/LF
$pattern = '/<h2>Browse by part<\/h2>\s*<ul>[\s\S]*?<\/ul>/';
$old_found = (bool) preg_match($pattern, $content, $old_match);
$mp = strpos($content, $MARK_BEGIN);
$ep = strpos($content, $MARK_END);
$has_full_block = ($mp !== false && $ep !== false && $ep > $mp);
$existing_block = $has_full_block
    ? substr($content, $mp, $ep + strlen($MARK_END) - $mp) : '';

echo 'OLD_LIST_FOUND=' . ($old_found ? 'YES' : 'NO') . "\n";
echo 'HAS_FULL_BLOCK=' . ($has_full_block ? 'YES' : 'NO') . "\n";
echo 'BLOCK_MATCHES_CURRENT=' . ($has_full_block && $existing_block === $html ? 'YES' : 'NO') . "\n";
echo 'VEHICLE_CARDS_KEPT=' . (strpos($content, 'ats-vehicle-cards-css') !== false ? 'YES' : 'NO') . "\n";

$hits = 0;
if ($has_full_block) {
    if ($existing_block !== $html) $hits = 1;   // 替换旧版
} elseif ($old_found) {
    $hits = 1;                                   // 首次替换文字列表
}
echo "PART_HITS=$hits\n";

if (getenv('ATS_PRINT_HTML') === '1') {
    echo "=== GENERATED_HTML_BEGIN ===\n" . $html . "\n=== GENERATED_HTML_END ===\n";
    echo "=== ORIGINAL_SECTION_FOR_ROLLBACK_BEGIN ===\n" . $ORIGINAL_SECTION
        . "\n=== ORIGINAL_SECTION_FOR_ROLLBACK_END ===\n";
}

if ($MODE !== 'real') { echo "DRY_DONE\n"; exit(0); }

// ---- real ----
if (!$hits) { echo "  卡片区已是当前版本，无需改动\nPART_FIX_DONE\n"; exit(0); }

if ($has_full_block) {
    $new = substr($content, 0, $mp) . $html . substr($content, $ep + strlen($MARK_END));
    echo "  替换已有部位卡片区（旧 " . strlen($existing_block) . " 字节 -> 新 "
        . strlen($html) . " 字节）\n";
} else {
    if (preg_match_all($pattern, $content, $all) !== 1) {
        echo "  旧列表不唯一或找不到，停止写入\n"; exit(4);
    }
    $new = preg_replace($pattern, $html, $content, 1);
    echo "  首次把文字列表换成卡片区\n";
}
if ($new === null) { echo "  替换失败\n"; exit(5); }
$res = $wpdb->update($wpdb->posts, array('post_content' => $new), array('ID' => $FRONT));
if ($res === false) { echo "  写入失败\n"; exit(6); }
clean_post_cache($FRONT);
echo "  PART_CARDS_INSERTED\n";

$after = (string) $wpdb->get_var($wpdb->prepare(
    "SELECT post_content FROM {$wpdb->posts} WHERE ID=%d", $FRONT));
echo 'VERIFY_LEN=' . strlen($after) . "\n";
echo 'VERIFY_MARK_COUNT=' . substr_count($after, $MARK_BEGIN) . "\n";
echo 'VERIFY_CARD_LINKS=' . substr_count($after, '<a class="ats-part-cards__card"') . "\n";
echo 'VERIFY_IMG_TAGS=' . substr_count($after, '<img class="ats-part-cards__img"') . "\n";
echo 'VERIFY_OLD_LIST_GONE=' . (preg_match($pattern, $after) ? 'NO' : 'YES') . "\n";
echo 'VERIFY_VEHICLE_CARDS_KEPT=' . (strpos($after, 'ats-vehicle-cards-css') !== false ? 'YES' : 'NO') . "\n";
echo 'VERIFY_OLD_SECTIONS_KEPT=' . (strpos($after, '<h2>How to order</h2>') !== false
    && strpos($after, '<h2>Contact</h2>') !== false ? 'YES' : 'NO') . "\n";
echo "PART_FIX_DONE\n";
