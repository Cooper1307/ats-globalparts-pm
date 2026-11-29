<?php
/**
 * 一次性归一脚本（线上库，2026-11-29）：材质 21 件 + 载重 69 件。
 * token 校验；SKU 对齐；写前预检；备份表；逐条复验；通过后自删。
 */
require_once __DIR__ . '/wp-config.php';
global $wpdb;
header('Content-Type: application/json; charset=utf-8');
$TOKEN = 'ATS_ATTR_20261129_7c3f91e2';
if (($_GET['token'] ?? '') !== $TOKEN) { http_response_code(403); echo json_encode(['error'=>'forbidden']); exit; }

$MAT = [
    ['29055','12000002238296','304 stainless steel','304 Stainless Steel'],
    ['31201','BXG-D','304 stainless steel','304 Stainless Steel'],
    ['29117','BS-017','cast iron','Cast Iron'],
    ['32154','1601929712169','cast iron','Cast Iron'],
    ['32175','1601932064855','cast iron','Cast Iron'],
    ['32196','1601940011865','high-strength manganese steel','Manganese Steel'],
    ['32203','1601941108415','high-strength manganese steel','Manganese Steel'],
    ['32210','1601941195613','high-strength manganese steel','Manganese Steel'],
    ['32217','1601941425085','high-strength manganese steel','Manganese Steel'],
    ['29482','1601744279654','High-strength steel','High-strength Steel'],
    ['30028','1601810380778','Nylon','Nylon (PA)'],
    ['30054','1601811210747','Nylon','Nylon (PA)'],
    ['31306','2055141','Plastic.etc','Plastic'],
    ['30132','BLH-50P-B','Polypropylene','Polypropylene (PP)'],
    ['32343','1601985760465','Polypropylene','Polypropylene (PP)'],
    ['29338','1601706477350','stainless 304','304 Stainless Steel'],
    ['30080','TPR-2D-50','Thermoplastic Rubber','Thermoplastic Rubber (TPR)'],
    ['30662','1601855776672','Thermoplastic Rubber','Thermoplastic Rubber (TPR)'],
    ['29579','1601746715105','TPR','Thermoplastic Rubber (TPR)'],
    ['29597','60*80','TPR','Thermoplastic Rubber (TPR)'],
    ['29838','1601800994543','TPR','Thermoplastic Rubber (TPR)']
];
$CAP = [
    ['32182','1601938927488','0.5 T','500 kg'],
    ['32175','1601932064855','1.2t','1.2 T'],
    ['29373','1601737130161','1.5T','1.5 T'],
    ['31930','CDD10R','1000 kg','1 T'],
    ['31951','CDD10R-B','1000 kg','1 T'],
    ['32014','1601925647839','1000 kg','1 T'],
    ['32021','1601926135850','1000 kg','1 T'],
    ['32028','1601926232498','1000 kg','1 T'],
    ['32056','1601926785723','1000 kg','1 T'],
    ['32063','1601926790324','1000 kg','1 T'],
    ['32084','1601927603958','1000 kg','1 T'],
    ['30774','1601867984305','1000kg','1 T'],
    ['30816','1601870700374','1000kg','1 T'],
    ['31117','1601889753283','1000kg','1 T'],
    ['32035','1601926296514','1200 kg','1.2 T'],
    ['30662','1601855776672','120KG','120 kg'],
    ['30167','1601816539047','1500 kg','1.5 T'],
    ['31418','1601909004164','1500 kg','1.5 T'],
    ['31708','1601917771135','1500 kg','1.5 T'],
    ['31757','1601919006566','1500 kg','1.5 T'],
    ['31770','1601919062380','1500 kg','1.5 T'],
    ['31777','1601919118312','1500 kg','1.5 T'],
    ['31784','1601919197098','1500 kg','1.5 T'],
    ['31965','CDD15R','1500 kg','1.5 T'],
    ['31972','CDD15R-B','1500 kg','1.5 T'],
    ['31979','CDD15R-C','1500 kg','1.5 T'],
    ['29541','1601744822887','150kg','150 kg'],
    ['30998','1601884136684','150kg','150 kg'],
    ['29482','1601744279654','2000 kg','2 T'],
    ['29449','1601741394541','2000kg','2 T'],
    ['29737','1601789416353','2000kg','2 T'],
    ['29502','1601744330231','200KG','200 kg'],
    ['29560','1601744862477','200KG','200 kg'],
    ['30977','1601877161298','200KG','200 kg'],
    ['31047','1601887500710','200KG','200 kg'],
    ['31937','1601923045501','200KG','200 kg'],
    ['31625','1601915173689','2500 kg','2.5 T'],
    ['31639','1601915232677','2500 kg','2.5 T'],
    ['29430','1601739991357','2T','2 T'],
    ['31271','A21B4-32261','3.5t','3.5 T'],
    ['31666','234A3-72001','3.5t','3.5 T'],
    ['30452','1601833376279','3000kg','3 T'],
    ['30299','SJY3','300kg','300 kg'],
    ['30795','1601869179092','350kg','350 kg'],
    ['30823','1601871114296','350kg','350 kg'],
    ['30830','1601873250726','350kg','350 kg'],
    ['30837','1601873262003','350kg','350 kg'],
    ['30956','1601875647064','350kg','350 kg'],
    ['31075','1601887668649','350kg','350 kg'],
    ['31833','HPQ15-4HC-A','3T','3 T'],
    ['30725','1601863987592','400kg','400 kg'],
    ['32287','1601952574817','40kg','40 kg'],
    ['30389','SJYZ16','500kg','500 kg'],
    ['30732','Split oil pump Double scissor lift','500kg','500 kg'],
    ['30788','1601869159878','500kg','500 kg'],
    ['30844','1601873423393','500kg','500 kg'],
    ['30879','1601873582329','500kg','500 kg'],
    ['30893','1601873689737','500kg','500 kg'],
    ['30963','1601876791113','500kg','500 kg'],
    ['30991','1601881118155','500kg','500 kg'],
    ['31019','1601886986995','500kg','500 kg'],
    ['31096','1601889146621','500kg','500 kg'],
    ['31103','1601889308460','500kg','500 kg'],
    ['31138','1601890096470','500kg','500 kg'],
    ['31680','1601915961343','500kg','500 kg'],
    ['32224','QYCY0.5-6','500kg','500 kg'],
    ['30746','1601866671446','800kg','800 kg'],
    ['30809','1601869388685','800kg','800 kg'],
    ['31110','1601889690218','800kg','800 kg']
];
$P = $wpdb->prefix;
$errors = [];

