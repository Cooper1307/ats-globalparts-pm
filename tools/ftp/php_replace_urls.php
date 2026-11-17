<?php
/**
 * 网址替换（序列化安全）。在本地临时库上跑，CLI 执行，不碰线上。
 *
 * 为什么不能直接用 SQL 的 REPLACE：
 *   WordPress 把数组存成 s:12:"..." 这种带长度前缀的格式，前缀写的是字节数。
 *   纯文本替换一让字符串变长变短，前缀就对不上，整条设置读出来是坏的
 *   ——后台会看到一片空白。所以必须先解开(unserialize)、换完再重新打包
 *   (serialize)，长度交给 PHP 自己算。
 *
 *   序列化数组里还常常再套一层序列化字符串（Elementor 尤其爱这么存），
 *   内层的长度前缀同样会被打坏，所以下面是递归处理：遇到字符串先看它
 *   本身是不是序列化数据，是就继续往里剥，剥到纯文本才动手换。
 *
 * 本机库实测（tools/checks/count_local_url_variants.py，121 表全扫）：
 *   明文   http://127.0.0.1:8080      2141 处
 *   转义   http:\/\/127.0.0.1:8080     682 处  <- Elementor 的 JSON 里这么写
 *   两层转义 / localhost:8080            0 处
 *   两种写法都含不带斜杠的 127.0.0.1:8080，所以筛选条件用一个 LIKE 就能全捞。
 *
 * 参数全走环境变量，脚本里不含任何口令：
 *   ATS_DB_HOST ATS_DB_PORT ATS_DB_USER ATS_DB_NAME MYSQL_PWD
 *   ATS_TABLE_PREFIX(默认 wjp_) ATS_OLD_URL ATS_NEW_URL ATS_DRY(=1 只统计不写库)
 */
if (PHP_SAPI !== 'cli') { exit("CLI only\n"); }

$host   = getenv('ATS_DB_HOST') ?: '127.0.0.1';
$port   = (int) (getenv('ATS_DB_PORT') ?: 3306);
$user   = getenv('ATS_DB_USER') ?: '';
$name   = getenv('ATS_DB_NAME') ?: '';
$pwd    = getenv('MYSQL_PWD') ?: '';
$prefix = getenv('ATS_TABLE_PREFIX') ?: 'wjp_';
$old    = getenv('ATS_OLD_URL') ?: 'http://127.0.0.1:8080';
$new    = getenv('ATS_NEW_URL') ?: 'https://atsglobalparts.com';
$dry    = getenv('ATS_DRY') === '1';

if ($user === '' || $name === '') { fwrite(STDERR, "缺少 DB 参数\n"); exit(2); }

// 两种写法都要换：明文 + JSON 里的转义写法
$pairs = array(
    array(str_replace('/', '\\/', $old), str_replace('/', '\\/', $new)),
    array($old, $new),
);

// 筛选用：两种写法都包含这一段，且不含反斜杠，拼进 SQL 不用操心转义
$needle = '127.0.0.1:8080';

define('MAX_DEPTH', 8);

/** 值里有解开后变成"残缺对象"的东西（类定义不在本机）——有就不敢重新打包 */
function has_incomplete($data) {
    if ($data instanceof __PHP_Incomplete_Class) return true;
    if (is_array($data)) { foreach ($data as $v) { if (has_incomplete($v)) return true; } }
    if (is_object($data)) { foreach (get_object_vars($data) as $v) { if (has_incomplete($v)) return true; } }
    return false;
}

/** 结构像序列化数据吗（真正判定交给 unserialize，这里只是省一次调用） */
function looks_serialized($s) {
    if (strlen($s) < 4 || $s[1] !== ':') return false;
    if (!is_type_char($s[0])) return false;
    $t = substr($s, -1);
    return $t === ';' || $t === '}';
}

/** 序列化数据的开头类型字母：数组/对象/字符串/布尔/整数/浮点/null */
function is_type_char($c) {
    foreach (array('a', 'O', 's', 'b', 'i', 'd', 'N') as $t) {
        if ($c === $t) return true;
    }
    return false;
}

