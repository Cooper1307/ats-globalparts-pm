<?php
/**
 * 线上只读探针 #4：测线上服务器能否访问阿里云图片源。
 * 只发一次 HEAD/GET 探测，不下载整图、不写库。跑完必删。
 */
header('Content-Type: text/plain; charset=utf-8');

echo "ATS_NET_OK\n";
echo 'ALLOW_URL_FOPEN=' . (ini_get('allow_url_fopen') ? 'yes' : 'no') . "\n";
echo 'CURL_EXT=' . (function_exists('curl_init') ? 'yes' : 'no') . "\n";

$url = 'https://sc04.alicdn.com/kf/S7f2df8adf7584570948dcffe06ffa95bg.png';

// 方式1：WordPress HTTP API（WooCommerce 导入器实际走的就是它）
$t0 = microtime(true);
$r = wp_remote_head($url, array('timeout' => 20, 'redirection' => 3));
$ms = round((microtime(true) - $t0) * 1000);
if (is_wp_error($r)) {
    echo 'WP_HTTP=FAIL|' . $r->get_error_code() . '|' . substr($r->get_error_message(), 0, 120) . '|' . $ms . "ms\n";
} else {
    echo 'WP_HTTP=OK|' . wp_remote_retrieve_response_code($r) . '|len=' . strlen(wp_remote_retrieve_body($r)) . '|' . $ms . "ms\n";
    echo 'CONTENT_TYPE=' . wp_remote_retrieve_header($r, 'content-type') . "\n";
}

// 方式2：curl 直连
if (function_exists('curl_init')) {
    $ch = curl_init($url);
    curl_setopt_array($ch, array(
        CURLOPT_NOBODY => true, CURLOPT_RETURNTRANSFER => true,
        CURLOPT_TIMEOUT => 20, CURLOPT_FOLLOWLOCATION => true,
        CURLOPT_SSL_VERIFYPEER => false,
    ));
    $ok = curl_exec($ch);
    $code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
    $err = curl_error($ch);
    curl_close($ch);
    echo 'CURL=' . ($ok === false ? 'FAIL|' . substr($err, 0, 120) : 'OK|' . $code) . "\n";
}

// 本地 HTTP 出网测试（对照）
$r2 = wp_remote_head('https://www.google.com', array('timeout' => 10));
echo 'OUTBOUND_GOOGLE=' . (is_wp_error($r2) ? 'FAIL|' . $r2->get_error_code() : 'OK|' . wp_remote_retrieve_response_code($r2)) . "\n";

echo "ATS_NET_END\n";