// 预检：SKU/旧词对齐
foreach (array_merge($MAT,$CAP) as $r) {
    list($pid,$sku,$old,$new) = $r;
    $found = $wpdb->get_var("SELECT post_id FROM {$P}postmeta WHERE meta_key='_sku' AND meta_value='" . esc_sql($sku) . "' LIMIT 1");
    if ((string)$found !== (string)$pid) { $errors[] = "SKU/PID 不符: $sku => $found != $pid"; continue; }
    $tax = in_array($r, $MAT) ? 'pa_material' : 'pa_capacity';
    $cur = $wpdb->get_var($wpdb->prepare("SELECT t.name FROM {$P}term_relationships tr JOIN {$P}term_taxonomy tt ON tr.term_taxonomy_id=tt.term_taxonomy_id JOIN {$P}terms t ON t.term_id=tt.term_id WHERE tr.object_id=%d AND tt.taxonomy=%s", $pid, $tax));
    if ($cur !== $old) { $errors[] = "旧词不符: $pid $tax $cur != $old"; }
}
if ($errors) { echo json_encode(['step'=>'precheck','errors'=>array_slice($errors,0,20),'total_errors'=>count($errors)],JSON_UNESCAPED_UNICODE); exit; }

// 备份
$ids = [];
foreach (array_merge($MAT,$CAP) as $r) $ids[(int)$r[0]] = 1;
$idlist = implode(',', array_keys($ids));
foreach ([
  ['term_relationships',"object_id IN ($idlist)"],
  ['wc_product_attributes_lookup',"product_id IN ($idlist)"],
  ['term_taxonomy',"taxonomy IN ('pa_capacity','pa_material')"],
  ['terms','term_id=0'],
] as $spec) {
  list($table,$where)=$spec; $bak="{$P}{$table}_bak_20261129_norm";
  $wpdb->query("DROP TABLE IF EXISTS `$bak`");
  $wpdb->query("CREATE TABLE `$bak` AS SELECT * FROM `{$P}{$table}` WHERE 1=0");
  $wpdb->query("INSERT INTO `$bak` SELECT * FROM `{$P}{$table}` WHERE $where");
}

// 建缺失词条（名称精确查找，slug 用小写连字符，保留已有词条 slug）
foreach (["1 T", "1.2 T", "1.5 T", "120 kg", "150 kg", "2 T", "2.5 T", "200 kg", "3 T", "3.5 T", "300 kg", "304 Stainless Steel", "350 kg", "40 kg", "400 kg", "500 kg", "800 kg", "Cast Iron", "High-strength Steel", "Manganese Steel", "Nylon (PA)", "Plastic", "Polypropylene (PP)", "Thermoplastic Rubber (TPR)"] as $name) {
  $tax = in_array($name, ["304 Stainless Steel", "Cast Iron", "High-strength Steel", "Manganese Steel", "Nylon (PA)", "Plastic", "Polypropylene (PP)", "Thermoplastic Rubber (TPR)"]) ? 'pa_material' : 'pa_capacity';
  $info = $wpdb->get_row($wpdb->prepare("SELECT t.term_id,tt.term_taxonomy_id FROM {$P}terms t JOIN {$P}term_taxonomy tt ON t.term_id=tt.term_id WHERE tt.taxonomy=%s AND t.name=%s",$tax,$name));
  if (!$info) {
    $slug = strtolower(str_replace(' ','-',$name));
    $wpdb->insert("{$P}terms",['name'=>$name,'slug'=>$slug,'term_group'=>0]);
    $tid=$wpdb->insert_id;
    $wpdb->insert("{$P}term_taxonomy",['term_id'=>$tid,'taxonomy'=>$tax,'description'=>'','parent'=>0,'count'=>0]);
  }
}

