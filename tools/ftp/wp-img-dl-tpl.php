<?php
/**
 * 分批图片下载器（模板）。让线上服务器自己从阿里云拉商品原图，重建缩略图。
 *
 * 为什么不用 FTP：本机传图实测 0.12MB/s，11GB 要 27 小时；服务器到阿里云 443 仅 15ms、
 *   单图 curl 约 297ms。所以把图交给线上自己下。
 * 为什么不用 WP 的 wp_remote_get：线上验证过它对外网有 SSL/代理问题会挂；原生 curl 稳。
 * 为什么分批可续：线上单请求最多 120 秒，下完一张还要 GD 重建缩略图，必须能中断续跑。
 *
 * 输入：同目录或上层的 ats-imgjobs-<ID>.csv（两列 db_path,url）
 * 每个 job：若 uploads/db_path 已存在且是真图则跳过；否则 curl 下载过去，
 *           再按 db_path 找附件 ID，调 wp_generate_attachment_metadata 重建各尺寸。
 * 访问要带 ?tok=<ID>，删掉本 php 即失效。
 *
 * 本地自检：ATS_IMG_CLI=1 时不查 token、不连 WP（只验切分与路径逻辑）。
 */
error_reporting(E_ALL);
ini_set('display_errors', '0');
if (PHP_SAPI !== 'cli') { ini_set('display_errors', '0'); header('Content-Type: text/plain; charset=utf-8'); }
else { ini_set('display_errors', '1'); }

$cli = (getenv('ATS_IMG_CLI') === '1');
$dir = __DIR__;
$id  = '@ID@';
if ($cli) {
    if (getenv('ATS_IMG_DIR')) { $dir = getenv('ATS_IMG_DIR'); }
    if (getenv('ATS_IMG_ID'))  { $id  = getenv('ATS_IMG_ID'); }
} else {
    $tok = isset($_GET['tok']) ? $_GET['tok'] : '';
    if (!preg_match('/^[0-9a-f]{6,12}$/', $tok)) { http_response_code(404); echo "Not Found\n"; exit; }
    $self = isset($_SERVER['SCRIPT_NAME']) ? basename($_SERVER['SCRIPT_NAME']) : '';
    if ($self !== 'ats-img-' . $tok . '.php') { http_response_code(404); echo "Not Found\n"; exit; }
    $id = $tok;
    @set_time_limit(100);
}

$ACT = isset($_GET['act']) ? strtoupper($_GET['act']) : (getenv('ATS_IMG_ACT') ?: 'D');
if ($cli) { $ACT = getenv('ATS_IMG_ACT') ?: $ACT; }

// 根目录 = 本脚本所在目录（线上即 public_html）
$ROOT = $dir;
$UPLOADS = $ROOT . '/wp-content/uploads';

function jobs_file($dir, $id) {
    foreach (array($dir . '/../ats-imgjobs-' . $id . '.csv', $dir . '/ats-imgjobs-' . $id . '.csv') as $c) {
        if (is_file($c)) { return $c; }
    }
    return null;
}
function state_path($dir, $id) { return $dir . '/ats-img-' . $id . '.state'; }
function load_state($dir, $id) {
    $f = state_path($dir, $id);
    if (is_file($f)) {
        $a = json_decode(@file_get_contents($f), true);
        if (is_array($a)) { return $a; }
    }
    return array('done' => array(), 'fail' => array());
}
function save_state($dir, $id, $st) { @file_put_contents(state_path($dir, $id), json_encode($st)); }

function page_url($id, $act) {
    $base = isset($_SERVER['SCRIPT_NAME']) ? $_SERVER['SCRIPT_NAME'] : ('ats-img-' . $id . '.php');
    return $base . '?tok=' . $id . '&act=' . $act;
}

echo "ATS_IMG id=$id act=$ACT\n";

