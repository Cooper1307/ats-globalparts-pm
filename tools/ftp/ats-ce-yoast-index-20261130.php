<?php
/** 一次性：清 Yoast indexables 里 3 件商品的缓存描述（2026-11-30）。备份+复验+自删。 */
require_once __DIR__ . '/wp-config.php';
global $wpdb;
header('Content-Type: application/json; charset=utf-8');
$TOKEN = 'ATS_ATTR_20261129_7c3f91e2';
if (($_GET['token'] ?? '') !== $TOKEN) { http_response_code(403); echo json_encode(['error'=>'forbidden']); exit; }
$P=$wpdb->prefix;
$fix = array(
 32203 => 'Factory supply all terrain crawler spider crane. Photos and specifications available on request from ATS INTERNATIONAL TRADING.',
 32231 => '400kg capacity 4 suckers electric glass vacuum. Photos and specifications available on request from ATS INTERNATIONAL TRADING.',
 32259 => 'Eternalwin 400kg capacity 4 suckers electric glass vacuum. Photos and specifications available on request from ATS INTERNATIONAL TRADING.',
);
$errors=array(); $done=array();
$bak="{$P}bak_yoast_index_20261130";
$wpdb->query("DROP TABLE IF EXISTS `$bak`");
$wpdb->query("CREATE TABLE `$bak` AS SELECT object_id,description FROM `{$P}yoast_indexable` WHERE object_id IN (29361,32203,32231,32259)");
foreach ($fix as $pid=>$desc) {
  $wpdb->query($wpdb->prepare("UPDATE {$P}yoast_indexable SET description=%s WHERE object_id=%d",$desc,$pid));
  $got=$wpdb->get_var($wpdb->prepare("SELECT description FROM {$P}yoast_indexable WHERE object_id=%d",$pid));
  if ($got!==$desc) $errors[]="indexable $pid"; else $done[]="indexable $pid cleaned";
}
$res=(int)$wpdb->get_var("SELECT COUNT(*) FROM {$P}yoast_indexable WHERE object_id IN (29361,32203,32231,32259) AND LOWER(description) LIKE '%ce certified%'");
$result=array('done'=>$done,'errors'=>$errors,'residual'=>$res);
if(!$errors && !$res){@unlink(__FILE__);$result['self_deleted']=true;}
echo json_encode($result,JSON_UNESCAPED_UNICODE);