// 先把仅差大小写/空格的旧词显示名改成规范写法（slug 不动）
foreach (["1 T", "1.2 T", "1.5 T", "120 kg", "150 kg", "2 T", "2.5 T", "200 kg", "3 T", "3.5 T", "300 kg", "304 Stainless Steel", "350 kg", "40 kg", "400 kg", "500 kg", "800 kg", "Cast Iron", "High-strength Steel", "Manganese Steel", "Nylon (PA)", "Plastic", "Polypropylene (PP)", "Thermoplastic Rubber (TPR)"] as $name) {
  $key = strtolower(str_replace(' ','',$name));
  $rows=$wpdb->get_results("SELECT term_id,name FROM {$P}terms",ARRAY_A);
  foreach($rows as $row){
    if(strtolower(str_replace(' ','',$row['name']))===$key && $row['name']!==$name){
      $wpdb->query($wpdb->prepare("UPDATE {$P}terms SET name=%s WHERE term_id=%d",$name,$row['term_id']));
    }
  }
}

// 迁移
$done=0;
foreach ([['pa_material',$MAT],['pa_capacity',$CAP]] as $spec) {
  list($tax,$rows)=$spec;
  foreach ($rows as $r) {
    list($pid,$sku,$old,$new)=$r;
    $old_info=$wpdb->get_row($wpdb->prepare("SELECT t.term_id,tt.term_taxonomy_id FROM {$P}terms t JOIN {$P}term_taxonomy tt ON t.term_id=tt.term_id WHERE tt.taxonomy=%s AND LOWER(REPLACE(t.name,' ',''))=%s",$tax,strtolower(str_replace(' ','',$old))));
    $new_info=$wpdb->get_row($wpdb->prepare("SELECT t.term_id,tt.term_taxonomy_id FROM {$P}terms t JOIN {$P}term_taxonomy tt ON t.term_id=tt.term_id WHERE tt.taxonomy=%s AND t.name=%s",$tax,$new));
    if(!$old_info||!$new_info){$errors[]="词条缺失: $pid $old/$new";continue;}
    $otid=(int)$old_info->term_id;$ottid=(int)$old_info->term_taxonomy_id;
    $ntid=(int)$new_info->term_id;$nttid=(int)$new_info->term_taxonomy_id;
    if($ottid===$nttid){$done++;continue;}
    $wpdb->query($wpdb->prepare("DELETE FROM {$P}term_relationships WHERE object_id=%d AND term_taxonomy_id=%d",$pid,$ottid));
    $wpdb->query($wpdb->prepare("INSERT IGNORE INTO {$P}term_relationships (object_id,term_taxonomy_id,term_order) VALUES (%d,%d,0)",$pid,$nttid));
    $wpdb->query($wpdb->prepare("UPDATE {$P}wc_product_attributes_lookup SET term_id=%d WHERE product_id=%d AND taxonomy=%s AND term_id=%d",$ntid,$pid,$tax,$otid));
    $wpdb->query($wpdb->prepare("UPDATE {$P}term_taxonomy SET count=count-1 WHERE term_taxonomy_id=%d",$ottid));
    $wpdb->query($wpdb->prepare("UPDATE {$P}term_taxonomy SET count=count+1 WHERE term_taxonomy_id=%d",$nttid));
    $got=$wpdb->get_var($wpdb->prepare("SELECT t.name FROM {$P}term_relationships tr JOIN {$P}term_taxonomy tt ON tr.term_taxonomy_id=tt.term_taxonomy_id JOIN {$P}terms t ON t.term_id=tt.term_id WHERE tr.object_id=%d AND tt.taxonomy=%s",$pid,$tax));
    if($got!==$new){$errors[]="复验失败: $pid $tax $got != $new";}
    $done++;
  }
}
$result=['written'=>$done,'errors'=>array_slice($errors,0,20),'total_errors'=>count($errors)];
if(!$errors){@unlink(__FILE__);$result['self_deleted']=true;}
echo json_encode($result,JSON_UNESCAPED_UNICODE);
