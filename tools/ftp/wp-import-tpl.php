<?php
/**
 * 分批导入器（模板）。本地彩排与线上导入共用同一套逻辑。
 *
 * 三个动作，每个都分批跑，靠网址上的 ?more=1 反复访问直到完成：
 *   A 备份：线上现有每张表复制成 ats_bak_20261117_原表名（同库表级复制，
 *          不建新库——共享主机一般不给 PHP 建库权限）
 *   B 导入：读同目录 ats-import-<ID>.sql.gz，按 dump 原样重建全部表（先删后建）
 *   V 验证：报商品数、用户数、站点标题、表数、残留本机网址数
 *   R 退回：把备份表倒回去（出问题时用）
 *
 * 为什么分批：线上单请求最多 120 秒，必须能中断能续。
 * 为什么文件名带随机 ID 又要 ?tok=：删掉这个 php，别人拿到网址也没用。
 * 断点只存在「完整一句结束」的位置，续跑不会从半句开始。
 *
 * 本地彩排：ATS_IMPORT_CLI=1，可另设 ATS_IMPORT_DIR / ATS_IMPORT_ID / ATS_SIM_DB
 */
error_reporting(E_ALL);
ini_set('display_errors', '0');
if (PHP_SAPI !== 'cli') {
    ini_set('display_errors', '0');
    header('Content-Type: text/plain; charset=utf-8');
} else {
    ini_set('display_errors', '1');
}

$cli = (getenv('ATS_IMPORT_CLI') === '1');
$dir = __DIR__;
$id  = '@ID@';

if ($cli) {
    if (getenv('ATS_IMPORT_DIR')) { $dir = getenv('ATS_IMPORT_DIR'); }
    if (getenv('ATS_IMPORT_ID'))  { $id  = getenv('ATS_IMPORT_ID'); }
} else {
    $tok = isset($_GET['tok']) ? $_GET['tok'] : '';
    if (!preg_match('/^[0-9a-f]{6,12}$/', $tok)) { http_response_code(404); echo "Not Found\n"; exit; }
    $self = isset($_SERVER['SCRIPT_NAME']) ? basename($_SERVER['SCRIPT_NAME']) : '';
    if ($self !== 'ats-import-' . $tok . '.php') { http_response_code(404); echo "Not Found\n"; exit; }
    $id = $tok;
    @set_time_limit(100);
}

$BAK = 'ats_bak_20261117_';     // 备份表前缀
$ACT = isset($_GET['act']) ? strtoupper($_GET['act']) : (getenv('ATS_IMPORT_ACT') ?: 'A');
if ($cli) { $ACT = getenv('ATS_IMPORT_ACT') ?: $ACT; }

/* ---------------- 连库 ---------------- */
function read_db_creds($dir) {
    $cands = array($dir . '/wp-config.php', $dir . '/wp-config.php');
    if (getenv('ATS_SIM_DIR')) {
        array_unshift($cands, rtrim(getenv('ATS_SIM_DIR'), '/\\') . '/wp-config.php');
        array_unshift($cands, rtrim(getenv('ATS_SIM_DIR'), '/\\') . '/wp-config.php');
    }
    foreach ($cands as $p) {
        if (!is_file($p)) { continue; }
        $t = @file_get_contents($p);
        if (!$t) { $t = @file_get_contents($p); }
        if (!$t) { continue; }
        $out = array();
        foreach (array('DB_NAME', 'DB_USER', 'DB_PASSWORD', 'DB_HOST') as $k) {
            if (preg_match("/define\s*\(\s*'" . $k . "'\s*,\s*'([^']*)'\s*\)/", $t, $m)) { $out[$k] = $m[1]; }
        }
        if (count($out) === 4) { return $out; }
    }
    return null;
}

$creds = read_db_creds($dir);
if (!$creds) { echo "找不到 wp-config.php，无法连库\n"; exit(1); }
$dbname = $creds['DB_NAME'];
if ($cli && getenv('ATS_SIM_DB')) { $dbname = getenv('ATS_SIM_DB'); }

