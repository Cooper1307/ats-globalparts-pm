<?php
/**
 * 给首页补上《结构层配置清单》要求的「五个车种大图入口」（2026-11-14）。
 *
 * 构想原文（进度汇报/20261106_结构层配置清单.md 第三节）：
 *   「首页照样摆五个车种的大图，客户点『手动托盘车』进到的是贴了这个标签的所有配件」
 *   「首页那五张图各挂一个链接就行」
 *
 * 只读核实：首页 ID 32814 是普通页面内容（Elementor 未启用、页面模板为空），
 * 正文 1233 字节只有一段介绍 + Browse by part 四条文字链接 + How to order + Contact，
 * 主内容区 0 张图。所以只改 post_content，不动主题模板、不装插件、不新增媒体。
 *
 * 图片从现有 465 件商品的主图里各挑一张（large 尺寸，白底方形），
 * 不裁剪、不上传、不改文件名。卡片区样式写成带 ats- 前缀的内联 style 块，
 * 随内容一起输出，不写主题 CSS 文件。
 *
 * 插入位置：现成「Browse by part」那组列表之后、「How to order」之前。
 * 原文完整保留，只在中间插入一段；退回时删掉带标记的那一段即可。
 *
 * 用法：wp eval-file 本脚本 --path=D:\ats-site\public_html --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认，只打印）/ real（写入）
 * 可重复跑：靠「ats-vehicle-cards 标记是否已存在」判定，不会重复插入。
 * 退回：把首页正文还原成下面 ORIGINAL_CONTENT 常量（1233 字节原文），
 *       或用改站前备份 db_20261114_1726.sql 还原。
 */
global $wpdb;

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) { echo "MODE must be dry|real\n"; exit(2); }
echo "MODE=$MODE\n";

$FRONT = (int) get_option('page_on_front');
// 起点用完整的 <style> 开标签本身，替换时不会残留半截标签；
// 终点用一个紧跟在结束 div 后的注释。两者都必须在同一行里连写。
$MARK_BEGIN = '<style id="ats-vehicle-cards-css">';
$MARK_END   = '<!-- ats-vehicle-cards end -->';

// 改动前原文，一字不改地留着，用于退回与比对
$ORIGINAL = <<<'HTML'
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

// 特殊模式：把首页正文还原成原文，用来清掉早期版本留下的半截标签。
// 只在这一步单独跑，随后正常 real 重新插入。
if (getenv('ATS_RESET') === '1') {
    $cur = $wpdb->get_var($wpdb->prepare(
        "SELECT post_content FROM {$wpdb->posts} WHERE ID=%d", $FRONT));
    echo 'RESET_MODE=1 CURRENT_LEN=' . strlen((string) $cur) . "\n";
    if ($MODE !== 'real') { echo "  设 REVIEW_MODE=real 才执行还原\n"; echo "DRY_DONE\n"; exit(0); }
    $wpdb->update($wpdb->posts, array('post_content' => $ORIGINAL), array('ID' => $FRONT));
    clean_post_cache($FRONT);
    $after = $wpdb->get_var($wpdb->prepare(
        "SELECT post_content FROM {$wpdb->posts} WHERE ID=%d", $FRONT));
    echo '  RESET_TO_ORIGINAL=' . (trim((string) $after) === trim($ORIGINAL) ? 'YES' : 'NO') . "\n";
    echo "RESET_DONE\n";
    exit(0);
}

// 五个车种：显示名、网址别名、代表商品 ID（主图来源）
$VEHICLES = array(
    array('Manual Pallet Truck',     'manual-pallet-truck',     29255),
    array('Electric Pallet Truck',   'electric-pallet-truck',   29148),
    array('Electric Stacker',        'electric-stacker',        29161),
    array('Reach Truck',             'reach-truck',             29772),
    array('Counterbalance Forklift', 'counterbalance-forklift', 29978),
);

