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

/* ---------- D 下载原图（curl_multi 并行一批） ----------
 * 逐张单连接实测慢（单连接 TLS 握手开销大，持续拉还降到 ~9s/张）。改成一批 PAR 张并发：
 * curl_multi 对同一 host 会复用连接，把每批从「N×9秒」压到「≈1次往返」。批间检查时间预算。 */
function dl_batch($batch, $UPLOADS) {
    $out = array();
    $mh = curl_multi_init();
    $jobs = array();
    foreach ($batch as $r) {
        $path = $r[0]; $url = $r[1];
        $target = $UPLOADS . '/' . $path;
        $tdir = dirname($target);
        if (!is_dir($tdir)) { @mkdir($tdir, 0755, true); }
        $fp = @fopen($target . '.part', 'wb');
        if (!$fp) { $out[] = array('path' => $path, 'ok' => false, 'reason' => '建文件失败'); continue; }
        $ch = curl_init($url);
        curl_setopt_array($ch, array(
            CURLOPT_FILE => $fp,
            CURLOPT_FOLLOWLOCATION => true,
            CURLOPT_TIMEOUT => 30,
            CURLOPT_CONNECTTIMEOUT => 12,
            CURLOPT_SSL_VERIFYPEER => false,
            CURLOPT_SSL_VERIFYHOST => 0,
            CURLOPT_NOSIGNAL => 1,
            CURLOPT_USERAGENT => 'Mozilla/5.0 (compatible; ATS-sync)',
        ));
        curl_multi_add_handle($mh, $ch);
        $jobs[(int)$ch] = array('ch' => $ch, 'fp' => $fp, 'path' => $path, 'target' => $target);
    }
    if ($jobs) {
        $active = 0;
        do {
            $status = curl_multi_exec($mh, $active);
            if ($status === -1) { break; }   // CURLM_CALL_MULTI_PERFORM（老版本），再转一圈
            if ($active > 0) { curl_multi_select($mh, 0.2); }
        } while ($active > 0);
        // 读完成消息把每条落账
        while (($info = curl_multi_info_read($mh)) !== false) {
            $h = $info['handle']; $k = (int)$h;
            if (!isset($jobs[$k])) { continue; }
            $j = $jobs[$k];
            $code = curl_getinfo($j['ch'], CURLINFO_HTTP_CODE);
            curl_multi_remove_handle($mh, $j['ch']);
            curl_close($j['ch']);
            fclose($j['fp']);
            unset($jobs[$k]);
            @clearstatcache(true, $j['target'] . '.part');
            $isz = is_file($j['target'] . '.part') ? filesize($j['target'] . '.part') : 0;
            if ($code == 200 && $isz > 1024 && @getimagesize($j['target'] . '.part') !== false) {
                @rename($j['target'] . '.part', $j['target']);
                $out[] = array('path' => $j['path'], 'ok' => true, 'reason' => '');
            } else {
                @unlink($j['target'] . '.part');
                $out[] = array('path' => $j['path'], 'ok' => false, 'reason' => 'http=' . $code . '|bytes=' . $isz);
            }
        }
        // 时间到点强杀仍未完成的：记失败（下一轮按路径重试，不算丢）
        foreach ($jobs as $j) {
            curl_multi_remove_handle($mh, $j['ch']);
            curl_close($j['ch']);
            fclose($j['fp']);
            @unlink($j['target'] . '.part');
            $out[] = array('path' => $j['path'], 'ok' => false, 'reason' => 'timeout');
        }
    }
    curl_multi_close($mh);
    return $out;
}
function curl_multi_errno_count($mh) { return true; } // 兼容占位：完成靠 info_read 判定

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
    // fail 条目存的是「路径|原因」，去重要按路径算，否则重跑一轮就多记一条
    $failset = array(); foreach ($fail as $x) { $bp = strpos($x, '|'); $failset[$bp === false ? $x : substr($x, 0, $bp)] = 1; }
    $donerset = array(); foreach ($done as $x) { $donerset[$x] = 1; }

    // 队列 = 未成功且未失败；其中磁盘上已是真图的（上一轮物理下好但没记账）先记成功，重启秒跳
    $queue = array(); $preexist = 0;
    foreach ($rows as $r) {
        $p = $r[0];
        if (isset($donerset[$p]) || isset($failset[$p])) { continue; }
        $target = $UPLOADS . '/' . $p;
        if (is_file($target) && @getimagesize($target) !== false) {
            $done[] = $p; $donerset[$p] = 1; $preexist++;
        } else {
            $queue[] = $r;
        }
    }
    echo '作业 ' . count($rows) . " 条，已记账 " . count($done) . "，已失败 " . count($fail) . "，本轮磁盘已有 {$preexist}\n";
    echo '待下载 ' . count($queue) . " 条\n";

    $PAR = (int)(getenv('ATS_IMG_PAR') ?: 15);
    if ($PAR < 1) { $PAR = 15; } if ($PAR > 30) { $PAR = 30; }
    $t0 = microtime(true); $ok = 0; $newfail = 0; $li = 0; $total = count($queue); $batches = 0;
    while ($li < $total) {
        $batch = array_slice($queue, $li, $PAR);
        $li += count($batch); $batches++;
        $res = dl_batch($batch, $UPLOADS);
        foreach ($res as $item) {
            if ($item['ok']) { $done[] = $item['path']; $donerset[$item['path']] = 1; $ok++; }
            else { $fail[] = $item['path'] . '|' . $item['reason']; $failset[$item['path']] = 1; $newfail++; }
        }
        save_state($dir, $id, array('done' => $done, 'fail' => $fail));
        if (!$cli && (microtime(true) - $t0 > 55)) { break; }
    }
    save_state($dir, $id, array('done' => $done, 'fail' => $fail));

    $finished = (count($done) + count($fail)) >= count($rows);
    $el = max(microtime(true) - $t0, 1);
    echo "本轮：并行 {$PAR}/批，批数 {$batches}，下载 {$ok}，失败 {$newfail}，用时 " . round($el) . " 秒（约 " . round($ok / $el, 1) . " 张/秒）\n";
    echo '进度：' . (count($done) + count($fail)) . ' / ' . count($rows) . "\n";
    if ($finished) {
        echo "下载全部结束。下一步重建缩略图：" . page_url($id, 'G') . "\n";
        if ($fail) { echo "失败清单（前20）：\n  " . implode("\n  ", array_slice($fail, 0, 20)) . "\n"; }
        echo "IMG_D_DONE\n";
    } else {
        echo "继续：" . page_url($id, 'D') . "\n";
    }
    exit;
}

function clearstat_cache($f) {}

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
    $gen = array();
    if (is_file($stf)) {
        foreach (explode("\n", (string)@file_get_contents($stf)) as $ln) {
            $ln = trim(str_replace('\\/', '/', $ln));   // 兼容旧 JSON 版里的 \/ 转义
            if ($ln !== '' && $ln[0] !== '[' && $ln[0] !== '"') { $gen[] = $ln; }
        }
    }
    $genset = array(); foreach ($gen as $x) { $genset[str_replace('\\/', '/', $x)] = 1; }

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
        $gen[] = str_replace('\\/', '/', $path); $genset[str_replace('\\/', '/', $path)] = 1;
        if (count($gen) % 10 === 0) { @file_put_contents($stf, implode("\n", $gen)); }
        if (!$cli && microtime(true) - $t0 > 45) { $hitlimit = true; break; }
    }
    @file_put_contents($stf, implode("\n", $gen));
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