$dbhost = $creds['DB_HOST']; $port = 3306;
if (preg_match('/^(.*):(\d+)$/', $dbhost, $m)) { $dbhost = $m[1]; $port = (int)$m[2]; }
try {
    $pdo = new PDO('mysql:host=' . $dbhost . ';port=' . $port . ';dbname=' . $dbname . ';charset=utf8mb4',
                   $creds['DB_USER'], $creds['DB_PASSWORD']);
    $pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
    // 导入全程关约束检查（session 级，每个请求都要设一次；dump 里的开关语句是伪注释，已跳过）
    $pdo->exec('SET SESSION sql_mode=""');
    $pdo->exec('SET SESSION foreign_key_checks=0');
    $pdo->exec('SET SESSION unique_checks=0');
    $pdo->exec('SET SESSION wait_timeout=3000');
} catch (Exception $e) {
    echo "连不上数据库（不显示细节）\n"; exit(1);
}

function one_val($pdo, $sql) {
    try { $v = $pdo->query($sql)->fetchColumn(); return $v === false ? null : $v; }
    catch (Exception $e) { return null; }
}

/* ---------------- SQL 文件切句（增量） ---------------- */
/** 从缓冲区取出一条完整语句。跨多次调用记住状态，避免逐行重扫导致的平方级卡死。
 *  （字段里的换行会让一条语句横跨很多行；若每次都从头扫，缓冲区越大越慢。）
 *  $st = array('pos'=>扫描位置, 'q'=>当前引号或null)，调用方持有并在语句间复用。 */
function take_statement_inc(&$buf, &$st) {
    $q = $st['q'];
    $n = strlen($buf);
    $i = $st['pos'];
    while ($i < $n) {
        $c = $buf[$i];
        if ($q !== null) {
            if ($c === '\\') {
                if ($i + 1 >= $n) { $st['pos'] = $i; $st['q'] = $q; return null; } // 转义符在末尾，等新数据
                $i += 2; continue;
            }
            if ($c === $q) { $q = null; $i++; continue; }
            $i++; continue;
        }
        if ($c === "'" || $c === '"' || $c === '`') { $q = $c; $i++; continue; }
        if ($c === '/') {
            if ($i + 1 >= $n) { $st['pos'] = $i; $st['q'] = $q; return null; }
            if ($buf[$i + 1] === '*') {
                $e = strpos($buf, '*/', $i + 2);
                if ($e === false) { $st['pos'] = $i; $st['q'] = $q; return null; }
                $i = $e + 2; continue;
            }
            $i++; continue;
        }
        if ($c === '-') {
            if ($i + 1 >= $n) { $st['pos'] = $i; $st['q'] = $q; return null; }
            if ($buf[$i + 1] === '-' && ($i + 2 >= $n || $buf[$i + 2] === ' ' || $buf[$i + 2] === "\n")) {
                $e = strpos($buf, "\n", $i);
                if ($e === false) { $st['pos'] = $i; $st['q'] = $q; return null; }
                $i = $e + 1; continue;
            }
            $i++; continue;
        }
        if ($c === ';') {
            $stmt = trim(substr($buf, 0, $i + 1));
            $buf = substr($buf, $i + 1);
            $st['pos'] = 0; $st['q'] = null;   // 语句边界，扫描状态归零
            return $stmt;
        }
        $i++;
    }
    $st['pos'] = $i; $st['q'] = $q;
    return null;
}

/** 只看语句开头：连续剥掉行首的注释（-- / # 行、/* *\/ 块），露出真正的命令关键字。
 *  只剥开头，绝不动语句正文，免得 INSERT 字符串里含 -- 或 /* 被误伤。 */
