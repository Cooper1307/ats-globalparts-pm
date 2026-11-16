<?php
/**
 * 按《20261112_车型匹配规则草案》给 465 件商品灌「适用车型」属性。
 *
 * 五条规则：按标题关键词匹配；forklift 单独出现不硬塞；一台货可贴多个车种；
 * 没命中的留空并登记；中文词条名改英文、合并重名词条。
 *
 * 实测（2026-11-13）：属性 pa_vehicle-model 只有 6 个词条，5 个中文名 + 1 个重名
 *   electric-pallet-truck-2；465 件商品里只有 3 件挂了属性，前台筛选点车种没结果。
 * 只动商品的属性关联与词条显示名，不动价格、标题、图片、分类、库存、政策页。
 *
 * 用法：wp eval-file 本脚本 --path=D:\ats-site\public_html --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认，只打印）/ real（写入）
 * 可重复跑：词条名已是英文、属性已挂好的商品会跳过，正式跑后再 dry 应为 0 命中。
 * 退回：用改站前备份 D:\ats-site\env\backup\db_20261113_1431.sql 还原；
 *       或按本脚本 dry 输出的清单逐件清掉属性关联。
 */
global $wpdb;

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) {
    echo "MODE must be dry|real\n";
    exit(2);
}

if (!taxonomy_exists('pa_vehicle-model')) {
    echo "属性 pa_vehicle-model 不存在，退出\n";
    exit(3);
}

// 车种 -> 英文显示名 / slug / 标题关键词（不区分大小写）
// forklift 单独出现不算命中，太泛；scissor lift / crane 不属于这五个车种
$RULES = array(
    array('Manual Pallet Truck',     'manual-pallet-truck',
          array('manual pallet', 'hand pallet', 'pallet jack')),
    array('Electric Pallet Truck',   'electric-pallet-truck',
          array('electric pallet', 'powered pallet', 'electric pallet jack')),
    array('Electric Stacker',        'electric-stacker',
          array('stacker')),
    array('Reach Truck',             'reach-truck',
          array('reach truck')),
    array('Counterbalance Forklift', 'counterbalance-forklift',
          array('counterbalance')),
);

// 中文词条名 -> 英文显示名（slug 不动）
$RENAME = array(
    '手动托盘车'   => 'Manual Pallet Truck',
    '电动托盘车'   => 'Electric Pallet Truck',
    '电动堆高车'   => 'Electric Stacker',
    '前移式叉车'   => 'Reach Truck',
    '平衡重叉车'   => 'Counterbalance Forklift',
);

// 重名词条 142（slug electric-pallet-truck-2）并入 77（electric-pallet-truck）
$MERGE_FROM = 142;
$MERGE_TO   = 77;

function ats_vehicle_hits($title, $rules) {
    $t = strtolower((string) $title);
    $slugs = array();
    foreach ($rules as $r) {
        list($name, $slug, $words) = $r;
        foreach ($words as $w) {
            if (strpos($t, strtolower($w)) !== false) {
                // Manual 类要排除 electric，避免 "electric pallet jack" 被误判成手动
                if ($slug === 'manual-pallet-truck' && strpos($t, 'electric') !== false) {
                    continue;
                }
                $slugs[] = $slug;
                break;
            }
        }
    }
    return array_values(array_unique($slugs));
}

echo "MODE=$MODE\n";

// ---- 1. 词条改名与合并 ----
$terms = get_terms(array('taxonomy' => 'pa_vehicle-model', 'hide_empty' => false));
$rename_hits = array();
$merge_hits  = array();
foreach ($terms as $t) {
    if (isset($RENAME[$t->name])) {
        $rename_hits[] = array($t->term_id, $t->name, $RENAME[$t->name]);
    }
}
$from = get_term($MERGE_FROM, 'pa_vehicle-model');
$to   = get_term($MERGE_TO, 'pa_vehicle-model');
if ($from && !is_wp_error($from) && $to && !is_wp_error($to) && $from->slug === 'electric-pallet-truck-2') {
    $merge_hits[] = array($from->term_id, $from->name, $to->term_id, $to->slug);
}
echo "RENAME_HITS=" . count($rename_hits) . "\n";
foreach ($rename_hits as $r) echo "  term {$r[0]} | {$r[1]} -> {$r[2]}\n";
echo "MERGE_HITS=" . count($merge_hits) . "\n";
foreach ($merge_hits as $m) echo "  term {$m[0]} -> {$m[2]} ({$m[3]})\n";