/* ---------- D 下载原图 ---------- */
if ($ACT === 'D') {
    $jf = jobs_file($dir, $id);
    if (!$jf) { echo "找不到作业单 ats-imgjobs-$id.csv\n"; exit(1); }
    $rows = array();
    if (($fh = fopen($jf, 'rb')) !== false) {
        $head = fgetcsv($fh);   // 表头 db_path,url
        while (($r = fgetcsv($fh)) !== false && $r !== null) {
            if (count($r) < 2) continue;
            $rows[] = array(str_replace(chr(92), '/', trim($r[0])), trim($r[1]));
        }
        fclose($fh);
    }
    $st = load_state($dir, $id);
    $done = $st['done']; $fail = $st['fail'];
    echo '作业 ' . count($rows) . " 条，已完成 " . count($done) . "，已失败 " . count($fail) . "\n";

    $t0 = microtime(true); $ok = 0; $skipped = 0; $newfail = 0; $i = 0;
    // fail 条目存的是「路径|原因」，去重要按路径算，否则重跑一轮就多记一条
    $failset = array(); foreach ($fail as $x) { $bp = strpos($x, '|'); $failset[$bp === false ? $x : substr($x, 0, $bp)] = 1; }
    $donerset = array(); foreach ($done as $x) { $donerset[$x] = 1; }

    foreach ($rows as $r) {
        $i++;
        $path = $r[0]; $url = $r[1];
        if (isset($donerset[$path]) || isset($failset[$path])) { continue; }

        $target = $UPLOADS . '/' . $path;
        $tdir = dirname($target);
        $isbad = false;

        // 已存在且是真图就跳过（可反复重跑不重复下载）
        if (is_file($target) && @getimagesize($target) !== false) {
            $skipped++; $done[] = $path; $donerset[$path] = 1;
        } else {
            if (!is_dir($tdir)) { @mkdir($tdir, 0755, true); }
            $fp = @fopen($target . '.part', 'wb');
            if (!$fp) { $fail[] = $path . '|建文件失败'; $failset[$path] = 1; $newfail++; }
            else {
                $ch = curl_init($url);
                curl_setopt_array($ch, array(
                    CURLOPT_FILE => $fp,
                    CURLOPT_FOLLOWLOCATION => true,
                    CURLOPT_TIMEOUT => 40,
                    CURLOPT_CONNECTTIMEOUT => 10,
                    CURLOPT_SSL_VERIFYPEER => false,
                    CURLOPT_USERAGENT => 'Mozilla/5.0 (compatible; ATS-sync)',
                ));
                $res = curl_exec($ch);
                $code = curl_getinfo($ch, CURLINFO_HTTP_CODE);
                curl_close($ch);
                fclose($fp);
                clearstat_cache($target . '.part');
                $isz = is_file($target . '.part') ? filesize($target . '.part') : 0;
                if ($res !== false && $code == 200 && $isz > 1024 && @getimagesize($target . '.part') !== false) {
                    @rename($target . '.part', $target);
                    $ok++; $done[] = $path; $donerset[$path] = 1;
                } else {
                    @unlink($target . '.part');
                    $fail[] = $path . '|http=' . $code . '|bytes=' . $isz;
                    $failset[$path] = 1; $newfail++;
                }
            }
        }
        if ($i % 15 === 0 || ($ok + $skipped + $newfail) % 60 === 0) {
            save_state($dir, $id, array('done' => $done, 'fail' => $fail));
        }
        if (!$cli && microtime(true) - $t0 > 50) { break; }
    }
    save_state($dir, $id, array('done' => $done, 'fail' => $fail));

    $finished = (count($done) + count($fail)) >= count($rows);
    echo "本轮：下载 {$ok}，已存在跳过 {$skipped}，失败 {$newfail}\n";
    echo '进度：' . (count($done) + count($fail)) . ' / ' . count($rows) . "\n";
    if ($finished) {
        echo "下载全部结束。下一步重建缩略图：" . ($cli ? page_url($id, 'G') : page_url($id, 'G')) . "\n";
        if ($fail) { echo "失败清单（前20）：\n  " . implode("\n  ", array_slice($fail, 0, 20)) . "\n"; }
        echo "IMG_D_DONE\n";
    } else {
        echo "继续：" . page_url($id, 'D') . "\n";
    }
    exit;
}