function sql_core($stmt) {
    $s = ltrim($stmt);
    while (true) {
        if (preg_match('/^\/\*.*?\*\//s', $s, $m)) { $s = ltrim(substr($s, strlen($m[0]))); continue; }
        if (preg_match('/^(--[^\n]*|#[^\n]*)\n/s', $s, $m)) { $s = ltrim(substr($s, strlen($m[0]))); continue; }
        break;
    }
    return trim($s);
}
/** 头部设置/加锁/提速类语句跳过（牵扯权限事务；分批跑本来就要逐句自动生效） */
function skippable($stmt) {
    $s = sql_core($stmt);
    if ($s === '' || $s === ';') { return true; }
    if (strpos($s, '/*M!') === 0) { return true; }               // MariaDB 专属伪注释
    if (preg_match('/^SET\b/i', $s)) { return true; }            // 含 SET NAMES/@OLD/SQL_MODE/TIME_ZONE/检查开关，全冗余或已由我设定
    if (preg_match('/^START\s+TRANSACTION/i', $s)) { return true; }
    if (preg_match('/^COMMIT\b/i', $s)) { return true; }
    if (preg_match('/^LOCK\s+TABLES/i', $s) || preg_match('/^UNLOCK\s+TABLES/i', $s)) { return true; }
    if (preg_match('/^ALTER\s+TABLE.*\bKEYS\b/i', $s)) { return true; }  // ENABLE/DISABLE KEYS 提速项
    return false;
}

/* ---------------- 页面外壳 ---------------- */
function page_url($id, $act) {
    $base = isset($_SERVER['SCRIPT_NAME']) ? $_SERVER['SCRIPT_NAME'] : '';
    return $base . '?tok=' . $id . '&act=' . $act;
}
function next_link($id, $act) {
    echo "\n继续：<a href=\"" . page_url($id, $act) . "\">" . page_url($id, $act) . "</a>\n";
}
function done_block($id) {
    echo "\n全部完成后的收尾菜单：\n";
    echo "  看结果：" . page_url($id, 'V') . "\n";
    echo "  退回原样：" . page_url($id, 'R') . "\n";
}

echo "ATS_IMPORT id=$id act=$ACT\n";

/* ---------------- A 备份线上现表 ---------------- */
if ($ACT === 'A') {
    $stfile = $dir . '/ats-import-' . $id . '.bak';
    $st = is_file($stfile) ? json_decode_state2($stfile) : array('done' => 0, 'map' => array());
    $map = $st['map'];
    $all = array();
    foreach ($pdo->query('SHOW TABLES')->fetchAll(PDO::FETCH_NUM) as $r) { $all[] = $r[0]; }
    // 备份表名最长 64 字符。前缀 17 字符，表名超长的截断加序号，原名记在映射里
    function bak_name($BAK, $t, $i) {
        $max = 64 - strlen($BAK);
        $name = strlen($t) > $max ? substr($t, 0, $max - 4) . '_' . $i : $t;
        return $BAK . preg_replace_safe($name);
    }
    $todo = array_values(array_filter($all, function ($t) use ($BAK) { return strpos($t, $BAK) !== 0; }));
    $done = (int)$st['done'];
    echo "线上现有表 " . count($todo) . " 张，已备份 $done 张\n";

    $t0 = microtime(true);
    for (; $done < count($todo); $done++) {
        $t = $todo[$done];
        $bak = bak_name($BAK, $t, $done);
        $map[$bak] = $t;
        try {
            $pdo->exec('DROP TABLE IF EXISTS `' . $bak . '`');
            $pdo->exec('CREATE TABLE `' . $bak . '` LIKE `' . $t . '`');
            $pdo->exec('INSERT INTO `' . $bak . '` SELECT * FROM `' . $t . '`');
            $n = one_val($pdo, 'SELECT COUNT(*) FROM `' . $bak . '`');
            echo "  备份 {$t} -> {$bak} (" . (int)$n . " 行)\n";
        } catch (Exception $e) {
            echo "  备份失败 {$t}：" . substr($e->getMessage(), 0, 160) . "\n";
            @file_put_contents($stfile, json_encode2(array('done' => $done, 'map' => $map)));
            next_link($id, 'A');
            exit;
        }
        if (microtime(true) - $t0 > 40) { break; }
    }
    @file_put_contents($stfile, json_encode2(array('done' => $done, 'map' => $map)));
    if ($done >= count($todo)) {
        echo "备份完成。\n";
        echo "下一步跑导入：" . page_url($id, 'B') . "\n";
        done_block($id);
    } else {
        echo "本批已备份到 $done / " . count($todo) . "，继续：\n";
        next_link($id, 'A');
    }
    exit;
}
function preg_replace_safe($s) { return preg_replace('/[^A-Za-z0-9_]/', '', $s); }
function json_encode2($a) { return json_encode($a); }
function json_decode_state2($f) {
    $a = json_decode(@file_get_contents($f), true);
    if (!is_array($a)) { return array('done' => 0, 'map' => array()); }
    if (!isset($a['done'])) { $a['done'] = 0; }
    if (!isset($a['map']) || !is_array($a['map'])) { $a['map'] = array(); }
    return $a;
}

