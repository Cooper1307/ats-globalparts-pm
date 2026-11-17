<?php
/**
 * 替换逻辑离线自检：不连库，只验「序列化长度会不会被改坏」。
 * 运行：ATS_LIB_ONLY=1 由脚本自己处理，见文件末尾。
 *
 * 关注点：换完网址后字符串长度变了，序列化前缀 s:N:" 里的 N 必须跟着变，
 * 否则 WordPress 读出来是坏数据。所以每个用例都要「改完还能解开、且内容对」。
 */
putenv('ATS_LIB_ONLY=1');
// 参数校验在 lib-only 开关前面，先喂两个假值让它走过去（不连库，假值无影响）
putenv('ATS_DB_USER=x'); putenv('ATS_DB_NAME=x');
require __DIR__ . '/../ftp/php_replace_urls.php';

$OLD = 'http://127.0.0.1:8080';
$NEW = 'https://atsglobalparts.com';
$pairs = array(
    array(str_replace('/', '\\/', $OLD), str_replace('/', '\\/', $NEW)),
    array($OLD, $NEW),
);
$needle = '127.0.0.1:8080';

$pass = 0; $fail = 0;

function check($name, $cond, $extra = '') {
    global $pass, $fail;
    if ($cond) { $pass++; echo "  ok   $name\n"; }
    else       { $fail++; echo "  FAIL $name $extra\n"; }
}

function run($val, $pairs, $needle) {
    $hits = 0; $problems = array();
    $out = process_string($val, $pairs, $needle, $hits, $problems, 0);
    return array($out, $hits, $problems);
}

echo "1) 纯文本 URL\n";
list($o, $h, $p) = run('访问 ' . $OLD . '/shop 看看', $pairs, $needle);
check('替换正确', $o === '访问 ' . $NEW . '/shop 看看', "|$o|");
check('计 1 处', $h === 1);
check('无异常', empty($p));

echo "2) 序列化数组（长度前缀必须自动修正）\n";
$cfg = array('url' => $OLD, 'cdn' => $OLD . '/wp-content/uploads', 'n' => 5);
$in = serialize($cfg);
list($o, $h, $p) = run($in, $pairs, $needle);
$back = @unserialize($o);
check('能解开', $back !== false, $o);
check('两个值都换了', $back['url'] === $NEW && $back['cdn'] === $NEW . '/wp-content/uploads');
check('数字没动', $back['n'] === 5);
check('计 2 处', $h === 2, "h=$h");
check('无异常', empty($p));

echo "3) 序列化套序列化（Elementor 常见存法）\n";
$inner = serialize(array('link' => $OLD . '/p/1'));
$outer = serialize(array('data' => $inner, 'title' => $OLD));
list($o, $h, $p) = run($outer, $pairs, $needle);
$back = @unserialize($o);
check('外层能解开', $back !== false, $o);
$bin = isset($back['data']) ? @unserialize($back['data']) : false;
check('内层也能解开', $bin !== false, isset($back['data']) ? $back['data'] : 'no data');
check('内层换了', is_array($bin) && $bin['link'] === $NEW . '/p/1');
check('外层换了', isset($back['title']) && $back['title'] === $NEW);
check('无异常', empty($p), json_encode($p));

echo "4) JSON 转义写法（http:\\/\\/127...）\n";
$json = '{"url":"' . str_replace('/', '\\/', $OLD) . '/a","img":"' . str_replace('/', '\\/', $OLD) . '/b.png"}';
list($o, $h, $p) = run($json, $pairs, $needle);
check('转义形态换了', strpos($o, str_replace('/', '\\/', $NEW)) !== false && strpos($o, '127.0.0.1') === false, $o);
check('仍是合法 JSON', json_decode($o) !== null, $o);
check('计 2 处', $h === 2, "h=$h");

echo "5) 序列化里套转义 JSON（两层都要顾）\n";
$el = serialize(array('settings' => array('json' => '{"u":"' . str_replace_fwd($OLD) . '/x"}')));
list($o, $h, $p) = run($el, $pairs, $needle);
$back = @unserialize($o);
check('能解开', $back !== false, $o);
$jj = isset($back['settings']['json']) ? json_decode(str_replace('\\/', '/', $back['settings']['json'])) : null;
check('JSON 里的网址换了', $jj && $jj->u === $NEW . '/x', $o);

echo "6) 开头像序列化但不是（不能误判）\n";
foreach (array('N;不是序列化', 'a:先说一声', 'b:0;xx') as $weird) {
    list($o, $h, $p) = run($weird, $pairs, $needle);
    check("不误改 [$weird]", $o === $weird && empty($p), $o);
}
// 真 b:0; 要认得（unserialize 返回 false 但值合法）
list($o, $h, $p) = run('b:0;', $pairs, $needle);
check('b:0; 原样返回', $o === 'b:0;');

echo "7) 不含目标网址的值一律不动\n";
foreach (array('纯中文说明', serialize(array('a' => 'https://example.com')), '{"k":"v"}') as $clean) {
    list($o, $h, $p) = run($clean, $pairs, $needle);
    check('不动 [' . substr($clean, 0, 24) . ']', $o === $clean && $h === 0);
}

echo "8) 对象序列化（WordPress 也存对象）\n";
$obj = new stdClass(); $obj->u = $OLD; $obj->keep = 'x';
list($o, $h, $p) = run(serialize($obj), $pairs, $needle);
$back = @unserialize($o);
check('能解开', $back !== false, $o);
check('属性换了', is_object($back) && $back->u === $NEW && $back->keep === 'x', $o);
check('无异常', empty($p), json_encode($p));

echo "9) 嵌套三层不超深\n";
$deep = $OLD . '/deep';
for ($i = 0; $i < 3; $i++) { $deep = serialize(array('k' => $deep)); }
list($o, $h, $p) = run($deep, $pairs, $needle);
$cur = $o; $ok = true;
for ($i = 0; $i < 3; $i++) {
    if (!is_string($cur)) { $ok = false; break; }
    $cur = @unserialize($cur);
    if (!is_array($cur) || !array_key_exists('k', $cur)) { $ok = false; break; }
    $cur = $cur['k'];
}
check('三层都能剥到底', $ok && $cur === $NEW . '/deep', is_string($cur) ? $cur : gettype($cur));

echo "10) 中文不受长度影响（字节数不是字数）\n";
$cn = array('t' => '中文测试标题', 'u' => $OLD);
list($o, $h, $p) = run(serialize($cn), $pairs, $needle);
$back = @unserialize($o);
check('中文原样 + 网址换了', $back['t'] === '中文测试标题' && $back['u'] === $NEW, $o);

echo "\n通过 $pass 项，失败 $fail 项\n";
echo $fail === 0 ? "LOGIC_OK\n" : "LOGIC_FAIL\n";
exit($fail === 0 ? 0 : 1);

function str_replace_fwd($s) { return str_replace('/', '\\/', $s); }
