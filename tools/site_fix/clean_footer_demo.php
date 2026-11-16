<?php
/**
 * 清掉页脚里「Home Tools」演示站残留（2026-11-14）。
 *
 * 用户在内置浏览器里圈选的页脚第一列，实测是 HTML Block 1033
 * （cms_block，标题 "Footer 1 column Light"）的 Elementor 数据：
 *   - WoodMart 白色 logo：wood-logo-white-reserve.svg
 *   - Lorem ipsum：Condimentum adipiscing vel neque dis nam parturient...
 *   - 三条假联系：451 Wall Street, UK, London / Phone: (064) 332-1233 / Fax: (099) 453-1357
 * 另有三个空标题小工具：Recent Posts(footer-2)、Our stores(footer-3，菜单64发布项0)、
 * Footer Menu(footer-5，菜单63发布项0)。
 * USEFUL LINKS(footer-4，菜单65有6条真实链接) 必须保留。
 *
 * 改法（只改数据，不动主题源码、不改图标文件、不新增素材）：
 *   1. 把 1033 的 _elementor_data 里那段演示文字换成站点首页已确认的官方信息：
 *      公司名、业务一句话、Wuhan / WhatsApp / Email。不编造新地址电话。
 *   2. 把演示 logo 那条 widget 的链接去掉（图标本身留着，避免链到 # 空锚点）。
 *   3. 三个空小工具从 footer-2/3/5 移到 wp_inactive_widgets，配置全留可放回。
 *
 * 用法：wp eval-file 本脚本 --path=D:\ats-site\public_html --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认，只打印）/ real（写入）
 * 可重复跑：正式跑后再 dry 应为 0 命中。
 * 退回：把 1033 的 _elementor_data 还原成原值（脚本会打印并存进记录文档），
 *       把三个小工具 id 加回对应 footer 栏；或用改站前备份
 *       C:\ats-backups\db\db_20261114_1930.sql 还原。
 */
global $wpdb;

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) { echo "MODE must be dry|real\n"; exit(2); }
echo "MODE=$MODE\n";

$BLOCK_ID = 1033;
$ORIGINAL_ED = get_post_meta($BLOCK_ID, '_elementor_data', true);

// 站点首页里已经确认过的官方信息，不新增任何值
$COMPANY = 'ATS INTERNATIONAL TRADING';
$DESC = 'Replacement parts and handling equipment for forklifts, pallet trucks and warehouse vehicles. Quotes on request.';
$ADDR = 'Wuhan, Hubei, P.R.China';
$PHONE = 'WhatsApp: +86 152 8265 1307';
$EMAIL = 'maxtan@atstrading.cn';

$DEMO = array(
    'Condimentum adipiscing vel neque dis nam parturient orci at scelerisque neque dis nam parturient.',
    '451 Wall Street, UK, London',
    'Phone: (064) 332-1233',
    'Fax: (099) 453-1357',
    'tel: (064) 332-1233',
    'tel:%20(064)%20332-1233',
);

echo "BLOCK_ID=$BLOCK_ID\n";
echo 'ORIGINAL_ED_LEN=' . strlen((string) $ORIGINAL_ED) . "\n";

// 检测演示残留
$demo_hits = array();
foreach ($DEMO as $d) {
    if (strpos((string) $ORIGINAL_ED, $d) !== false) $demo_hits[] = $d;
}
echo 'DEMO_TEXT_HITS=' . count($demo_hits) . "\n";
foreach ($demo_hits as $d) echo '  ' . mb_substr($d, 0, 70) . "\n";

// 生成新的 Elementor 数据：逐处替换，保留 JSON 结构
$new_ed = (string) $ORIGINAL_ED;
$repl = array(
    'Condimentum adipiscing vel neque dis nam parturient orci at scelerisque neque dis nam parturient.' => $DESC,
    '451 Wall Street, UK, London' => $ADDR,
    'Phone: (064) 332-1233' => $PHONE,
    'Fax: (099) 453-1357' => 'Email: ' . $EMAIL,
    'tel: (064) 332-1233' => 'mailto:' . $EMAIL,
    'tel:%20(064)%20332-1233' => 'mailto:' . $EMAIL,
);
$new_ed = strtr($new_ed, $repl);
// 演示 logo 的空链接改指向首页
$new_ed = str_replace('"url":"#"', '"url":"\/"', $new_ed);

$json_ok = 'YES';
$decoded = json_decode($new_ed, true);
if (!is_array($decoded)) $json_ok = 'NO';
echo 'NEW_JSON_VALID=' . $json_ok . "\n";
echo 'NEW_ED_LEN=' . strlen($new_ed) . "\n";

