<?php
// 审校包只读导出脚本。全程 SELECT + 读文件，只写「对外审校包_20261110/01_待审文件」下的新副本。
// 用法：eval-file 本脚本 [dry|real]；dry 只打印清单不落盘。
global $wpdb;

// 注意：wp-cli eval-file 下 $argv 不可靠（实测为 null），改用环境变量传模式
$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) { echo "MODE must be dry|real\n"; exit(2); }

// eval-file 的 __DIR__ 指向临时目录，不能用来推算项目根；此处按本脚本所属项目硬编码
define('PROJ_ROOT', 'D:/MyData/projects/02_独立站');
$ROOT = PROJ_ROOT;
$OUT  = $ROOT . '/对外审校包_20261110/01_待审文件';
$DATE = '2026-11-11';

if ($MODE === 'real' && !is_dir($OUT) && !mkdir($OUT, 0755, true)) {
    fwrite(STDERR, "无法创建目录 $OUT\n"); exit(3);
}

$log = array();   // [文件ID, 来源, 行数或字节]

// ---------- 带行号文本生成 ----------
function ats_num_lines($text) {
    $lines = preg_split("/\r\n|\r|\n/", (string)$text);
    $out = array();
    $n = 1;
    foreach ($lines as $l) { $out[] = $n . '| ' . $l; $n++; }
    return implode("\n", $out);
}

function ats_write($mode, $out, $fileId, $filename, $source, $content, &$log, $numbered) {
    $body = $numbered ? ats_num_lines($content) : $content;
    $lines = substr_count($body, "\n") + 1;
    $target = $out . '/' . $fileId . '_' . $filename;
    if ($mode === 'real') {
        file_put_contents($target, "\xEF\xBB\xBF" . $body);
    }
    $log[] = array($fileId, $source, $numbered ? ($lines . ' 行') : (strlen($body) . ' 字节'));
    return $target;
}

// ---------- 1. 页面 S01-S06 ----------
$pages = array(
    array('S01', '首页.md',            32814, 'publish 页面'),
    array('S02', '条款页.md',          32809, 'draft 页面'),
    array('S03', '物流页.md',          32810, 'draft 页面'),
    array('S04', '退换货与保修页.md',  32811, 'draft 页面'),
    array('S05', '隐私页.md',          3,     'draft 页面'),
    array('S06', '联系页.md',          4439,  'publish 页面'),
);
foreach ($pages as $p) {
    list($fid, $fname, $pid) = $p;
    $r = $wpdb->get_row($wpdb->prepare(
        "SELECT post_title, post_name, post_status, post_content FROM {$wpdb->posts} WHERE ID=%d", $pid));
    if (!$r) { echo "MISS page $pid\n"; continue; }
    $head = "# $fid " . $r->post_title . "\n"
          . "> 来源：WordPress 页面 ID " . $pid . "（slug " . $r->post_name . "，状态 " . $r->post_status . "）。只读导出于 $DATE。\n"
          . "> 行号按本文件 `N|` 前缀计；抄「原文」时只取 `|` 之后的内容。\n\n";
    ats_write($MODE, $OUT, $fid, $fname, 'wp_posts ID=' . $pid, $head . $r->post_content, $log, true);
}

// ---------- 2. S07 页脚、页头与导航 ----------
$s7 = "# S07 页脚、页头与导航文字\n"
    . "> 来源：WordPress 主题配置与导航菜单。只读导出于 $DATE。行号按 `N|` 前缀计。\n\n";

$s7 .= "## 一、页脚版权（来源：xts-woodmart-options → copyrights）\n\n";
$raw = $wpdb->get_var("SELECT option_value FROM {$wpdb->options} WHERE option_name='xts-woodmart-options' LIMIT 1");
$o = @unserialize((string)$raw);
$s7 .= isset($o['copyrights']) ? (string)$o['copyrights'] : '(空)';

$s7 .= "\n\n## 二、页脚版权第二行（来源：xts-woodmart-options → copyrights2）\n\n";
$s7 .= isset($o['copyrights2']) ? (string)$o['copyrights2'] : '(空)';

$s7 .= "\n\n## 三、页头文字（来源：whb_header_383034 结构中的 text 元素）\n\n";
$hbRaw = $wpdb->get_var("SELECT option_value FROM {$wpdb->options} WHERE option_name='whb_header_383034' LIMIT 1");
$hb = json_decode((string)$hbRaw, true);
$texts = array();
if (is_array($hb)) {
    $walk = function ($node) use (&$walk, &$texts) {
        if (is_array($node)) {
            if (isset($node['type']) && isset($node['params']) && is_array($node['params'])
                && isset($node['params']['text']) && trim((string)$node['params']['text']) !== '') {
                $texts[] = '[' . $node['type'] . '] ' . (string)$node['params']['text'];
            }
            foreach ($node as $k => $v) { if ($k !== 'params') { $walk($v); } else { $walk($v); } }
        }
    };
    $walk($hb);
}
$s7 .= $texts ? implode("\n", $texts) : '(未在页头结构中找到 text 元素)';