/* ---------------- V 验证 ---------------- */
if ($ACT === 'V') {
    $prefix = 'wjp_';
    $prod = one_val($pdo, "SELECT COUNT(*) FROM `{$prefix}posts` WHERE post_type='product' AND post_status='publish'");
    $att  = one_val($pdo, "SELECT COUNT(*) FROM `{$prefix}posts` WHERE post_type='attachment'");
    $user = one_val($pdo, "SELECT COUNT(*) FROM `{$prefix}users`");
    $home = one_val($pdo, "SELECT option_value FROM `{$prefix}options` WHERE option_name='home'");
    $name = one_val($pdo, "SELECT option_value FROM `{$prefix}options` WHERE option_name='blogname'");
    $tbls = count($pdo->query('SHOW TABLES')->fetchAll(PDO::FETCH_NUM));
    echo "商品(publish) = " . var_export($prod, true) . "\n";
    echo "附件 = " . var_export($att, true) . "\n";
    echo "用户 = " . var_export($user, true) . "\n";
    echo "站点名 = " . var_export($name, true) . "\n";
    echo "网址 = " . var_export($home, true) . "\n";
    echo "表数 = {$tbls}（含备份表）\n";
    echo "备份表 = " . var_export(one_val($pdo, "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='" . $dbname . "' AND table_name LIKE '" . $BAK . "%'"), true) . " 张\n";
    done_block($id);
    exit;
}

/* ---------------- R 退回 ---------------- */
if ($ACT === 'R') {
    echo "退回：把备份表覆盖回原表名。这是出问题时用的。\n";
    // 表名可能被截断过，原名以 A 阶段存的映射为准，映射没有的才退回前缀截断法
    $stfile = $dir . '/ats-import-' . $id . '.bak';
    $map = array();
    if (is_file($stfile)) { $m = json_decode_state2($stfile); $map = isset($m['map']) ? $m['map'] : array(); }
    $baks = array();
    foreach ($pdo->query("SHOW TABLES LIKE '" . $BAK . "%'")->fetchAll(PDO::FETCH_NUM) as $r) { $baks[] = $r[0]; }
    if (!$baks) { echo "没有备份表，不能退。\n"; exit; }
    echo "找到 " . count($baks) . " 张备份表。\n";
    $t0 = microtime(true);
    $i = 0;
    foreach ($baks as $b) {
        $orig = isset($map[$b]) ? $map[$b] : substr($b, strlen($BAK));
        try {
            $pdo->exec('DROP TABLE IF EXISTS `' . $orig . '`');
            $pdo->exec('RENAME TABLE `' . $b . '` TO `' . $orig . '`');
            echo "  恢复 {$orig}\n";
        } catch (Exception $e) { echo "  恢复失败 {$orig}：" . substr($e->getMessage(), 0, 120) . "\n"; }
        $i++;
        if (microtime(true) - $t0 > 40) {
            echo "本批到 $i / " . count($baks) . "，继续：\n"; next_link($id, 'R'); exit;
        }
    }
    echo "退回完成。\n";
    exit;
}