// 三个空小工具
$EMPTY_WIDGETS = array(
    'footer-2' => 'woodmart-recent-posts-15',
    'footer-3' => 'nav_menu-16',
    'footer-5' => 'nav_menu-18',
);
$sw = get_option('sidebars_widgets');
$sw_hits = array();
foreach ($EMPTY_WIDGETS as $sid => $wid) {
    $ids = isset($sw[$sid]) && is_array($sw[$sid]) ? $sw[$sid] : array();
    if (in_array($wid, $ids, true)) $sw_hits[] = array($sid, $wid);
}
echo 'EMPTY_WIDGET_HITS=' . count($sw_hits) . "\n";
foreach ($sw_hits as $h) echo '  ' . $h[0] . ' -> ' . $h[1] . "\n";

// Elementor 的静态 HTML 缓存：只要还存在，前台就会继续显示旧内容
$cache = get_post_meta($BLOCK_ID, '_elementor_element_cache', true);
$cache_hit = ($cache !== '' && $cache !== false && $cache !== null) ? 1 : 0;
echo "ELEMENTOR_CACHE_HITS=$cache_hit\n";

$hits = (count($demo_hits) > 0 ? 1 : 0) + (count($sw_hits) > 0 ? 1 : 0) + $cache_hit;
echo "FOOTER_HITS=$hits\n";

if (getenv('ATS_PRINT_ORIGINAL') === '1') {
    echo "=== ORIGINAL_ELEMENTOR_DATA_BEGIN ===\n" . $ORIGINAL_ED . "\n=== ORIGINAL_ELEMENTOR_DATA_END ===\n";
}

if ($MODE !== 'real') { echo "DRY_DONE\n"; exit(0); }
if ($json_ok !== 'YES') { echo "  新数据不是合法 JSON，停止写入\n"; exit(3); }

// ---- real ----
// 文本已改好但缓存还在的情况：只清缓存
if (!$demo_hits && $cache_hit) {
    delete_post_meta($BLOCK_ID, '_elementor_element_cache');
    echo "  ELEMENTOR_CACHE_CLEARED_ONLY\n";
}
if ($demo_hits) {
    update_post_meta($BLOCK_ID, '_elementor_data', $new_ed);
    // 同时把 post_content 里的旧文本一并换掉，避免编辑器与前台不一致
    $pc = $wpdb->get_var($wpdb->prepare(
        "SELECT post_content FROM {$wpdb->posts} WHERE ID=%d", $BLOCK_ID));
    $pc_new = strtr((string) $pc, $repl);
    $wpdb->update($wpdb->posts, array('post_content' => $pc_new), array('ID' => $BLOCK_ID));
    // 关键：Elementor 会把渲染好的 HTML 缓存在 _elementor_element_cache，
    // 前台优先读它。不清掉的话改了 _elementor_data 也不会生效（11-14 实测踩过）。
    delete_post_meta($BLOCK_ID, '_elementor_element_cache');
    echo "  BLOCK_TEXT_REPLACED + ELEMENTOR_CACHE_CLEARED\n";
}
if ($sw_hits) {
    $sw_new = $sw;
    if (!isset($sw_new['wp_inactive_widgets']) || !is_array($sw_new['wp_inactive_widgets'])) {
        $sw_new['wp_inactive_widgets'] = array();
    }
    foreach ($sw_hits as $h) {
        list($sid, $wid) = $h;
        $sw_new[$sid] = array_values(array_diff($sw_new[$sid], array($wid)));
        $sw_new['wp_inactive_widgets'][] = $wid;
    }
    $sw_new['wp_inactive_widgets'] = array_values(array_unique($sw_new['wp_inactive_widgets']));
    update_option('sidebars_widgets', $sw_new);
    echo "  EMPTY_WIDGETS_MOVED=" . count($sw_hits) . "\n";
}

// 复读校验
$ed2 = get_post_meta($BLOCK_ID, '_elementor_data', true);
$left = 0;
foreach ($DEMO as $d) if (strpos((string) $ed2, $d) !== false) $left++;
echo 'VERIFY_DEMO_LEFT=' . $left . "\n";
echo 'VERIFY_HAS_EMAIL=' . (strpos((string) $ed2, $EMAIL) !== false ? 'YES' : 'NO') . "\n";
echo 'VERIFY_HAS_WUHAN=' . (strpos((string) $ed2, 'Wuhan') !== false ? 'YES' : 'NO') . "\n";
$sw2 = get_option('sidebars_widgets');
foreach (array('footer-2', 'footer-3', 'footer-4', 'footer-5') as $sid) {
    echo '  VERIFY ' . $sid . ' = ' . implode(',', (array) ($sw2[$sid] ?? array())) . "\n";
}
echo "FOOTER_FIX_DONE\n";