function clearstat_cache($f) {}
function clearstat_cache_alias($f) { @clearstatcache(); }

/* ---------- G 重建缩略图（需要 WordPress） ---------- */
if ($ACT === 'G') {
    if (!is_file($ROOT . '/wp-load.php')) { echo "找不到 wp-load.php\n"; exit(1); }
    // 只加载一次 WP；用 $GLOBALS 里的 $wpdb 直接查，避免每轮重新加载
    define('WP_USE_SMILLEX', false);
    require $ROOT . '/wp-load.php';
    require_once ABSPATH . 'wp-admin/includes/image.php';
    require_once ABSPATH . 'wp-admin/includes/media.php';
    global $wpdb;

    // 从库里取 2026/11 全部附件路径（下载来的 + FTP 传来的都算），作业单只喂下载阶段
    $rows = $wpdb->get_col("SELECT pm.meta_value FROM {$wpdb->postmeta} pm"
        . " INNER JOIN {$wpdb->posts} p ON p.ID = pm.post_id"
        . " WHERE pm.meta_key='_wp_attached_file' AND p.post_type='attachment'"
        . " AND pm.meta_value LIKE '2026/11/%'");
    $stf = $dir . '/ats-img-' . $id . '.gen';
    $gen = is_file($stf) ? (array)json_decode(@file_get_contents($stf), true) : array();
    $genset = array(); foreach ($gen as $x) { $genset[$x] = 1; }

    $t0 = microtime(true); $made = 0; $missing = 0; $errn = 0; $hitlimit = false;
    foreach ($rows as $path) {
        if (isset($genset[$path])) { continue; }
        $target = $UPLOADS . '/' . $path;
        if (!is_file($target) || @getimagesize($target) === false) {
            // 图还没到位（FTP 的还没传）：只计数，不记账——补传后再跑一轮 G 就能补上
            $missing++;
            continue;
        }
        $aid = $wpdb->get_var($wpdb->prepare("SELECT post_id FROM {$wpdb->postmeta} WHERE meta_key=%s AND meta_value=%s LIMIT 1", '_wp_attached_file', $path));
        if (!$aid) { $errn++; $gen[] = $path; $genset[$path] = 1; continue; }  // 库里没有对应附件
        $meta = @wp_generate_attachment_metadata((int)$aid, $target);
        if ($meta) { update_post_meta((int)$aid, '_wp_attachment_metadata', $meta); $made++; }
        else { $errn++; }
        $gen[] = $path; $genset[$path] = 1;
        if (count($gen) % 20 === 0) { @file_put_contents($stf, json_encode($gen)); }
        if (!$cli && microtime(true) - $t0 > 45) { $hitlimit = true; break; }
    }
    @file_put_contents($stf, json_encode($gen));
    // 完成 = 这一轮把整张表走完了（没被 45 秒截断）。缺图不算未完成——它们等 FTP 后下轮 G 再补
    $done_all = !$hitlimit;
    echo "本轮：重建 {$made}，图缺失 {$missing}，无附件/失败 {$errn}\n";
    echo '已记账：' . count($gen) . ' / ' . count($rows) . "（缺图未记账，补传后可再跑）\n";
    if ($done_all) {
        echo "缩略图重建这一轮走完。\n";
        echo "收尾（删下载器/作业单/备份表）请交回执行器做，别在这里删。\n";
        echo "IMG_G_DONE\n";
    } else {
        echo "继续：" . page_url($id, 'G') . "\n";
    }
    exit;
}

echo "未知动作 $ACT\n";