/**
 * 处理一个字符串：能剥序列化就往里剥，剥到底才动手换。
 * 返回新值；$hits 累计换掉的处数；$problems 收集不敢自动处理的情况。
 */
function process_string($s, $pairs, $needle, &$hits, &$problems, $depth) {
    if (strpos($s, $needle) === false) return $s;

    // 试着当成序列化数据解开。unserialize 是严格的：尾巴有多余字符就报错，
    // 所以解开成功 = 整串确实是一份序列化数据，重新打包能原样还原。
    if ($depth < MAX_DEPTH && looks_serialized($s)) {
        // 正常解开（不能用 allowed_classes=>false，那会把 WordPress 大量使用的 stdClass
        // 也一并打成残缺，导致真实数据被整体跳过、网址漏改）。
        // 本脚本是独立 CLI、没加载任何插件类，WordPress 里那些自定义类会被 PHP 自动
        // 标成 __PHP_Incomplete_Class，由下面的 has_incomplete 兜住并跳过，同样安全。
        $un = @unserialize($s);
        if ($un !== false || $s === 'b:0;') {
            if (has_incomplete($un)) {
                $problems[] = '含外部类对象，跳过不自动改';
                return $s;
            }
            $h0 = $hits;
            $out = walk_replace($un, $pairs, $needle, $hits, $problems, $depth + 1);
            if ($hits === $h0) return $s;          // 里面其实没命中
            $re = serialize($out);
            // 双保险：重新打包后必须还能解开，且解出来跟改完的内容一模一样
            $check = @unserialize($re);
            if (($check === false && $re !== 'b:0;') || $check != $out) {
                $problems[] = '重新打包后校验不过，跳过不自动改';
                return $s;
            }
            return $re;
        }
    }

    // 到这里就是纯文本（文章正文、纯 URL 选项）：直接换
    foreach ($pairs as $p) {
        $n = substr_count($s, $p[0]);
        if ($n > 0) { $s = str_replace($p[0], $p[1], $s); $hits += $n; }
    }
    return $s;
}

/** 递归走数组/对象，对每个字符串调 process_string */
function walk_replace($data, $pairs, $needle, &$hits, &$problems, $depth) {
    if (is_string($data)) return process_string($data, $pairs, $needle, $hits, $problems, $depth);
    if (is_array($data)) {
        foreach ($data as $k => $v) {
            $data[$k] = walk_replace($v, $pairs, $needle, $hits, $problems, $depth);
        }
        return $data;
    }
    if (is_object($data)) {
        foreach (get_object_vars($data) as $k => $v) {
            $data->$k = walk_replace($v, $pairs, $needle, $hits, $problems, $depth);
        }
        return $data;
    }
    return $data;
}

// 自检脚本用 ATS_LIB_ONLY=1 只加载上面这些函数，不连库（见 tools/checks/test_replace_urls_logic.php）
if (getenv('ATS_LIB_ONLY') === '1') { return; }

$mysqli = @new mysqli($host, $user, $pwd, $name, $port);
if ($mysqli->connect_errno) { fwrite(STDERR, "连不上库: " . $mysqli->connect_error . "\n"); exit(3); }
$mysqli->set_charset('utf8mb4');

$tables = array();
$res = $mysqli->query("SHOW TABLES LIKE '" . $mysqli->real_escape_string($prefix) . "%'");
while ($row = $res->fetch_array()) { $tables[] = $row[0]; }
$res->free();
echo '表数 ' . count($tables) . ($dry ? '   【只看模式：只统计，不写库】' : '') . "\n";

$total_rows = 0; $total_hits = 0; $bad = 0; $bad_list = array(); $done_tables = 0;

