<?php
/**
 * 按《20261111_类目归类规则_待确认》整理商品分类骨架。
 *
 * 做四件事：
 *  1. 新增英文分类 Electrical & Batteries（草案规则 4，电气电池类错放的根源）
 *  2. 15 个中文分类改英文显示名，slug 一律不动，网址别名不失效
 *  3. 合并同义类「承载轮」(98) 到「承重轮」(85)，统一叫 Load Wheels
 *  4. 纠正外部审校查出、逐条核实的 8 件错放中的 7 件；30571 归类没错，
 *     只是标题把驱动轮与手柄加速器串在一起，按草案「暂不动」单独登记
 *
 * 只改分类显示名、分类关联与一个新增分类；不动价格、标题、图片、库存、
 * 8 处政策条款、政策页状态、收款开关。空分类按草案保留不删。
 *
 * 用法：wp eval-file 本脚本 --path=D:\ats-site\public_html --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认，只打印）/ real（写入）
 * 可重复跑：名字已是英文、分类已对的都跳过，正式跑后再 dry 应为 0 命中。
 * 退回：用改站前备份 D:\ats-site\env\backup\db_20261113_1431.sql 还原。
 */
global $wpdb;

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) {
    echo "MODE must be dry|real\n";
    exit(2);
}

// 中文显示名 -> 英文显示名。用词尽量跟现有页脚菜单一致（Wheels & Castors 等），
// 这样导航、分类页、面包屑三处叫法不会各说各话。
// 注意：分类名里不放 & 字符。WordPress 存分类名时会把 & 转成 &amp; 实体，
// 前台某些位置再转义一次就会显示成字面的「&amp;」。用 and 避开这个坑。
$RENAME = array(
    73 => array('车身',       'Body and Frame Parts'),
    74 => array('轮系',       'Wheels and Castors'),
    75 => array('手柄',       'Handles'),
    81 => array('车架',       'Frame'),
    82 => array('货叉',       'Forks'),
    83 => array('护罩',       'Covers'),
    84 => array('驱动轮',     'Drive Wheels'),
    85 => array('承重轮',     'Load Wheels'),
    86 => array('轮轴',       'Axles'),
    87 => array('手柄总成',   'Handle Assemblies'),
    88 => array('液压泵',     'Hydraulic Pumps'),
    89 => array('密封件包',   'Seal Kits'),
    90 => array('操纵开关',   'Controls and Switches'),
    96 => array('整机设备',   'Complete Machines'),
);
$NEW_CAT = array('name' => 'Electrical and Batteries', 'slug' => 'electrical-batteries');

// 已经写成含 & 的英文名，改成 and 版本（可重复跑，正式跑后再 dry 应为 0）
$AMP_FIX = array(
    73  => 'Body and Frame Parts',
    74  => 'Wheels and Castors',
    90  => 'Controls and Switches',
    166 => 'Electrical and Batteries',
);
$MERGE_FROM = 98;   // 承载轮
$MERGE_TO   = 85;   // 承重轮

// 8 件错放逐条裁定（按草案第四节）。30571 归类没错，不列入。
$RECAT = array(
    29055 => 96,    // 剪叉式升降平台车，整机
    29071 => 74,    // 链轮输送滚筒，轮系
    29103 => 'NEW', // 24V 30Ah 锂电池
    29123 => 'NEW', // 转向电机
    30557 => 'NEW', // 12V 70Ah 铅酸牵引电池
    30865 => 'NEW', // 转向控制器
    30655 => 'NEW', // 液压泵接触器
);
$NOTE_ONLY = array(30571 => '归类正确(驱动轮)，标题串入手柄加速器词，单独修标题，本轮不动');

echo "MODE=$MODE\n";

// ---- 1. 新增分类 ----
$new_term = get_term_by('slug', $NEW_CAT['slug'], 'product_cat');
$add_hits = array();
if (!$new_term) {
    $add_hits[] = $NEW_CAT;
}
echo "ADD_CAT_HITS=" . count($add_hits) . "\n";
foreach ($add_hits as $a) echo "  + {$a['name']} ({$a['slug']})\n";

// ---- 2. 改名 ----
$rename_hits = array();
foreach ($RENAME as $tid => $pair) {
    $t = get_term((int) $tid, 'product_cat');
    if (!$t || is_wp_error($t)) continue;
    if ($t->name === $pair[0]) {
        $rename_hits[] = array((int) $tid, $t->name, $t->slug, $pair[1]);
    }
}
// 98 要被合并删掉，不改名
echo "RENAME_HITS=" . count($rename_hits) . "\n";
foreach ($rename_hits as $r) echo "  {$r[0]} | {$r[1]} -> {$r[3]} | slug 保留 {$r[2]}\n";

