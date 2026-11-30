<?php
/** 一次性：给 Footer USEFUL LINKS 菜单(term 65)加 4 条政策页链接。备份+复验+自删。 */
require_once __DIR__ . '/wp-config.php';
global $wpdb;
header('Content-Type: application/json; charset=utf-8');
$TOKEN = 'ATS_ATTR_20261129_7c3f91e2';
if (($_GET['token'] ?? '') !== $TOKEN) { http_response_code(403); echo json_encode(['error'=>'forbidden']); exit; }
$P = $wpdb->prefix;
$items = array(
  array('Privacy Policy','https://atsglobalparts.com/privacy-policy/',7),
  array('Terms & Conditions','https://atsglobalparts.com/terms-conditions/',8),
  array('Shipping & Delivery','https://atsglobalparts.com/shipping-delivery/',9),
  array('Returns & Warranty','https://atsglobalparts.com/returns-warranty/',10),
);
$errors=array(); $done=array();
// 备份：菜单项 posts 与关系
foreach (array(array('posts',"post_type='nav_menu_item'"),
               array('term_relationships',"term_taxonomy_id=65")) as $spec) {
  list($table,$where)=$spec; $bak="{$P}bak_footerlinks_20261130_{$table}";
  $wpdb->query("DROP TABLE IF EXISTS `$bak`");
  $wpdb->query("CREATE TABLE `$bak` AS SELECT * FROM `{$P}{$table}` WHERE {$where}");
}
foreach ($items as $it) {
  list($title,$url,$order)=$it;
  $exists=(int)$wpdb->get_var($wpdb->prepare("SELECT COUNT(*) FROM {$P}postmeta WHERE meta_key='_menu_item_url' AND meta_value=%s",$url));
  if ($exists) { $done[]="skip existing: $title"; continue; }
  $id=wp_insert_post(array('post_title'=>$title,'post_name'=>sanitize_title($title),
      'post_type'=>'nav_menu_item','post_status'=>'publish','menu_order'=>$order));
  if (is_wp_error($id) || !$id) { $errors[]="insert fail: $title"; continue; }
  $meta=array('_menu_item_type'=>'custom','_menu_item_menu_item_parent'=>'0',
    '_menu_item_object_id'=>(string)$id,'_menu_item_object'=>'custom','_menu_item_target'=>'',
    '_menu_item_classes'=>'a:1:{i:0;s:0:"";}','_menu_item_xfn'=>'','_menu_item_url'=>$url,
    '_menu_item_design'=>'default','_menu_item_image-type'=>'background','_menu_item_style_aside'=>'default');
  foreach($meta as $k=>$v) update_post_meta($id,$k,$v);
  wp_set_object_terms($id, array(65), 'nav_menu', false);   // 按 term_id 挂
  $ok=(int)$wpdb->get_var($wpdb->prepare("SELECT COUNT(*) FROM {$P}term_relationships WHERE object_id=%d AND term_taxonomy_id=65",$id));
  if (!$ok) $errors[]="menu rel fail: $title"; else $done[]="added: $title (id=$id)";
}
$result=array('done'=>$done,'errors'=>$errors);
if(!$errors){@unlink(__FILE__);$result['self_deleted']=true;}
echo json_encode($result,JSON_UNESCAPED_UNICODE);