foreach ($tables as $tbl) {
    $cols = array();
    $r = $mysqli->query("SHOW COLUMNS FROM `$tbl`");
    if (!$r) { echo "  读不到列 $tbl: " . $mysqli->error . "\n"; continue; }
    while ($c = $r->fetch_assoc()) {
        if (preg_match('/(char|text|blob)/i', $c['Type'])) { $cols[] = $c['Field']; }
    }
    $r->free();
    if (!$cols) continue;

    // 主键列（支持复合主键），用来定位改哪一行。
    // 一律加 __pk0/__pk1 别名：万一主键本身就是字符串列、又跟上面的文本列同名，
    // SELECT 出来两列同名会被合并成一列，行就定位错了。别名隔开没这个麻烦。
    $pk = array(); $pkalias = array(); $pkname = array();
    $r = $mysqli->query("SHOW KEYS FROM `$tbl` WHERE Key_name='PRIMARY'");
    if ($r) {
        $i = 0;
        while (($k = $r->fetch_assoc()) !== null) {
            $pk[]      = '`' . $k['Column_name'] . '`';
            $pkname[]  = '__pk' . $i;
            $pkalias[] = '`' . $k['Column_name'] . '` AS __pk' . $i;
            $i++;
        }
        $r->free();
    }
    if (!$pk) { echo "  跳过（没主键，定位不到行）: $tbl\n"; continue; }

    $cond = array();
    foreach ($cols as $c) { $cond[] = "`$c` LIKE '%" . $mysqli->real_escape_string($needle) . "%'"; }

    $sql = "SELECT " . implode(',', $pkalias) . ',`' . implode('`,`', $cols) . "`"
         . " FROM `$tbl` WHERE " . implode(' OR ', $cond);
    // 用普通缓冲查询：未缓冲的结果集没读完时，同一连接不能再发 UPDATE（Commands out of sync）。
    // 全库命中才 175 行，不用省这点内存。
    $res = $mysqli->query($sql);
    if (!$res) { echo "  查询失败 $tbl: " . $mysqli->error . "\n"; continue; }

    $upd_rows = 0; $tbl_hits = 0;

    while (($row = $res->fetch_assoc()) !== null) {
        $pkvals = array();
        foreach ($pkname as $alias) {
            $pkvals[] = array_key_exists($alias, $row) ? $row[$alias] : null;
            unset($row[$alias]);
        }

        $sets = array(); $row_hits = 0; $problems = array();
        foreach ($row as $col => $val) {
            $h0 = 0; $colproblems = array();
            $newv = process_string((string) $val, $pairs, $needle, $h0, $colproblems, 0);
            if ($colproblems) { $problems = array_merge($problems, $colproblems); continue; }
            if ($h0 > 0 && $newv !== $val) {
                $sets[] = "`$col`='" . $mysqli->real_escape_string($newv) . "'";
                $row_hits += $h0;
            }
        }

        if ($problems) {
            $bad++;
            if (count($bad_list) < 12) {
                $bad_list[] = "$tbl pk=" . json_encode($pkvals) . ' -> ' . $problems[0];
            }
            continue;
        }
        if (!$sets) continue;

        $w = array();
        foreach ($pk as $i => $pkcol) {
            $w[] = "$pkcol='" . $mysqli->real_escape_string((string) $pkvals[$i]) . "'";
        }
        if ($dry) { $upd_rows++; $tbl_hits += $row_hits; continue; }

        if ($mysqli->query("UPDATE `$tbl` SET " . implode(',', $sets) . ' WHERE ' . implode(' AND ', $w))) {
            $upd_rows++; $tbl_hits += $row_hits;
        } else {
            $bad++;
            if (count($bad_list) < 12) {
                $bad_list[] = "写失败 $tbl pk=" . json_encode($pkvals) . ' | ' . $mysqli->error;
            }
        }
    }
    $res->free();

    if ($upd_rows) {
        printf("  %-42s %5d 行  %6d 处\n", $tbl, $upd_rows, $tbl_hits);
        $total_rows += $upd_rows; $total_hits += $tbl_hits; $done_tables++;
    }
}

function show_pk($a) { return json_encode($a, JSON_UNESCAPED_UNICODE | JSON_PARTIAL_OUTPUT); }

echo "----\n";
echo "涉及 $done_tables 张表 / $total_rows 行 / $total_hits 处" . ($dry ? '（只看，未写库）' : '') . "\n";
if ($bad) {
    echo "需要人工看的 $bad 条:\n";
    foreach ($bad_list as $b) { echo "  $b\n"; }
    exit(4);
}
echo $dry ? "REPLACE_DRY_OK\n" : "REPLACE_OK\n";
$mysqli->close();
