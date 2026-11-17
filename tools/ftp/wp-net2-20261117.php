<?php
/**
 * 线上只读探针 #4b：短超时测阿里云图片源可达性。跑完必删。
 */
header('Content-Type: text/plain; charset=utf-8');
@set_time_limit(60);
echo "ATS_NET2_OK\n";

$url = 'https://sc04.alicdn.com/kf/S7f2df8adf7584570948dcffe06ffa95bg.png';
$t0 = microtime(true);
$r = wp_remote_head($url, array('timeout' => 12, 'redirection' => 2));
echo 'WP_HEAD=' . (is_wp_error($r) ? 'FAIL|' . $r->get_error_code() . '|' . substr($r->get_error_message(), 0, 100) : 'OK|' . wp_remote_retrieve_response_code($r)) . '|' . round((microtime(true)-$t0)*1000) . "ms\n";

$t0 = microtime(true);
$r2 = wp_remote_get($url, array('timeout' => 12, 'redirection' => 2));
if (is_wp_error($r2)) {
    echo 'WP_GET=FAIL|' . $r2->get_error_code() . '|' . substr($r2->get_error_message(), 0, 100);
} else {
    echo 'WP_GET=OK|' . wp_remote_retrieve_response_code($r2) . '|bytes=' . strlen(wp_remote_retrieve_body($r2)) . '|type=' . wp_remote_retrieve_header($r2, 'content-type');
}
echo '|' . round((microtime(true)-$t0)*1000) . "ms\n";

echo "ATS_NET2_END\n";
