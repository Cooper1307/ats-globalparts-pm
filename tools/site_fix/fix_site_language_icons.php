<?php
/**
 * 收掉商店页中文界面与顶栏两个空图标（2026-11-14 浏览器实测后）。
 *
 * 根因（只读核实）：站点语言选项 WPLANG='zh_CN'，WooCommerce 整包界面被中文语言包翻译：
 * 商店页 DOM 实测「最低价格」「最高价格」「筛选」「默认产品排序」「加入购物车」24 处、
 * 「购物车」37 处、「首页」面包屑全是中文；widget 标题本身是英文，逐个改标题没用。
 *
 * WordPress 语言决定链（wp-includes/l10n.php）：
 *   前台 determine_locale() 走 get_locale() 读 WPLANG 选项；
 *   后台 determine_locale() 走 get_user_locale() 读用户 locale，为空才回落 get_locale()。
 *   所以 WPLANG 改 en_US 后前台全英文，再给管理员用户 1 设 locale=zh_CN，后台仍中文。
 *
 * 另两处：
 *   - 顶栏两个 infobox 的假地址假电话文字已清空，只剩空图标，整个元素删掉。
 *   - GTranslate 的 detect_browser_language 已为空、default_language=en，
 *     不会自己把页面翻成中文，不动它。
 *
 * 用法：wp eval-file 本脚本 --path=D:\ats-site\public_html --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认，只打印）/ real（写入）
 * 可重复跑：正式跑后再 dry 应为 0 命中。
 * 退回：用改站前备份 db_20261114_0047.sql 还原。
 */
global $wpdb;
$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) { echo "MODE must be dry|real\n"; exit(2); }
echo "MODE=$MODE\n";
$admin_id = 1;
$header_key = 'whb_' . (string) get_option('whb_main_header');
$header = get_option($header_key);

echo "HEADER_KEY=$header_key\n";

$cur_lang = (string) get_option('WPLANG');
$admin_locale = (string) get_user_meta($admin_id, 'locale', true);
$lang_hits = array();
if ($cur_lang !== 'en_US') { $lang_hits[] = array('WPLANG', $cur_lang, 'en_US'); }
if ($admin_locale !== 'zh_CN') { $lang_hits[] = array('user1 locale', $admin_locale, 'zh_CN'); }
echo "LANG_HITS=" . count($lang_hits) . "\n";
foreach ($lang_hits as $h) { echo "  " . $h[0] . " : '" . $h[1] . "' -> '" . $h[2] . "'\n"; }
echo "  NOW site=" . get_locale() . " admin=" . get_user_locale($admin_id) . "\n";
$icon_hits = array();
$row = null;
if (is_array($header) && isset($header['structure']['content'][2]['content'][2]['content'])) {
    $row = $header['structure']['content'][2]['content'][2]['content'];
    foreach ($row as $idx => $el) {
        if (!is_array($el) || !isset($el['type']) || $el['type'] !== 'infobox') { continue; }
        $p = isset($el['params']) ? $el['params'] : array();
        $title = isset($p['title']) ? $p['title'] : '';
        if (is_array($title)) { $title = isset($title['value']) ? $title['value'] : ''; }
        $content = isset($p['content']) ? $p['content'] : '';
        if (is_array($content)) { $content = isset($content['value']) ? $content['value'] : ''; }
        $icon = isset($p['icon_type']) && is_array($p['icon_type']) ? $p['icon_type']['value'] : '';
        if (trim((string) $title) === '' && trim((string) $content) === '' && $icon === 'icon') { $icon_hits[] = (int) $idx; }
    }
}
echo "ICON_HITS=" . count($icon_hits) . "\n";
foreach ($icon_hits as $idx) { echo "  row index {$idx} empty infobox\n"; }

// ---- 3. 指向空菜单的顶栏元素（11-12 清理假语言币种项的遗留）----
// 顶栏次级导航那个元素（元素 id qyxd33agi52wruenrb9t）指向 top-bar-left 菜单，
// 而那个菜单 8 项全是草稿、发布项 0，Woodmart 就输出「Wrong menu selected」。
// 按元素 id 定位最准（menu_id 参数在结构里的写法不稳定）。
$target_id = 'qyxd33agi52wruenrb9t';
$empty_hits = array();
if (is_array($header)) {
    $walk = function (&$n, $path) use (&$walk, &$empty_hits, $target_id) {
        if (!is_array($n)) return;
        if (isset($n['id']) && $n['id'] === $target_id) { $empty_hits[] = $path; }
        foreach ($n as $k => &$c) { if (is_array($c)) $walk($c, $path . '/' . $k); }
    };
    $walk($header, 'header');
}
echo "EMPTYMENU_HITS=" . count($empty_hits) . "\n";
foreach ($empty_hits as $p) { echo "  $p | menu 指向空菜单\n"; }

if ($MODE !== 'real') { echo "DRY_DONE\n"; exit(0); }

if ($lang_hits) {
    if ($cur_lang !== 'en_US') {
        // update_option('WPLANG') 对这个选项不生效，选项表里必须直接改
        $wpdb->update($wpdb->options, array('option_value' => 'en_US'), array('option_name' => 'WPLANG'));
        echo "  LANG site=en_US (db row updated)\n";
    }
    if ($admin_locale !== 'zh_CN') {
        update_user_meta($admin_id, 'locale', 'zh_CN');
        echo "  LANG admin=zh_CN\n";
    }
    wp_cache_delete('WPLANG', 'options');
    wp_cache_delete('alloptions', 'options');
    wp_cache_delete('notoptions', 'options');
}
if ($icon_hits && is_array($row)) {
    $keep = array();
    foreach ($row as $idx => $el) { if (in_array((int) $idx, $icon_hits, true)) { continue; } $keep[] = $el; }
    $header['structure']['content'][2]['content'][2]['content'] = $keep;
    update_option($header_key, $header);
    echo "  ICON removed " . count($icon_hits) . "\n";
}
if ($empty_hits && is_array($header)) {
    // 路径形如 header/structure/content/0/content/2/content/2
    $parts = explode('/', $empty_hits[0]);
    $ki = (int) array_pop($parts);   // 元素在列里的下标
    array_pop($parts);               // content
    $ci = (int) array_pop($parts);   // 列在行里的下标
    array_pop($parts);               // content
    $ri = (int) array_pop($parts);   // 行在 structure 里的下标
    $col = &$header['structure']['content'][$ri]['content'][$ci]['content'];
    echo "  EMPTYMENU target row={$ri} col={$ci} idx={$ki} type="
        . (isset($col[$ki]['type']) ? $col[$ki]['type'] : '?') . "\n";
    array_splice($col, $ki, 1);
    // 同一列里紧邻的 divider 一起去掉，避免留一根孤零零的竖线
    foreach ($col as $ni => $nk) {
        if (isset($nk['type']) && $nk['type'] === 'divider') {
            array_splice($col, $ni, 1);
            echo "  EMPTYMENU removed adjacent divider idx={$ni}\n";
            break;
        }
    }
    unset($col);
    update_option($header_key, $header);
}
echo "SITE_LANG_NOW=" . get_locale() . "\n";
echo "ADMIN_LANG_NOW=" . get_user_locale($admin_id) . "\n";
echo "SITE_LANG_FIX_DONE\n";