// ---- 2. 商品按标题提取属性 ----
$rows = $wpdb->get_results(
    "SELECT ID, post_title FROM {$wpdb->posts}
     WHERE post_type='product' AND post_status='publish' ORDER BY ID", ARRAY_A);

$slug_to_term = array();
foreach ($terms as $t) {
    if (!is_wp_error($t)) $slug_to_term[$t->slug] = (int) $t->term_id;
}
// 合并后 142 的货要指到 77
if ($merge_hits) $slug_to_term['electric-pallet-truck-2'] = (int) $MERGE_TO;

$apply = array();   // 需要挂属性的商品
$empty = array();   // 没命中的商品
foreach ($rows as $r) {
    $slugs = ats_vehicle_hits($r['post_title'], $RULES);
    if (!$slugs) {
        $empty[] = array($r['ID'], $r['post_title']);
        continue;
    }
    $have = wp_get_object_terms((int) $r['ID'], 'pa_vehicle-model', array('fields' => 'slugs'));
    $have = is_wp_error($have) ? array() : (array) $have;
    $missing = array_values(array_diff($slugs, $have));
    if ($missing) {
        $term_ids = array();
        foreach ($missing as $s) {
            if (isset($slug_to_term[$s])) $term_ids[] = $slug_to_term[$s];
        }
        if ($term_ids) $apply[] = array((int) $r['ID'], $r['post_title'], $slugs, $term_ids);
    }
}

// WooCommerce 里除了挂词条，还要在商品附带信息里登记这个属性，
// 前台筛选器与商品页才会把它当成可筛属性。现有 3 件挂了属性的商品都有这个键。
$meta_need = 0;
foreach ($apply as $a) {
    $attrs = get_post_meta((int) $a[0], '_product_attributes', true);
    if (!is_array($attrs) || !isset($attrs['pa_vehicle-model'])) $meta_need++;
}

echo "PRODUCTS=" . count($rows) . "\n";
echo "APPLY_HITS=" . count($apply) . "\n";
echo "ATTR_META_NEED=" . $meta_need . "\n";
echo "EMPTY_TITLES=" . count($empty) . "\n";
echo "--- 命中抽样（前 12 件）---\n";
foreach (array_slice($apply, 0, 12) as $a) {
    echo "  {$a[0]} | " . implode(',', $a[2]) . " | " . mb_substr($a[1], 0, 52) . "\n";
}
echo "--- 没命中抽样（前 12 件）---\n";
foreach (array_slice($empty, 0, 12) as $e) {
    echo "  {$e[0]} | " . mb_substr($e[1], 0, 62) . "\n";
}

// 没命中的完整清单写进项目里留档，方便人工抽看（只在 real 时写，dry 只打印数量）
if ($MODE === 'real') {
    $out = 'D:/MyData/projects/02_独立站/进度汇报/20261113_车型未匹配清单.txt';
    $buf = "商品ID\t标题\n";
    foreach ($empty as $e) $buf .= $e[0] . "\t" . $e[1] . "\n";
    file_put_contents($out, $buf);
    echo "UNMATCHED_LIST=" . $out . "\n";
}

if ($MODE === 'real') {
    foreach ($rename_hits as $r) {
        wp_update_term((int) $r[0], 'pa_vehicle-model', array('name' => $r[2]));
        echo "  RENAMED {$r[0]} -> {$r[2]}\n";
    }
    foreach ($merge_hits as $m) {
        // 把挂在 142 上的商品改挂 77，再删空词条
        $rels = $wpdb->get_col($wpdb->prepare(
            "SELECT object_id FROM {$wpdb->term_relationships}
             WHERE term_taxonomy_id=(SELECT term_taxonomy_id FROM {$wpdb->term_taxonomy}
                                     WHERE term_id=%d AND taxonomy='pa_vehicle-model' LIMIT 1)",
            $m[0]));
        foreach ($rels as $pid) {
            wp_set_object_terms((int) $pid, array((int) $m[2]), 'pa_vehicle-model', true);
        }
        wp_delete_term((int) $m[0], 'pa_vehicle-model');
        echo "  MERGED {$m[0]} -> {$m[2]}, 转移 " . count($rels) . " 件\n";
    }
    // 词条改名/合并后重取一次映射，避免用旧 ID
    $fresh = get_terms(array('taxonomy' => 'pa_vehicle-model', 'hide_empty' => false));
    $map = array();
    foreach ($fresh as $t) if (!is_wp_error($t)) $map[$t->slug] = (int) $t->term_id;
    $done = 0;
    $meta_done = 0;
    foreach ($apply as $a) {
        $ids = array();
        foreach ($a[2] as $s) if (isset($map[$s])) $ids[] = $map[$s];
        if (!$ids) continue;
        $res = wp_set_object_terms((int) $a[0], $ids, 'pa_vehicle-model', false);
        if (is_wp_error($res)) continue;
        $done++;
        // 补属性登记键，保留商品已有的其它属性不动
        $attrs = get_post_meta((int) $a[0], '_product_attributes', true);
        if (!is_array($attrs)) $attrs = array();
        if (!isset($attrs['pa_vehicle-model'])) {
            $attrs['pa_vehicle-model'] = array(
                'name'         => 'pa_vehicle-model',
                'value'        => '',
                'position'     => count($attrs),
                'is_visible'   => 1,
                'is_variation' => 0,
                'is_taxonomy'  => 1,
            );
            update_post_meta((int) $a[0], '_product_attributes', $attrs);
            $meta_done++;
        }
    }
    echo "APPLIED=$done\n";
    echo "ATTR_META_ADDED=$meta_done\n";
    clean_term_cache(array(), 'pa_vehicle-model', true);
}

echo ($MODE === 'real' ? 'VEHICLE_DONE' : 'DRY_DONE') . "\n";
