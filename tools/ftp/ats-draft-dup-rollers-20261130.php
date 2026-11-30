<?php
/** 一次性：30501/29071/31173 转草稿（站长 11-30 授权）。备份+复验+自删。 */
require_once __DIR__ . '/wp-config.php';
global $wpdb;
header('Content-Type: application/json; charset=utf-8');
$TOKEN = 'ATS_ATTR_20261129_7c3f91e2';
if (($_GET['token'] ?? '') !== $TOKEN) { http_response_code(403); echo json_encode(['error'=>'forbidden']); exit; }
$P = $wpdb->prefix;
$ids = [30501, 29071, 31173];
$errors = [];
$rows = [];
foreach ($ids as $pid) {
    $st = $wpdb->get_var($wpdb->prepare("SELECT post_status FROM {$P}posts WHERE ID=%d AND post_type='product'", $pid));
    if ($st !== 'publish') { $errors[] = "状态异常(非 publish): $pid => $st"; continue; }
    $rows[] = $pid;
}
if ($errors) { echo json_encode(['step'=>'precheck','errors'=>$errors],JSON_UNESCAPED_UNICODE); exit; }
$bak = "{$P}posts_bak_dup_rollers_20261130";
$wpdb->query("DROP TABLE IF EXISTS `$bak`");
$wpdb->query("CREATE TABLE `$bak` AS SELECT ID,post_status FROM `{$P}posts` WHERE ID IN (30501,29071,31173)");
$done = [];
foreach ($rows as $pid) {
    $wpdb->query($wpdb->prepare("UPDATE {$P}posts SET post_status='draft' WHERE ID=%d", $pid));
    $got = $wpdb->get_var($wpdb->prepare("SELECT post_status FROM {$P}posts WHERE ID=%d", $pid));
    if ($got !== 'draft') { $errors[] = "复验失败: $pid => $got"; }
    $done[] = "$pid -> $got";
}
$live = (int) $wpdb->get_var("SELECT COUNT(*) FROM {$P}posts WHERE post_type='product' AND post_status='publish'");
$result = ['updated'=>$done, 'live_publish_count'=>$live, 'errors'=>$errors];
if (!$errors) { @unlink(__FILE__); $result['self_deleted'] = true; }
echo json_encode($result, JSON_UNESCAPED_UNICODE);