$s7 .= "\n\n## 四、可见导航菜单（来源：wp_posts nav_menu_item，publish 状态）\n\n";
$items = $wpdb->get_results(
    "SELECT p.ID, p.post_title,
            (SELECT meta_value FROM {$wpdb->postmeta} m WHERE m.post_id=p.ID AND m.meta_key='_menu_item_url' LIMIT 1) AS url
     FROM {$wpdb->posts} p WHERE p.post_type='nav_menu_item' AND p.post_status='publish' ORDER BY p.ID");
$mlines = array();
foreach ((array)$items as $it) {
    $t = trim((string)$it->post_title);
    $u = trim((string)$it->url);
    $mlines[] = $t . ' → ' . ($u !== '' ? $u : '(无网址，页面/分类链接)');
}
$s7 .= $mlines ? implode("\n", $mlines) : '(无可见菜单项)';

ats_write($MODE, $OUT, 'S07', '页脚页头与导航.md', 'xts-woodmart-options + whb_header_383034 + nav_menu_item', $s7, $log, true);

// ---------- 3. S08 商品文案样例（按分类抽 2 条，只抽有货分类） ----------
$cats = $wpdb->get_results(
    "SELECT t.term_id, t.name FROM {$wpdb->terms} t
     JOIN {$wpdb->term_taxonomy} tt ON tt.term_id=t.term_id
     WHERE tt.taxonomy='product_cat' AND tt.count > 0
     ORDER BY tt.count DESC");
$s8 = "# S08 商品文案样例（按分类抽取）\n"
    . "> 来源：wp_posts / wp_postmeta。抽取规则：每个有货分类取前 2 件（按 ID 升序），共约 19 件，不代表全量 465 件。只读导出于 $DATE。\n"
    . "> 行号按 `N|` 前缀计。零售价为库内原始值，未经润色。\n\n";
$sn = 0;
foreach ((array)$cats as $c) {
    $prods = $wpdb->get_results($wpdb->prepare(
        "SELECT p.ID, p.post_title, p.post_name, p.post_status
         FROM {$wpdb->posts} p
         JOIN {$wpdb->term_relationships} tr ON tr.object_id=p.ID
         JOIN {$wpdb->term_taxonomy} tt ON tt.term_taxonomy_id=tr.term_taxonomy_id AND tt.taxonomy='product_cat'
         WHERE tt.term_id=%d AND p.post_type='product'
         ORDER BY p.ID ASC LIMIT 2", $c->term_id));
    if (!$prods) continue;
    $s8 .= "## 分类：" . $c->name . "\n\n";
    foreach ((array)$prods as $pr) {
        $sn++;
        $desc = $wpdb->get_var($wpdb->prepare(
            "SELECT meta_value FROM {$wpdb->postmeta} WHERE post_id=%d AND meta_key='_yoast_wpseo_metadesc' LIMIT 1", $pr->ID));
        $price = $wpdb->get_var($wpdb->prepare(
            "SELECT meta_value FROM {$wpdb->postmeta} WHERE post_id=%d AND meta_key='_price' LIMIT 1", $pr->ID));
        $sku = $wpdb->get_var($wpdb->prepare(
            "SELECT meta_value FROM {$wpdb->postmeta} WHERE post_id=%d AND meta_key='_sku' LIMIT 1", $pr->ID));
        $s8 .= "### 样例 " . $sn . "（商品 ID " . $pr->ID . "）\n"
             . "标题: " . $pr->post_title . "\n"
             . "货号: " . ($sku !== null && $sku !== '' ? $sku : '(空)') . "\n"
             . "网址别名: " . $pr->post_name . "\n"
             . "状态: " . $pr->post_status . "\n"
             . "零售价: " . ($price !== null && $price !== '' ? $price : '(空)') . "\n"
             . "搜索简介(Yoast): " . ($desc !== null && $desc !== '' ? $desc : '(空)') . "\n\n";
    }
}
ats_write($MODE, $OUT, 'S08', '商品文案样例.md', 'wp_posts + wp_postmeta（按分类抽样 ' . $sn . ' 件）', $s8, $log, true);

// ---------- 4. 选审副本 P/C/V（原样复制，不加速进行号） ----------
$copies = array(
    array('P01', '交接指令_全店导出.md',           $ROOT . '/操作指南/20261109_交接指令_AccioWork全店商品导出.md'),
    array('P02', '交接指令_补数据.md',             $ROOT . '/操作指南/20261109_交接指令_AccioWork补数据.md'),
    array('C01', '通用MCP服务配置说明.md',         $ROOT . '/操作指南/20261110_通用MCP服务配置说明.md'),
    array('C02', 'MCP与工具配置说明.md',           $ROOT . '/操作指南/20261110_MCP与工具配置说明.md'),
    array('C03', 'CodeBuddy集成服务与配置设计.md', $ROOT . '/操作指南/20261110_CodeBuddy集成服务与配置设计.md'),
    array('V01', '前后端进度汇总.md',              $ROOT . '/进度汇报/20261110_前后端进度汇总.md'),
    array('V02', '工程线与一句线状态.md',          $ROOT . '/工程线.md'),
);
foreach ($copies as $cp) {
    list($fid, $fname, $src) = $cp;
    if (!is_file($src)) { echo "MISS copy $src\n"; continue; }
    $content = file_get_contents($src);
    ats_write($MODE, $OUT, $fid, $fname, '副本 ' . $src, $content, $log, false);
}

// ---------- 汇总输出 ----------
echo "MODE=$MODE\n";
foreach ($log as $row) {
    printf("%-4s 来源=%-58s %s\n", $row[0], $row[1], $row[2]);
}
echo ($MODE === 'real' ? 'EXPORT_DONE' : 'DRY_DONE') . "\n";