// ---- 2b. 已写成含 & 的名字改成 and 版本 ----
$amp_hits = array();
foreach ($AMP_FIX as $tid => $want) {
    $t = get_term((int) $tid, 'product_cat');
    if (!$t || is_wp_error($t)) continue;
    if ($t->name !== $want) {
        $amp_hits[] = array((int) $tid, $t->name, $t->slug, $want);
    }
}
echo "AMP_FIX_HITS=" . count($amp_hits) . "\n";
foreach ($amp_hits as $r) echo "  {$r[0]} | {$r[1]} -> {$r[3]} | slug 保留 {$r[2]}\n";

// ---- 3. 合并同义类 ----
$from = get_term($MERGE_FROM, 'product_cat');
$to   = get_term($MERGE_TO, 'product_cat');
$merge_products = array();
if ($from && !is_wp_error($from) && $to && !is_wp_error($to)) {
    $merge_products = get_posts(array(
        'post_type' => 'product', 'post_status' => 'publish',
        'numberposts' => -1, 'fields' => 'ids',
        'tax_query' => array(array(
            'taxonomy' => 'product_cat', 'field' => 'term_id',
            'terms' => array($MERGE_FROM),
        )),
    ));
}
echo "MERGE_HITS=" . ($from && !is_wp_error($from) ? 1 : 0) . "\n";
echo "MERGE_PRODUCTS=" . count($merge_products) . "\n";
foreach ($merge_products as $pid) echo "  $pid | 承载轮 -> 承重轮\n";

// ---- 4. 八件错放 ----
$recat_hits = array();
foreach ($RECAT as $pid => $target) {
    $cur = wp_get_object_terms((int) $pid, 'product_cat', array('fields' => 'ids'));
    $cur = is_wp_error($cur) ? array() : array_map('intval', (array) $cur);
    if ($target !== 'NEW' && in_array((int) $target, $cur, true) && count($cur) === 1) {
        continue;   // 已归到位
    }
    if ($target === 'NEW' && $new_term && in_array((int) $new_term->term_id, $cur, true)) {
        continue;
    }
    $title = $wpdb->get_var($wpdb->prepare("SELECT post_title FROM {$wpdb->posts} WHERE ID=%d", $pid));
    $recat_hits[] = array((int) $pid, $target, $cur, mb_substr((string) $title, 0, 58));
}
echo "RECAT_HITS=" . count($recat_hits) . "\n";
foreach ($recat_hits as $r) {
    $dest = ($r[1] === 'NEW') ? $NEW_CAT['name'] : (string) $r[1];
    echo "  {$r[0]} | 原分类 " . implode(',', $r[2]) . " -> {$dest} | {$r[3]}\n";
}
echo "NOTE_ONLY=" . count($NOTE_ONLY) . "\n";
foreach ($NOTE_ONLY as $pid => $why) echo "  $pid | $why\n";

if ($MODE === 'real') {
    // 新增分类
    $new_id = 0;
    if ($add_hits) {
        $res = wp_insert_term($NEW_CAT['name'], 'product_cat', array('slug' => $NEW_CAT['slug']));
        if (!is_wp_error($res)) {
            $new_id = (int) $res['term_id'];
            echo "  ADDED cat id=$new_id\n";
        } else {
            echo "  新增分类失败: " . $res->get_error_message() . "\n";
        }
    } elseif ($new_term) {
        $new_id = (int) $new_term->term_id;
    }

    // 改名（slug 不动）
    foreach ($rename_hits as $r) {
        wp_update_term((int) $r[0], 'product_cat', array('name' => $r[3]));
        echo "  RENAMED {$r[0]} -> {$r[3]}\n";
    }
    // 含 & 的名字换成 and，避免前台双重转义显示字面 &amp;
    foreach ($amp_hits as $r) {
        wp_update_term((int) $r[0], 'product_cat', array('name' => $r[3]));
        echo "  AMP_FIXED {$r[0]} -> {$r[3]}\n";
    }

    // 合并：把 98 上的货改挂 85，再删空词条
    if ($from && !is_wp_error($from)) {
        foreach ($merge_products as $pid) {
            wp_set_object_terms((int) $pid, array($MERGE_TO), 'product_cat', false);
        }
        wp_delete_term($MERGE_FROM, 'product_cat');
        echo "  MERGED 98 -> 85, 转移 " . count($merge_products) . " 件\n";
    }

    // 8 件中真正要挪的 7 件
    $done = 0;
    foreach ($recat_hits as $r) {
        $dest = ($r[1] === 'NEW') ? $new_id : (int) $r[1];
        if (!$dest) continue;
        $res = wp_set_object_terms((int) $r[0], array($dest), 'product_cat', false);
        if (!is_wp_error($res)) {
            $done++;
            echo "  RECAT {$r[0]} -> $dest\n";
        }
    }
    echo "RECAT_DONE=$done\n";
    clean_term_cache(array(), 'product_cat', true);
}

echo ($MODE === 'real' ? 'CATEGORY_DONE' : 'DRY_DONE') . "\n";
