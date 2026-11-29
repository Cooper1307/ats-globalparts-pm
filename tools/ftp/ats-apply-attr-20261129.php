<?php
/**
 * 一次性写库脚本：2026-11-29 给 25 件商品补属性（线上库）。
 * 安全措施：
 *  - token 校验，不知道 token 的人访问只是 403
 *  - 只按 SKU 找商品，不按 ID；25 个 SKU 全部存在才动手
 *  - 只写 pa_capacity / pa_material，不碰车型、不碰价格、不碰其它属性
 *  - 写前把涉及商品的 term_relationships / lookup / postmeta 快照到备份表
 *  - 写完逐条复验，输出 JSON
 *  - 复验全过后自动删除自己（unlink）；失败则保留供排查
 * 用法：上传后访问 /wp-content/ats-apply-attr-20261129.php?token=<随机串>
 */
require_once __DIR__ . '/wp-config.php';
global $wpdb;
header('Content-Type: application/json; charset=utf-8');

$TOKEN = 'ATS_ATTR_20261129_7c3f91e2';
if (($_GET['token'] ?? '') !== $TOKEN) { http_response_code(403); echo json_encode(['error' => 'forbidden']); exit; }

// 只写这 25 条，按 SKU 对齐
$PLAN = [
  ['1601738996823','pa_capacity','2 T'],
  ['1601739950285','pa_capacity','300 kg'],
  ['1601744308822','pa_capacity','1 T'],
  ['1601744454361','pa_capacity','500 kg'],
  ['1601813222841','pa_material','Steel'],
  ['SJYZ12','pa_capacity','500 kg'],
  ['SJYZ','pa_capacity','500 kg'],
  ['SJYZ-B','pa_capacity','500 kg'],
  ['SJYM','pa_capacity','500 kg'],
  ['1601875220976','pa_capacity','1 T'],
  ['1601875554060','pa_capacity','1.5 T'],
  ['1601877001483','pa_capacity','1.5 T'],
  ['1601887138452','pa_material','Steel'],
  ['1601887410803','pa_capacity','1 T'],
  ['1601887541345','pa_capacity','1.5 T'],
  ['1601887600790','pa_capacity','1 T'],
  ['1601888092229','pa_capacity','1 T'],
  ['1601889891042','pa_capacity','1 T'],
  ['1601889985792','pa_capacity','1 T'],
  ['1601919603107','pa_capacity','1 T'],
  ['1601920542010','pa_capacity','1.5 T'],
  ['1601921607668','pa_capacity','1.5 T'],
  ['1601705488237','pa_capacity','2 T'],
  ['1601744762544','pa_capacity','300 kg'],
  ['GH4-0.35T','pa_capacity','350 kg'],
];
$P = $wpdb->prefix;
$done = [];
$errors = [];

