<?php
require_once __DIR__ . '/wp-config.php';
global $wpdb; header('Content-Type: application/json; charset=utf-8');
$TOKEN = 'ATS_ATTR_20261129_7c3f91e2';
if (($_GET['token'] ?? '') !== $TOKEN) { http_response_code(403); echo json_encode(['error'=>'forbidden']); exit; }
$P=$wpdb->prefix; $out=[];
foreach (['wp_mail_smtp_lite_weekly_failed_email_counter','wp_mail_smtp_email_sending_debug'] as $n) {
 $v=$wpdb->get_var($wpdb->prepare("SELECT option_value FROM {$P}options WHERE option_name=%s",$n));
 $out[$n]=$n==='wp_mail_smtp_email_sending_debug' ? substr($v,0,1800) : $v;
}
$d=maybe_unserialize($wpdb->get_var($wpdb->prepare("SELECT option_value FROM {$P}options WHERE option_name=%s",'wp_mail_smtp_email_sending_debug')));
$p=$d['primary']??[];
$out['primary']=['occurred_at'=>isset($p['occurred_at'])?date('Y-m-d H:i',$p['occurred_at']):null,'status'=>$p['status']??null,'error'=>$p['error_code']??null,'message'=>$p['error_message']??null,'php'=>$p['php_version']??null,'plugin'=>$p['plugin_version']??null];
echo json_encode($out,JSON_UNESCAPED_UNICODE);
@unlink(__FILE__);
