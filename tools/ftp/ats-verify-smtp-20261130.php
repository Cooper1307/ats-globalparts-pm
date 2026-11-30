<?php
require_once __DIR__ . '/wp-config.php';
header('Content-Type: application/json; charset=utf-8');
$TOKEN = 'ATS_ATTR_20261129_7c3f91e2';
if (($_GET['token'] ?? '') !== $TOKEN) { http_response_code(403); echo json_encode(['error'=>'forbidden']); exit; }
$o = get_option('wp_mail_smtp');
echo json_encode([
 'from_email'=>$o['mail']['from_email'] ?? '',
 'from_name'=>$o['mail']['from_name'] ?? '',
 'from_name_force'=>!empty($o['mail']['from_name_force']),
 'mailer'=>$o['mail']['mailer'] ?? '',
], JSON_UNESCAPED_UNICODE);
@unlink(__FILE__);