// 前置：25 个 SKU 全部能找到商品，且商品当前这三个属性全空
$ids = [];
foreach ($PLAN as $row) {
    $needle = $row[0];
    $sku = $wpdb->get_var("SELECT post_id FROM {$P}postmeta WHERE meta_key='_sku' AND meta_value='" . esc_sql($needle) . "' LIMIT 1");
    if (!$sku) { $errors[] = "SKU 不存在: $needle (last_error={$wpdb->last_error})"; continue; }
    $ids[(int)$sku] = true;
}
if ($errors) {
    echo json_encode(['step' => 'precheck', 'errors' => $errors], JSON_UNESCAPED_UNICODE); exit;
}
$idlist = implode(',', array_keys($ids));
$existing = $wpdb->get_var("SELECT COUNT(*) FROM {$P}term_relationships tr
    JOIN {$P}term_taxonomy tt ON tr.term_taxonomy_id=tt.term_taxonomy_id
    WHERE tr.object_id IN ($idlist) AND tt.taxonomy IN ('pa_capacity','pa_material','pa_vehicle-model')");
$existing_lookup = $wpdb->get_var("SELECT COUNT(*) FROM {$P}wc_product_attributes_lookup
    WHERE product_id IN ($idlist) AND taxonomy IN ('pa_capacity','pa_material','pa_vehicle-model')");
if ($existing != '0' || $existing_lookup != '0') {
    echo json_encode(['step' => 'precheck', 'existing_terms' => $existing, 'existing_lookup' => $existing_lookup]);
    exit;
}

// 备份快照
foreach ([
    ['term_relationships', "object_id IN ($idlist)"],
    ['wc_product_attributes_lookup', "product_id IN ($idlist)"],
    ['postmeta', "post_id IN ($idlist) AND meta_key='_product_attributes'"],
] as $spec) {
    list($table, $where) = $spec;
    $bak = "{$P}{$table}_bak_attr_20261129";
    $wpdb->query("DROP TABLE IF EXISTS `$bak`");
    $wpdb->query("CREATE TABLE `$bak` AS SELECT * FROM `{$P}{$table}` WHERE 1=0");
    $wpdb->query("INSERT INTO `$bak` SELECT * FROM `{$P}{$table}` WHERE $where");
}

// 需要的新词条
foreach ([['500 kg','pa_capacity','500-kg'], ['350 kg','pa_capacity','350-kg']] as $term) {
    list($name, $tax, $slug) = $term;
    $tid = $wpdb->get_var($wpdb->prepare(
        "SELECT t.term_id FROM {$P}terms t JOIN {$P}term_taxonomy tt ON t.term_id=tt.term_id
         WHERE tt.taxonomy=%s AND t.name=%s", $tax, $name));
    if (!$tid) {
        $wpdb->insert("{$P}terms", ['name' => $name, 'slug' => $slug, 'term_group' => 0]);
        $tid = $wpdb->insert_id;
        $wpdb->insert("{$P}term_taxonomy", ['term_id' => $tid, 'taxonomy' => $tax, 'description' => '', 'parent' => 0, 'count' => 0]);
    }
}

// 写入并逐条复验
foreach ($PLAN as $row) {
    list($sku, $tax, $name) = $row;
    $pid = (int) $wpdb->get_var("SELECT post_id FROM {$P}postmeta WHERE meta_key='_sku' AND meta_value='{$sku}' LIMIT 1");
    $info = $wpdb->get_row($wpdb->prepare(
        "SELECT t.term_id, tt.term_taxonomy_id FROM {$P}terms t
         JOIN {$P}term_taxonomy tt ON t.term_id=tt.term_id
         WHERE tt.taxonomy=%s AND t.name=%s", $tax, $name));
    if (!$info) { $errors[] = "词条不存在: $name"; continue; }
    $tid = (int)$info->term_id; $ttid = (int)$info->term_taxonomy_id;
    $in_stock = (int) $wpdb->get_var($wpdb->prepare(
        "SELECT CASE WHEN meta_value='instock' THEN 1 ELSE 0 END FROM {$P}postmeta WHERE post_id=%d AND meta_key='_stock_status'", $pid));
    $wpdb->query($wpdb->prepare("INSERT IGNORE INTO {$P}term_relationships (object_id,term_taxonomy_id,term_order) VALUES (%d,%d,0)", $pid, $ttid));
    $wpdb->query($wpdb->prepare("INSERT IGNORE INTO {$P}wc_product_attributes_lookup (product_id,product_or_parent_id,taxonomy,term_id,is_variation_attribute,in_stock) VALUES (%d,%d,%s,%d,0,%d)", $pid, $pid, $tax, $tid, $in_stock));
    $meta = 'a:1:{s:' . strlen($tax) . ':"' . $tax . '";a:6:{s:4:"name";s:' . strlen($tax) . ':"' . $tax . '";s:5:"value";s:0:"";s:8:"position";i:1;s:10:"is_visible";i:1;s:12:"is_variation";i:0;s:11:"is_taxonomy";i:1;}}';
    $wpdb->insert("{$P}postmeta", ['post_id' => $pid, 'meta_key' => '_product_attributes', 'meta_value' => $meta]);
    $wpdb->query($wpdb->prepare("UPDATE {$P}term_taxonomy SET count=count+1 WHERE term_taxonomy_id=%d", $ttid));
    $ok_tr = (int) $wpdb->get_var($wpdb->prepare(
        "SELECT COUNT(*) FROM {$P}term_relationships tr JOIN {$P}term_taxonomy tt ON tr.term_taxonomy_id=tt.term_taxonomy_id WHERE tr.object_id=%d AND tt.taxonomy=%s AND tt.term_id=%d", $pid, $tax, $tid));
    $ok_lk = (int) $wpdb->get_var($wpdb->prepare(
        "SELECT COUNT(*) FROM {$P}wc_product_attributes_lookup WHERE product_id=%d AND taxonomy=%s AND term_id=%d", $pid, $tax, $tid));
    if ($ok_tr !== 1 || $ok_lk !== 1) $errors[] = "复验失败: PID=$pid $tax=$name tr=$ok_tr lk=$ok_lk";
    $done[] = "$pid|$tax|$name";
}
$result = ['written' => count($done), 'errors' => $errors, 'done' => $done];
if (!$errors) {
    @unlink(__FILE__);
    $result['self_deleted'] = true;
}
echo json_encode($result, JSON_UNESCAPED_UNICODE);