// 纯 CSS 内容，不含 <style> 标签；开标签由 $MARK_BEGIN 充当
$css = <<<'CSS'
.ats-vehicle-cards{margin:38px 0 42px;font-family:inherit}
.ats-vehicle-cards__title{font-size:20px;font-weight:600;color:#242424;margin:0 0 18px;line-height:1.35}
.ats-vehicle-cards__grid{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:16px}
.ats-vehicle-cards__card{display:block;text-decoration:none;border:1px solid #E8E8E8;border-radius:10px;overflow:hidden;background:#FFFFFF;transition:box-shadow .2s ease,transform .2s ease,border-color .2s ease}
.ats-vehicle-cards__card:hover,.ats-vehicle-cards__card:focus{box-shadow:0 8px 22px rgba(22,27,137,.13);transform:translateY(-2px);border-color:#161B89}
.ats-vehicle-cards__imgwrap{position:relative;display:block;width:100%;aspect-ratio:1/1;background:#F8F8F8;overflow:hidden}
.ats-vehicle-cards__img{display:block;width:100%;height:100%;object-fit:contain;background:#FFFFFF;transition:transform .25s ease}
.ats-vehicle-cards__card:hover .ats-vehicle-cards__img{transform:scale(1.05)}
.ats-vehicle-cards__body{padding:12px 10px 14px;text-align:center}
.ats-vehicle-cards__name{display:block;font-size:15px;font-weight:500;color:#242424;line-height:1.35;min-height:40px}
.ats-vehicle-cards__count{display:block;margin-top:5px;font-size:14px;color:#767676}
@media (max-width:1100px){.ats-vehicle-cards__grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media (max-width:720px){.ats-vehicle-cards__grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.ats-vehicle-cards__name{font-size:14px;min-height:38px}}
@media (max-width:420px){.ats-vehicle-cards__grid{gap:10px}.ats-vehicle-cards__name{font-size:13px}}
CSS;
// style 块里也不留换行，避免 wpautop 在 CSS 中插 <br>
$css = str_replace(array("\r", "\n"), '', $css);

$cards = array();
foreach ($VEHICLES as $v) {
    list($name, $slug, $pid) = $v;
    $term = get_term_by('slug', $slug, 'pa_vehicle-model');
    $count = $term ? (int) $term->count : 0;
    $thumb = get_post_thumbnail_id($pid);
    $src = $thumb ? wp_get_attachment_image_url($thumb, 'large') : '';
    $file_ok = $thumb ? is_file(get_attached_file($thumb)) : false;
    if (!$src || !$file_ok) {
        echo "  图片取不到，停止：车种=$name 商品=$pid 附件=$thumb\n";
        exit(3);
    }
    $url = '/shop/?filter_vehicle-model=' . $slug;
    $cards[] = array($name, $url, $count, str_replace('http://127.0.0.1:8080', '', $src));
}

// 生成卡片区 HTML
// 关键：整段卡片区必须挤成一行，标签之间不能有换行。
// WordPress 的 wpautop 会把内容里的换行转成 <br />，而 <br> 在 CSS grid 里
// 会被当成一个独立格子，把五张卡挤成 3+2 两行（11-14 实测踩过）。
// 同理，注释单独一行会被包成 <p><!-- ... --></p>，所以注释与标签连写。
// 起点是一个完整的 <style> 开标签（带 id），终点是紧跟在结束 div 后的注释。
// 两者之间是纯 CSS 与卡片标签，全程连写无换行。
$html = $MARK_BEGIN . $css . '</style>';
$html .= '<div class="ats-vehicle-cards">';
$html .= '<h2 class="ats-vehicle-cards__title">Browse by vehicle</h2>';
$html .= '<div class="ats-vehicle-cards__grid">';
foreach ($cards as $c) {
    list($name, $url, $count, $src) = $c;
    $html .= '<a class="ats-vehicle-cards__card" href="' . esc_url($url) . '">';
    $html .= '<span class="ats-vehicle-cards__imgwrap">';
    $html .= '<img class="ats-vehicle-cards__img" src="' . esc_url($src) . '"'
        . ' alt="' . esc_attr($name) . ' parts" loading="lazy" decoding="async"'
        . ' onerror="this.style.display=\'none\'">';
    $html .= '</span>';
    $html .= '<span class="ats-vehicle-cards__body">';
    $html .= '<span class="ats-vehicle-cards__name">' . esc_html($name) . '</span>';
    $html .= '<span class="ats-vehicle-cards__count">' . $count . ' parts</span>';
    $html .= '</span></a>';
}
$html .= '</div></div>' . $MARK_END;

// 插入点：Browse by part 的列表之后、How to order 之前。
// 用单个标题做锚点，不依赖换行符是 CRLF 还是 LF（实测两者会不一致）。
$anchor = '<h2>How to order</h2>';
$content = $wpdb->get_var($wpdb->prepare(
    "SELECT post_content FROM {$wpdb->posts} WHERE ID=%d", $FRONT));

echo "FRONT_ID=$FRONT\n";
echo 'CURRENT_LEN=' . strlen((string) $content) . "\n";
echo 'ORIGINAL_LEN=' . strlen($ORIGINAL) . "\n";
echo 'HAS_MARK=' . (strpos((string) $content, $MARK_BEGIN) !== false ? 'YES' : 'NO') . "\n";
echo 'ANCHOR_FOUND=' . (strpos((string) $content, $anchor) !== false ? 'YES' : 'NO') . "\n";
echo 'ANCHOR_COUNT=' . substr_count((string) $content, $anchor) . "\n";
echo 'CONTENT_MATCHES_ORIGINAL=' . (trim((string) $content) === trim($ORIGINAL) ? 'YES' : 'NO') . "\n";
echo 'CARDS=' . count($cards) . "\n";
foreach ($cards as $c) {
    echo '  ' . str_pad($c[0], 26) . ' 件数=' . $c[2] . ' -> ' . $c[1] . "\n";
    echo '     img = ' . $c[3] . "\n";
}
echo 'GENERATED_HTML_LEN=' . strlen($html) . "\n";

// 判定：没有标记要插入；有标记但内容与当前生成的不一致，要整段替换
$mark_pos = strpos((string) $content, $MARK_BEGIN);
$end_pos = strpos((string) $content, $MARK_END);
$has_full_block = ($mark_pos !== false && $end_pos !== false && $end_pos > $mark_pos);
$existing_block = '';
if ($has_full_block) {
    $existing_block = substr((string) $content, $mark_pos,
        $end_pos + strlen($MARK_END) - $mark_pos);
}
$hits = 0;
if (!$has_full_block) $hits = 1;                       // 需要插入
elseif ($existing_block !== $html) $hits = 1;           // 需要替换旧版
echo 'HAS_FULL_BLOCK=' . ($has_full_block ? 'YES' : 'NO') . "\n";
echo 'BLOCK_MATCHES_CURRENT=' . ($has_full_block && $existing_block === $html ? 'YES' : 'NO') . "\n";
echo "CARD_HITS=$hits\n";

if (getenv('ATS_PRINT_HTML') === '1') {
    echo "=== GENERATED_HTML_BEGIN ===\n" . $html . "\n=== GENERATED_HTML_END ===\n";
    echo "=== ORIGINAL_CONTENT_FOR_ROLLBACK_BEGIN ===\n" . $ORIGINAL . "\n=== ORIGINAL_CONTENT_FOR_ROLLBACK_END ===\n";
}

if ($MODE !== 'real') { echo "DRY_DONE\n"; exit(0); }

// ---- real ----
if (!$hits) { echo "  卡片区已是当前版本，无需改动\n"; echo "CARD_FIX_DONE\n"; exit(0); }

if ($has_full_block) {
    // 已有旧版：按注释标记整段替换，不动其它内容
    $new = substr((string) $content, 0, $mark_pos) . $html
         . substr((string) $content, $end_pos + strlen($MARK_END));
    echo "  替换已有卡片区（旧 " . strlen($existing_block) . " 字节 -> 新 "
        . strlen($html) . " 字节）\n";
} else {
    if (substr_count((string) $content, $anchor) !== 1) {
        echo "  插入位置不唯一或找不到，停止写入（首页正文可能被改过）\n";
        exit(4);
    }
    $new = str_replace($anchor, $html . "\n\n" . $anchor, $content);
    echo "  首次插入卡片区\n";
}
$res = $wpdb->update($wpdb->posts, array('post_content' => $new), array('ID' => $FRONT));
if ($res === false) { echo "  写入失败\n"; exit(5); }
clean_post_cache($FRONT);
echo "  HOME_CARDS_INSERTED\n";

// 复读校验
$after = $wpdb->get_var($wpdb->prepare(
    "SELECT post_content FROM {$wpdb->posts} WHERE ID=%d", $FRONT));
echo 'VERIFY_LEN=' . strlen((string) $after) . "\n";
echo 'VERIFY_HAS_MARK=' . (strpos((string) $after, $MARK_BEGIN) !== false ? 'YES' : 'NO') . "\n";
echo 'VERIFY_MARK_COUNT=' . substr_count((string) $after, $MARK_BEGIN) . "\n";
// 只数真正的链接标签，别把 CSS 里的类名选择器算进去
echo 'VERIFY_CARD_LINKS=' . substr_count((string) $after, '<a class="ats-vehicle-cards__card"') . "\n";
echo 'VERIFY_IMG_TAGS=' . substr_count((string) $after, '<img class="ats-vehicle-cards__img"') . "\n";
echo 'VERIFY_OLD_SECTIONS=' . (strpos((string) $after, '<h2>How to order</h2>') !== false
    && strpos((string) $after, '<h2>Contact</h2>') !== false ? 'KEPT' : 'LOST') . "\n";
echo "CARD_FIX_DONE\n";
