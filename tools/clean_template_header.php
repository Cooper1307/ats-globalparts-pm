<?php
/**
 * 把页头模板里那句假的「满 $150 包邮」换成真实业务说明。
 * 用法：php wp-cli.phar eval-file clean_template_header.php [dry|real] --path=... --allow-root --user=1
 * 只改 whb_header_* 结构里 type=text 且含 FREE SHIPPING / $150 的那一处。
 */
$mode = isset($args[0]) ? $args[0] : 'dry';
if (!in_array($mode, array('dry', 'real'), true)) { fwrite(STDERR, "模式只能是 dry 或 real\n"); exit(2); }

global $wpdb;
$new_text = 'Forklift &amp; pallet truck parts · Quotes on request';

// 只依赖 $wpdb 读写配置项，静态分析也能识别
function ats_hb_get($name) {
    global $wpdb;
    $raw = $wpdb->get_var($wpdb->prepare(
        "SELECT option_value FROM {$wpdb->options} WHERE option_name=%s LIMIT 1", $name));
    if ($raw === null) return false;
    $u = @unserialize((string)$raw);
    return ($u !== false || $raw === 'b:0;') ? $u : $raw;
}
function ats_hb_set($name, $value) {
    global $wpdb;
    $stored = (is_array($value) || is_object($value)) ? serialize($value) : (string)$value;
    $exists = $wpdb->get_var($wpdb->prepare(
        "SELECT COUNT(*) FROM {$wpdb->options} WHERE option_name=%s", $name));
    if ($exists) {
        return $wpdb->update($wpdb->options, array('option_value' => $stored), array('option_name' => $name));
    }
    return $wpdb->insert($wpdb->options,
        array('option_name' => $name, 'option_value' => $stored, 'autoload' => 'yes'));
}

$opts = $wpdb->get_col(
    "SELECT option_name FROM {$wpdb->options} WHERE option_name LIKE 'whb_header_%' AND option_name NOT LIKE '%-css-%'");
$hit_total = 0;
foreach ($opts as $opt) {
    $raw = ats_hb_get($opt);
    if (!$raw) continue;
    $is_json = !is_array($raw);
    $arr = $is_json ? json_decode($raw, true) : $raw;
    if (!is_array($arr)) continue;

    $n = 0;
    $walk = function (&$node) use (&$walk, &$n, $new_text) {
        if (!is_array($node)) return;
        if (isset($node['type']) && $node['type'] === 'text' && isset($node['params']['content']['value'])) {
            $v = $node['params']['content']['value'];
            if (stripos($v, 'FREE SHIPPING') !== false || strpos($v, '$150') !== false) {
                echo "  HIT text id=" . (isset($node['id']) ? $node['id'] : '?') . " old=" . substr($v, 0, 90) . "\n";
                $node['params']['content']['value'] = $new_text;
                $n++;
            }
        }
        foreach ($node as $k => &$child) {
            if (is_array($child)) $walk($child);
        }
    };
    $walk($arr);
    $hit_total += $n;
    if ($n > 0 && $mode === 'real') {
        ats_hb_set($opt, $is_json ? json_encode($arr, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES) : $arr);
        echo "SET $opt : $n 处\n";
    }
}
echo "MODE=$mode TOTAL_HIT=$hit_total\n";
