<?php
/** 一次性：CE 收尾（2026-11-30，站长授权"改 slug + 301"）。
 *  清 4 件短描述 CE、3 件 Yoast 前缀（防线上值不同，按前缀截断法）、改 3 个 slug + 写 _wp_old_slug。
 *  备份+逐项复验+残留复扫+自删。 */
require_once __DIR__ . '/wp-config.php';
global $wpdb;
header('Content-Type: application/json; charset=utf-8');
$TOKEN = 'ATS_ATTR_20261129_7c3f91e2';
if (($_GET['token'] ?? '') !== $TOKEN) { http_response_code(403); echo json_encode(['error'=>'forbidden']); exit; }
$data = json_decode(base64_decode('eyJleGNlcnB0XzI5MzYxIjogIlNlYXRlZCBTY2lzc29yIFJlYWNoIEZvcmtsaWZ0IEN1cnRpcyBBQyBEcml2ZSBOYXJyb3cgQWlzbGUgRWxlY3RyaWMgUmVhY2ggVHJ1Y2sgU3RlZWwsIDQxNTAuIFNwZWNpZmljYXRpb25zIGFuZCBsZWFkIHRpbWUgb24gcmVxdWVzdCIsICJuYW1lXzI5MzYxIjogInNlYXRlZC1zY2lzc29yLXJlYWNoLWZvcmtsaWZ0LWN1cnRpcy0xNDI0MjIiLCAib2xkc2x1Z18yOTM2MSI6ICJzZWF0ZWQtc2Npc3Nvci1yZWFjaC1mb3JrbGlmdC1jdXJ0aXMtYWMtZHJpdmUtbmFycm93LWFpc2xlLWVsZWN0cmljLXJlYWNoLXRydWNrLWNlLWNlcnRpZmllZC1mb3Itd2FyZWhvdXNlLWxvZ2lzdGljcy1zdG9yYWdlIiwgInlvYXN0XzI5MzYxIjogIlNlYXRlZCBzY2lzc29yIHJlYWNoIGZvcmtsaWZ0IGN1cnRpcyBhYyBkcml2ZSBuYXJyb3cgYWlzbGUgZWxlY3RyaWMuIFBob3RvcyBhbmQgc3BlY2lmaWNhdGlvbnMgYXZhaWxhYmxlIG9uIHJlcXVlc3QgZnJvbSBBVFMgSU5URVJOQVRJT05BTCBUUkFESU5HLiIsICJleGNlcnB0XzMyMjAzIjogIkFUUyBGYWN0b3J5IFN1cHBseSBBbGwgVGVycmFpbiBDcmF3bGVyIFNwaWRlciBDcmFuZSBDdXN0b21pemFibGUgSHlkcmF1bGljIEFybSBmb3IgR2xhc3MgSW5zdGFsbGF0aW9uIExpZnRpbmcgaGlnaC1zdHJlbmd0aCBtYW5nYW5lc2Ugc3RlZWwsIDEyMTAwIGtnLiBTcGVjaWZpY2F0aW9ucyBhbmQgbGVhZCB0aW1lIG9uIHJlcXVlc3QiLCAibmFtZV8zMjIwMyI6ICJmYWN0b3J5LXN1cHBseS1hbGwtdGVycmFpbi0xMDg0MTUiLCAib2xkc2x1Z18zMjIwMyI6ICJjZS1jZXJ0aWZpZWQtc3VwcGx5LWFsbC10ZXJyYWluLTEwODQxNSIsICJ5b2FzdF8zMjIwMyI6ICJGYWN0b3J5IHN1cHBseSBhbGwgdGVycmFpbiBjcmF3bGVyIHNwaWRlciBjcmFuZS4gUGhvdG9zIGFuZCBzcGVjaWZpY2F0aW9ucyBhdmFpbGFibGUgb24gcmVxdWVzdCBmcm9tIEFUUyBJTlRFUk5BVElPTkFMIFRSQURJTkcuIiwgImV4Y2VycHRfMzIyMzEiOiAiQVRTIDQwMGtnIENhcGFjaXR5IDQgU3Vja2VycyBFbGVjdHJpYyBHbGFzcyBWYWN1dW0gTGlmdGVyIDVtIE1heCBMaWZ0aW5nIEhlaWdodCAzMDBtbSBQYWQgRGlhbWV0ZXIgMSBZZWFyIEZSUCwgRGlhZ29uYWwgMTI1MCAqIFJpZ2h0IGFuZ2xlIDEwMDAgbW0sIEJhdHRlcnkuIFNwZWNpZmljYXRpb25zIGFuZCBsZWFkIHRpbWUgb24gcmVxdWVzdCIsICJuYW1lXzMyMjMxIjogIjQwMGtnLWNhcGFjaXR5LXN1Y2tlcnMtMjcxODMxIiwgIm9sZHNsdWdfMzIyMzEiOiAiY2UtY2VydGlmaWVkLTQwMGtnLWNhcGFjaXR5LXN1Y2tlcnMtMjcxODMxIiwgInlvYXN0XzMyMjMxIjogIjQwMGtnIGNhcGFjaXR5IDQgc3Vja2VycyBlbGVjdHJpYyBnbGFzcyB2YWN1dW0uIFBob3RvcyBhbmQgc3BlY2lmaWNhdGlvbnMgYXZhaWxhYmxlIG9uIHJlcXVlc3QgZnJvbSBBVFMgSU5URVJOQVRJT05BTCBUUkFESU5HLiIsICJleGNlcnB0XzMyMjU5IjogIkV0ZXJuYWx3aW4gNDAwa2cgQ2FwYWNpdHkgNCBTdWNrZXJzIEVsZWN0cmljIEdsYXNzIFZhY3V1bSBMaWZ0ZXIgNW0gTWF4IExpZnRpbmcgSGVpZ2h0IDhpbiBQYWQgRGlhbWV0ZXIgMSBZZWFyIGdsYXNzLCBFbGVjdHJpYywgNDAwIGtnLiBTcGVjaWZpY2F0aW9ucyBhbmQgbGVhZCB0aW1lIG9uIHJlcXVlc3QiLCAibmFtZV8zMjI1OSI6ICJldGVybmFsd2luLTQwMGtnLWNhcGFjaXR5LTgwMjc5NCIsICJvbGRzbHVnXzMyMjU5IjogImV0ZXJuYWx3aW4tY2UtY2VydGlmaWVkLTQwMGtnLWNhcGFjaXR5LTgwMjc5NCIsICJ5b2FzdF8zMjI1OSI6ICJFdGVybmFsd2luIDQwMGtnIGNhcGFjaXR5IDQgc3Vja2VycyBlbGVjdHJpYyBnbGFzcyB2YWN1dW0uIFBob3RvcyBhbmQgc3BlY2lmaWNhdGlvbnMgYXZhaWxhYmxlIG9uIHJlcXVlc3QgZnJvbSBBVFMgSU5URVJOQVRJT05BTCBUUkFESU5HLiJ9'), true);
$P = $wpdb->prefix;
$ids = array(29361,32203,32231,32259);
$idlist = implode(',', $ids);
$errors=array(); $done=array();
// 备份
foreach (array(array('posts',"ID IN ($idlist)"),
               array('postmeta',"post_id IN ($idlist) AND meta_key IN ('_yoast_wpseo_metadesc','_wp_old_slug')")) as $spec) {
  list($table,$where)=$spec; $bak="{$P}bak_ce_finish_20261130_{$table}";
  $wpdb->query("DROP TABLE IF EXISTS `{$bak}`");
  $wpdb->query("CREATE TABLE `{$bak}` AS SELECT * FROM `{$P}{$table}` WHERE {$where}");
}
// 1) 短描述：用本机最终值
foreach ($ids as $pid) {
  $t=$data['excerpt_'.$pid];
  $wpdb->query($wpdb->prepare("UPDATE {$P}posts SET post_excerpt=%s WHERE ID=%d",$t,$pid));
  $got=$wpdb->get_var($wpdb->prepare("SELECT post_excerpt FROM {$P}posts WHERE ID=%d",$pid));
  if ($got!==$t) $errors[]="excerpt $pid"; else $done[]="excerpt $pid ok";
}
// 2) Yoast 描述：按前缀截断清 CE（3 件）
foreach (array(32203,32231,32259) as $pid) {
  $cur=$wpdb->get_var($wpdb->prepare("SELECT meta_value FROM {$P}postmeta WHERE post_id=%d AND meta_key='_yoast_wpseo_metadesc'",$pid));
  if ($cur===null) { $errors[]="yoast missing $pid"; continue; }
  if (stripos($cur,'ce certified')===false) { $done[]="yoast $pid already clean"; continue; }
  $cleaned=preg_replace('/^[^:]{0,30}?ce certified\s*/i','',$cur,1);
  if ($cleaned===null) $cleaned=$cur;
  $cleaned=ucfirst(trim($cleaned));
  $wpdb->query($wpdb->prepare("UPDATE {$P}postmeta SET meta_value=%s WHERE post_id=%d AND meta_key='_yoast_wpseo_metadesc'",$cleaned,$pid));
  $got=$wpdb->get_var($wpdb->prepare("SELECT meta_value FROM {$P}postmeta WHERE post_id=%d AND meta_key='_yoast_wpseo_metadesc'",$pid));
  if (stripos($got,'ce certified')!==false) $errors[]="yoast $pid still has CE"; else $done[]="yoast $pid cleaned";
}
// 3) slug：改 3 个 + 写 _wp_old_slug
foreach (array(32203,32231,32259) as $pid) {
  $ns=$data['name_'.$pid]; $oldslug=$data['oldslug_'.$pid];
  if (stripos($ns,'ce-certified')!==false) { $errors[]="target slug still has ce $pid"; continue; }
  $wpdb->query($wpdb->prepare("UPDATE {$P}posts SET post_name=%s WHERE ID=%d",$ns,$pid));
  $wpdb->query($wpdb->prepare("DELETE FROM {$P}postmeta WHERE post_id=%d AND meta_key='_wp_old_slug'",$pid));
  $wpdb->query($wpdb->prepare("INSERT INTO {$P}postmeta (post_id,meta_key,meta_value) VALUES (%d,'_wp_old_slug',%s)",$pid,$oldslug));
  $got=$wpdb->get_var($wpdb->prepare("SELECT post_name FROM {$P}posts WHERE ID=%d",$pid));
  $os=$wpdb->get_var($wpdb->prepare("SELECT meta_value FROM {$P}postmeta WHERE post_id=%d AND meta_key='_wp_old_slug'",$pid));
  if ($got!==$ns || $os!==$oldslug) $errors[]="slug $pid"; else $done[]="slug $pid -> $ns (301 ready)";
}
// 4) 残留复扫
$res1=(int)$wpdb->get_var("SELECT COUNT(*) FROM {$P}posts WHERE ID IN ($idlist) AND (LOWER(post_excerpt) LIKE '%ce certified%' OR LOWER(post_name) LIKE '%ce-certified%')");
$res2=(int)$wpdb->get_var("SELECT COUNT(*) FROM {$P}postmeta WHERE post_id IN ($idlist) AND meta_key='_yoast_wpseo_metadesc' AND LOWER(meta_value) LIKE '%ce certified%'");
$result=array('done'=>$done,'errors'=>$errors,'residual'=>array('excerpt_slug'=>$res1,'yoast'=>$res2));
if(!$errors && !$res1 && !$res2){@unlink(__FILE__);$result['self_deleted']=true;}
echo json_encode($result,JSON_UNESCAPED_UNICODE);
