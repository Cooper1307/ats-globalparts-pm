<?php
/** 一次性：把 WP Mail SMTP 的 from_name 改为 ATS INTERNATIONAL TRADING，并强制生效。 */
require_once __DIR__ . '/wp-config.php';
global $wpdb;
header('Content-Type: application/json; charset=utf-8');
$TOKEN = 'ATS_ATTR_20261129_7c3f91e2';
if (($_GET['token'] ?? '') !== $TOKEN) { http_response_code(403); echo json_encode(['error'=>'forbidden']); exit; }
$opt = get_option('wp_mail_smtp');
if (!is_array($opt) || empty($opt['mail']['from_email'])) { echo json_encode(['error'=>'配置结构异常'],JSON_UNESCAPED_UNICODE); exit; }
$old = $opt['mail']['from_name'] ?? '';
if ($old === 'ATS INTERNATIONAL TRADING' && !empty($opt['mail']['from_name_force'])) {
    echo json_encode(['status'=>'already_done','from_name'=>$old],JSON_UNESCAPED_UNICODE); exit;
}
// 备份原值
$bak = "{$wpdb->prefix}options_bak_smtp_name_20261130";
$wpdb->query("DROP TABLE IF EXISTS `$bak`");
$wpdb->query("CREATE TABLE `$bak` AS SELECT option_id,option_name,option_value FROM `{$wpdb->options}` WHERE option_name='wp_mail_smtp'");
$opt['mail']['from_name'] = 'ATS INTERNATIONAL TRADING';
$opt['mail']['from_name_force'] = true;
update_option('wp_mail_smtp', $opt);
$got = get_option('wp_mail_smtp');
$ok = ($got['mail']['from_name'] ?? '') === 'ATS INTERNATIONAL TRADING' && !empty($got['mail']['from_name_force']);
$result = ['old'=>$old, 'new'=>$got['mail']['from_name'], 'force'=>!empty($got['mail']['from_name_force']), 'ok'=>$ok, 'errors'=>[]];
if ($ok) { @unlink(__FILE__); $result['self_deleted'] = true; }
echo json_encode($result, JSON_UNESCAPED_UNICODE);
