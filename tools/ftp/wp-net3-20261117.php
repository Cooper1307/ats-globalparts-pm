<?php
/**
 * 线上只读探针 #4c：最底层测出网——DNS + TCP 443 连通性。跑完必删。
 */
header('Content-Type: text/plain; charset=utf-8');
echo "ATS_NET3_OK\n";

$hosts = array('sc04.alicdn.com', 'www.google.com', 'api.wordpress.org');
foreach ($hosts as $h) {
    $t0 = microtime(true);
    $ip = @gethostbyname($h);
    $ms = round((microtime(true)-$t0)*1000);
    echo 'DNS|' . $h . '|' . ($ip === $h ? 'FAIL' : $ip) . '|' . $ms . "ms\n";
}

$t0 = microtime(true);
$fp = @fsockopen('sc04.alicdn.com', 443, $errno, $errstr, 8);
echo 'TCP443|sc04.alicdn.com|' . ($fp ? 'OK' : 'FAIL|' . $errno . '|' . $errstr) . '|' . round((microtime(true)-$t0)*1000) . "ms\n";
if ($fp) fclose($fp);

echo "ATS_NET3_END\n";
