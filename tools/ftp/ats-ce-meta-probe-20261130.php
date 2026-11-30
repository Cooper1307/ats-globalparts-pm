<?php
require_once __DIR__ . '/wp-config.php';
global $wpdb;
header('Content-Type: application/json; charset=utf-8');
$TOKEN = 'ATS_ATTR_20261129_7c3f91e2';
if (($_GET['token'] ?? '') !== $TOKEN) { http_response_code(403); echo json_encode(['error'=>'forbidden']); exit; }
$P=$wpdb->prefix; $out=array();
foreach (array(32203,32231,32259) as $pid) {
  $v=$wpdb->get_var($wpdb->prepare("SELECT meta_value FROM {$P}postmeta WHERE post_id=%d AND meta_key='_yoast_wpseo_metadesc'",$pid));
  $out[$pid]=$v ? substr($v,0,120) : '(empty)';
}
echo json_encode($out,JSON_UNESCAPED_UNICODE);
@unlink(__FILE__);