/* ---------------- B 导入数据包 ---------------- */
if ($ACT === 'B') {
    // 优先读网站根目录之外（../），那里 HTTP 访问不到，导入期间数据包不会被外人下载
    $cands = array(
        $dir . '/../ats-import-' . $id . '.sql.gz',
        $dir . '/ats-import-' . $id . '.sql.gz',
        $dir . '/../ats-import-' . $id . '.sql',
        $dir . '/ats-import-' . $id . '.sql',
    );
    $src = null; $isgz = false;
    foreach ($cands as $c) {
        if (is_file($c)) { $src = $c; $isgz = (substr($c, -3) === '.gz'); break; }
    }
    if (!$src) { echo "找不到数据包\n"; exit(1); }
    echo "数据包位置：" . (strpos($src, '/../') !== false ? '站点目录外（HTTP 不可达）' : '站点目录内') . "\n";

    // 续跑按「已处理语句条数」记，不用 gz 字节偏移（PHP 的 gzseek 跨块不可靠）。
    // 每轮都从头重新读文件、重新切句，把前 $start_at 条（上一轮已跑过的）整条跳过，
    // 从第 $start_at+1 条开始真正执行。文件解压才 15 MB，重读一遍不到 1 秒，比记偏移稳。
    $stfile = $dir . '/ats-import-' . $id . '.state';
    $start_at = 0;
    if (is_file($stfile)) {
        $a = json_decode(@file_get_contents($stfile), true);
        if (is_array($a) && isset($a['stmt'])) { $start_at = (int)$a['stmt']; }
    }
    echo "数据包 " . round(filesize($src) / 1048576, 2) . " MB，上轮已处理 $start_at 条，本轮从第 " . ($start_at + 1) . " 条起执行\n";

    $fh = $isgz ? @gzopen($src, 'rb') : @fopen($src, 'rb');
    if (!$fh) { echo "打不开数据包\n"; exit(1); }

    $buf = ''; $idx = 0; $ran = 0; $t0 = microtime(true);
    $errors = array(); $stop_time = false;
    $st = array('pos' => 0, 'q' => null);   // 切句扫描状态，跨行复用

    while (!$stop_time && !feof($fh)) {
        $line = $isgz ? @gzgets($fh) : fgets($fh);
        if ($line === false) { break; }
        $buf .= $line;
        while (($stmt = take_statement_inc($buf, $st)) !== null) {
            $idx++;
            if ($idx <= $start_at) { continue; }   // 上一轮已执行，整条跳过（含可跳过的）
            if (!skippable($stmt)) {
                try { $pdo->exec($stmt); $ran++; }
                catch (Exception $e) {
                    $errors[] = "第 $idx 条失败：" . substr($e->getMessage(), 0, 200)
                              . " ｜语句开头：" . mb_substr(preg_replace('/\s+/', ' ', sql_core($stmt)), 0, 90);
                    @file_put_contents($stfile, json_encode(array('stmt' => $idx - 1)));
                    break 2;
                }
            }
            @file_put_contents($stfile, json_encode(array('stmt' => $idx)));
            // 到点交还浏览器（线上单请求 120 秒上限，留收尾余量）；CLI 彩排单轮跑完不交还
            if (!$cli && microtime(true) - $t0 > 45) { $stop_time = true; break; }
        }
    }

    // 收尾：文件读完后再把缓冲区里剩下的整句处理掉
    if (!$errors && !$stop_time) {
        while (($stmt = take_statement_inc($buf, $st)) !== null) {
            $idx++;
            if ($idx <= $start_at) { continue; }
            if (!skippable($stmt)) {
                try { $pdo->exec($stmt); $ran++; }
                catch (Exception $e) {
                    $errors[] = "第 $idx 条失败：" . substr($e->getMessage(), 0, 200);
                    @file_put_contents($stfile, json_encode(array('stmt' => $idx - 1)));
                    break;
                }
            }
            @file_put_contents($stfile, json_encode(array('stmt' => $idx)));
        }
    }
    if ($isgz) { @gzclose($fh); } else { @fclose($fh); }

    if ($errors) {
        echo "\n出错了（本轮执行 $ran 条，停在第 $idx 条）：\n  " . implode("\n  ", $errors) . "\n";
        echo "停住别继续。这是真实数据问题，重跑会从这条重试。\n";
        exit;
    }
    // 是否读完：CLI 单轮一定跑到文件尾；浏览器版靠 45 秒交还，未到尾才续跑。
    // 注意不能用"缓冲区为空"判定——dump 结尾有不带分号的注释，永远凑不成整句。
    $at_end = !$stop_time;
    if ($at_end) {
        @unlink($stfile);
        echo "导入完成（本轮执行 $ran 条，全部 $idx 条已处理）。\n";
        echo "下一步验证：" . page_url($id, 'V') . "\n";
        done_block($id);
    } else {
        echo "本轮执行 $ran 条，累计处理到第 $idx 条，未到结尾。\n";
        next_link($id, 'B');
    }
    exit;
}
echo "未知动作 $ACT\n";
