<?php
/**
 * 线上只读探针 #5：测服务器端能否用 curl 直接下载阿里云图片。跑完必删。
 * 只下载一张小图到临时目录，下载后立刻删掉，不留文件。
 */
header('Content-Type: text/plain; charset=utf-8');
@set_time_limit(90);
echo "ATS_DL_OK\n";

$url = 'https://sc04.alicdn.com/kf/S7f2df8adf7584570948dcffe06ffa95bg.png';
$tmp = sys_get_temp_dir() . '/ats-dltest-' . substr(md5($url), 0, 8) . '.png';

$t0 = microtime(true);
$fp = @fopen($tmp, 'wb');
if (!$fp) { echo "TMP_WRITE=FAIL\n"; exit; }
$ch = curl_init($url);
curl_setopt_array($ch, array(
    CURLOPT_FILE => $fp,
    CURLOPT_FOLLOWLOCATION => true,
    CURLOPT_TIMEOUT => 45,
    CURLOPT_CONNECTTIMEOUT => 10,
    CURLOPT_SSL_VERIFYPEER => false,
    CURLOPT_USERAGENT => 'Mozilla/5.0 (compatible; ATS-probe)',
));
$ok = curl_exec($ch);
$code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
$err = curl_error($ch);
$ctype = curl_getinfo($ch, CURLINFO_CONTENT_TYPE);
curl_close($ch);
fclose($fp);
$ms = round((microtime(true)-$t0)*1000);
$size = file_exists($tmp) ? filesize($tmp) : -1;

echo 'CURL_DL=' . ($ok === false ? 'FAIL|' . substr($err,0,100) : 'OK') . '|http=' . $code . '|bytes=' . $size . '|type=' . $ctype . '|' . $ms . "ms\n";

// 检查是不是真图片
if ($size > 0) {
    $info = @getimagesize($tmp);
    echo 'IS_IMAGE=' . ($info ? $info[0] . 'x' . $info[1] . '|' . $info['mime'] : 'NO') . "\n";
    // GD 可用性（缩略图重建需要）
    echo 'GD=' . (function_exists('imagecreatetruecolor') ? 'yes' : 'no') . "\n";
    echo 'IMAGICK=' . (class_exists('Imagick') ? 'yes' : 'no') . "\n";
}
@unlink($tmp);
echo 'CLEANUP=' . (file_exists($tmp) ? 'FAIL' : 'ok') . "\n";
echo "ATS_DL_END\n";
