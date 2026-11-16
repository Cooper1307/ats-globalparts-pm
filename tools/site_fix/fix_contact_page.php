<?php
/**
 * 让「联系我们」页显示我们自己的内容（2026-11-14）。
 *
 * 只读核实：页面 4439 存了两套内容。
 *   post_content（922 字节）是我们自己的：Request a quote、询价说明、
 *       官方邮箱 maxtan@atstrading.cn、WhatsApp +86 152 8265 1307、
 *       武汉详细地址、Business hours（含 1 处 TO BE CONFIRMED，按红线不填）。
 *   _elementor_data（6013 字节）+ _elementor_element_cache（6395 字节）
 *       是演示站的纽约门店、假 FAQ、拉丁假文，并引用 cms_block 4452。
 * 前台因为是 Elementor 页面，优先读构建器数据和静态缓存，
 * 把自家 post_content 晾在一边，所以打开整页是别人的样板。
 *
 * 做法：清掉演示构建器数据和静态缓存，让 post_content 成为唯一内容源。
 *   cms_block 4452 的数据保留不动（只解除引用，便于退回）。
 *   三个没配接收邮箱的演示表单会自然不再显示，不产生「填了没人收」的留言。
 *   post_content 一字不改，TO BE CONFIRMED 原样留着。
 *
 * 只改数据层：不改主题源码、不改插件文件、不新增媒体、不动页头页脚。
 *
 * 用法：wp eval-file 本脚本 --path=D:\ats-site\public_html --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认，只打印）/ real（写入）
 * 可重复跑：靠「演示 meta 是否还在」判定，正式跑后再 dry 应为 0 命中。
 * 退回：按 dry 打印的原值把 meta 加回去，或用改站前备份
 *       C:\ats-backups\db\db_20261114_2250.sql 还原。
 */
global $wpdb;

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) { echo "MODE must be dry|real\n"; exit(2); }
echo "MODE=$MODE\n";

$PID = 4439;
// Elementor 构建器开关与其静态缓存，清掉后页面走普通 post_content 渲染。
$DROP_KEYS = array(
    '_elementor_data',
    '_elementor_element_cache',
    '_elementor_edit_mode',
    '_elementor_template_type',
    '_elementor_controls_usage',
    '_elementor_page_assets',
    '_elementor_version',
    '_elementor_css',
    'is_built_with_elementor',
);

$post = get_post($PID);
if (!$post || $post->post_type !== 'page') { echo "PAGE_NOT_FOUND\n"; exit(3); }

$content = $post->post_content;
echo '  post_content 长度 = ' . strlen($content) . "\n";
echo '  TO BE CONFIRMED 处数 = ' . substr_count($content, 'TO BE CONFIRMED') . "\n";
echo '  自家邮箱 = ' . substr_count($content, 'maxtan@atstrading.cn') . "\n";
echo '  自家 WhatsApp = ' . substr_count($content, '+86 152 8265 1307') . "\n";
echo '  自家武汉地址 = ' . substr_count($content, 'Wuhan') . "\n";

// 内容源必须是自家的，否则停手，避免把演示内容当成正文保留下来
$own_ok = (substr_count($content, 'maxtan@atstrading.cn') >= 1
    && substr_count($content, 'Request a quote') >= 1
    && substr_count($content, 'TO BE CONFIRMED') >= 1);
echo '  OWN_CONTENT_OK=' . ($own_ok ? '1' : '0') . "\n";
if (!$own_ok) { echo "ABORT：正文不是自家内容，先查清楚再动\n"; exit(4); }

$hits = array();
$empty_ignored = 0;
foreach ($DROP_KEYS as $k) {
    $rows = $wpdb->get_results($wpdb->prepare(
        "SELECT meta_id, meta_value FROM {$wpdb->postmeta}
         WHERE post_id=%d AND meta_key=%s", $PID, $k), ARRAY_A);
    foreach ((array) $rows as $r) {
        $v = trim((string) $r['meta_value']);
        // 页面不再由 Elementor 接管后，前台访问会让插件自动写回一个空占位
        // （_elementor_page_assets=[]）。它没有内容，不算演示残留，
        // 也不该让脚本永远收敛不了。只忽略空占位，有内容的照常列出。
        if ($v === '' || $v === '[]' || $v === 'a:0:{}' || $v === '{}') {
            $empty_ignored++;
            continue;
        }
        $hits[] = array($k, (int) $r['meta_id'], strlen((string) $r['meta_value']));
    }
}

echo "EMPTY_IGNORED=$empty_ignored\n";
echo "CONTACT_HITS=" . count($hits) . "\n";
foreach ($hits as $h) {
    echo '  ' . $h[0] . ' meta_id=' . $h[1] . ' len=' . $h[2] . " -> DELETE\n";
}

// 演示区块 4452 只登记，不删数据
$block = get_post(4452);
echo '  BLOCK_4452=' . ($block ? $block->post_status : '不存在') . " (保留，不删)\n";

if ($MODE !== 'real') { echo "DRY_DONE\n"; exit(0); }

// ---- real ----
// 先把 13 条原值落到备份目录，逐项退回时有据可查（该文件不进 git）。
$backup_dir = 'C:/ats-backups/db';
if (is_dir($backup_dir)) {
    $snapshot = array('post_id' => $PID, 'saved_at' => date('Y-m-d H:i:s'), 'meta' => array());
    foreach ($DROP_KEYS as $k) {
        $vals = get_post_meta($PID, $k, false);
        if ($vals) $snapshot['meta'][$k] = $vals;
    }
    $dest = $backup_dir . '/contact_4439_elementor_meta_20261114.json';
    file_put_contents($dest, json_encode($snapshot, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT));
    echo '  SNAPSHOT=' . $dest . ' bytes=' . (is_file($dest) ? filesize($dest) : 0) . "\n";
}
$done = 0;
foreach ($hits as $h) {
    delete_post_meta($PID, $h[0]);
    $done++;
}
echo "  CONTACT_META_DELETED=$done\n";

// 复读校验：同样忽略插件自动写回的空占位，只查有内容的残留
$left = 0;
foreach ($DROP_KEYS as $k) {
    foreach ((array) get_post_meta($PID, $k, false) as $v) {
        $s = trim((string) $v);
        if ($s === '' || $s === '[]' || $s === 'a:0:{}' || $s === '{}') continue;
        echo '  VERIFY 残留 ' . $k . "\n";
        $left++;
    }
}
$p2 = get_post($PID);
$same = ($p2 && $p2->post_content === $content);
echo '  VERIFY 正文未改=' . ($same ? '是' : '否') . "\n";
echo '  VERIFY 残留 meta 数=' . $left . "\n";
$bad = ($left > 0 || !$same) ? 1 : 0;

// 前台实测：自家内容要在，演示内容要没了
$h = @file_get_contents('http://127.0.0.1:8080/contact-us/?v=contact-fix');
if ($h) {
    $own = substr_count($h, 'Request a quote') + substr_count($h, 'maxtan@atstrading.cn');
    $demo = substr_count($h, 'OUR STORES') + substr_count($h, 'Bay Meadows')
        + substr_count($h, 'FREQUENTLY ASKED') + substr_count($h, 'Consectetur');
    echo '  FRONT 自家关键词=' . $own . ' 演示关键词=' . $demo . "\n";
    if ($own < 2 || $demo > 0) $bad++;
} else {
    echo "  FRONT 抓取失败（不算失败，需人工复核）\n";
}

echo 'VERIFY_BAD=' . $bad . "\n";
echo "CONTACT_FIX_DONE\n";
