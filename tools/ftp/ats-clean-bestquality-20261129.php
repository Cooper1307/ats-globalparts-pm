<?php
/** 一次性：删 31736/31743 短描述里的 "Best Quality " 前缀。备份+复验+自删。 */
require_once __DIR__ . '/wp-config.php';
global $wpdb;
header('Content-Type: application/json; charset=utf-8');
$TOKEN = 'ATS_ATTR_20261129_7c3f91e2';
if (($_GET['token'] ?? '') !== $TOKEN) { http_response_code(403); echo json_encode(['error'=>'forbidden']); exit; }
$P = $wpdb->prefix;
$ids = [31736,31743];
$errors = [];
$rows = [];
foreach ($ids as $pid) {
    $ex = $wpdb->get_var($wpdb->prepare("SELECT post_excerpt FROM {$P}posts WHERE ID=%d AND post_type='product'", $pid));
    if (!$ex || strpos($ex, 'Best Quality ') !== 0) { $errors[] = "前缀不存在或记录缺失: $pid"; continue; }
    $rows[$pid] = $ex;
}
if ($errors) { echo json_encode(['step'=>'precheck','errors'=>$errors],JSON_UNESCAPED_UNICODE); exit; }
$bak = "{$P}posts_bak_bestquality_20261129";
$wpdb->query("DROP TABLE IF EXISTS `$bak`");
$wpdb->query("CREATE TABLE `$bak` AS SELECT ID,post_excerpt FROM `{$P}posts` WHERE ID IN (31736,31743)");
$done = [];
foreach ($rows as $pid => $old) {
    $new = substr($old, strlen('Best Quality '));
    $wpdb->query($wpdb->prepare("UPDATE {$P}posts SET post_excerpt=%s WHERE ID=%d", $new, $pid));
    $got = $wpdb->get_var($wpdb->prepare("SELECT post_excerpt FROM {$P}posts WHERE ID=%d", $pid));
    if ($got !== $new) { $errors[] = "复验失败: $pid"; }
    $done[] = "$pid: " . substr($new, 0, 45);
}
$result = ['updated'=>$done, 'errors'=>$errors];
if (!$errors) { @unlink(__FILE__); $result['self_deleted'] = true; }
echo json_encode($result, JSON_UNESCAPED_UNICODE);
