<?php
/**
 * 清除商品文案里「没有任何实际依据的承诺」。
 * 范围：已发布商品的 post_title、_yoast_wpseo_metadesc、post_content 里的 Warranty 规格字段。
 * 不碰：8 处 [TO BE CONFIRMED] 政策页、营销形容词、CE 认证陈述（未核实，另列待确认）。
 *
 * 用法：wp eval-file 本脚本 --path=... --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认，只打印）/ real（写库）
 *   eval-file 下 $argv 为 null，不能用命令行参数传模式。
 * 可重复跑：real 之后再跑，命中数应为 0。
 */
global $wpdb;

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) { echo "MODE must be dry|real\n"; exit(2); }

$log = array();

// ---------- 承诺词组（标题 / 搜索简介） ----------
// 每条都锚定「完整词组」，删掉后不留半截话。
$TITLE_PATTERNS = array(
    '/\b\d+\s*[- ]?\s*(?:year|month|yr|mo)s?\s*[- ]?\s*warranty\b/iu',  // 1 Year / 1-Year / 6-Month Warranty
    '/\b(?:with|and|plus)\s+warranty\b/iu',
    '/\b(?:in\s+stock|available\s+now|ready\s+to\s+ship)\b/iu',
    '/\bfree\s+shipping\b/iu',
    '/\bfast\s+(?:shipping|delivery|dispatch)\b/iu',
    '/\b(?:100%\s*compatible|guaranteed|zero\s+risk|fully\s+tested)\b/iu',
);

// 命中检测用：上述任一词组出现才算有承诺
function ats_has_claim($text, $patterns) {
    foreach ($patterns as $p) if (preg_match($p, $text)) return true;
    return false;
}

function ats_clean_text($text, $patterns) {
    // 只有真命中承诺才处理，避免把「双空格」这类无关瑕疵也算成改动
    if (!ats_has_claim($text, $patterns)) return $text;
    $out = $text;
    foreach ($patterns as $p) $out = preg_replace($p, ' ', $out);
    $out = preg_replace('/\s{2,}/u', ' ', $out);
    $out = preg_replace('/\s+([,.;:])/', '$1', $out);
    // 删掉句尾因删除而悬空的介词/冠词
    $out = preg_replace('/\b(?:for|with|and|or|of|to|in|on|at|by|from|a|an|the)\s*$/iu', '', $out);
    // 删词组后留下悬空的 "for"（原本是 "1 Year Warranty for Logistics"）
    $out = preg_replace('/\b(?:with|and|of|in|on|at|by|from|to)\s+for\b/iu', ' ', $out);
    // 去掉被删词组留下的重复词 "for for" / "with with" / "multi multi"
    $out = preg_replace('/\b([A-Za-z]+)\s+\1\b/iu', '$1', $out);
    $out = preg_replace('/\s{2,}/u', ' ', $out);
    $out = trim($out, " \t\n\r\0\x0B,;:|-");
    return trim($out);
}

$rows = $wpdb->get_results(
    "SELECT ID, post_title FROM {$wpdb->posts}
     WHERE post_type='product' AND post_status='publish' ORDER BY ID");

foreach ($rows as $r) {
    $id = (int)$r->ID;

    $old = (string)$r->post_title;
    $new = ats_clean_text($old, $TITLE_PATTERNS);
    if ($new !== $old && $new !== '') {
        $log[] = array($id, 'title', $old, $new);
        if ($MODE === 'real') $wpdb->update($wpdb->posts, array('post_title' => $new), array('ID' => $id));
    }

    $meta_id = (int)$wpdb->get_var($wpdb->prepare(
        "SELECT meta_id FROM {$wpdb->postmeta} WHERE post_id=%d AND meta_key='_yoast_wpseo_metadesc' LIMIT 1", $id));
    if ($meta_id) {
        $old = (string)$wpdb->get_var($wpdb->prepare(
            "SELECT meta_value FROM {$wpdb->postmeta} WHERE meta_id=%d", $meta_id));
        $new = ats_clean_text($old, $TITLE_PATTERNS);
        if ($new !== $old && $new !== '') {
            $log[] = array($id, 'yoast', $old, $new);
            if ($MODE === 'real') $wpdb->update($wpdb->postmeta, array('meta_value' => $new), array('meta_id' => $meta_id));
        }
    }
}

// ---------- 正文规格表：删掉 "Warranty: <值>" 这一段 ----------
// 实测 14 种取值全是「数字 + 年/月」或 None，共 351 处（2026-11-11 只读统计）。
// 用明确的白名单值匹配，绝不用「吃到下一个字段名」的写法：
// 规格字段名带小写或括号（如 Weight (kg):），向前查看会失配，一路吃到文本末尾删光后面规格。
// 另有 4 件写作 "Warranty Period: 1 Year"，1 件值为裸数字 "1"（数据不完整，同样无依据）
$CONTENT_PAT = '/\bWarranty(?:\s+Period)?\s*:\s*(?:\d+(?:\.\d+)?\s*(?:year|month|yr|mo)s?|none|\d+)\b\s*/iu';
// 交期也是 8 处待拍板条款之一，规格表里的 "Lead time: 1~2 days" 同属无依据承诺
$CONTENT_PAT_LEAD = '/\bLead\s*time\s*:\s*\d+\s*[~～-]\s*\d+\s*(?:business\s+)?days?\b\s*/iu';

$contents = $wpdb->get_results(
    "SELECT ID, post_content FROM {$wpdb->posts}
     WHERE post_type='product' AND post_status='publish'
       AND (post_content LIKE '%Warranty%' OR post_content LIKE '%Lead time%')");

$ALL_CONTENT_PATS = array($CONTENT_PAT, $CONTENT_PAT_LEAD);

foreach ($contents as $c) {
    $id  = (int)$c->ID;
    $old = (string)$c->post_content;
    // 先记录这次会删掉哪些值，用于对账
    $removed_parts = array();
    foreach ($ALL_CONTENT_PATS as $pat) {
        if (preg_match_all($pat, $old, $mm)) {
            $removed_parts = array_merge($removed_parts, array_map('trim', $mm[0]));
        }
    }
    $removed = implode(' / ', $removed_parts);
    $new = $old;
    foreach ($ALL_CONTENT_PATS as $pat) $new = preg_replace($pat, ' ', $new);
    if ($new === null || $new === $old) continue;
    $new = trim(preg_replace('/\s{2,}/u', ' ', $new));
    if ($new === $old) continue;
    $log[] = array($id, 'content', '删: ' . $removed,
                   '余长 ' . mb_strlen($new, 'UTF-8') . ' 字 (原 ' . mb_strlen($old, 'UTF-8') . ')');
    if ($MODE === 'real') $wpdb->update($wpdb->posts, array('post_content' => $new), array('ID' => $id));
}

// ---------- 输出 ----------
echo "MODE=$MODE\n";
$by = array();
foreach ($log as $l) $by[$l[1]] = isset($by[$l[1]]) ? $by[$l[1]] + 1 : 1;
echo "CHANGES=" . count($log) . "  " . json_encode($by) . "\n";
echo "=== 标题 / 简介改动（全列） ===\n";
foreach ($log as $l) {
    if ($l[1] === 'content') continue;
    printf("%d | %-6s | %s\n", $l[0], $l[1],
        mb_substr($l[2] . '  ->  ' . $l[3], 0, 190, 'UTF-8'));
}
echo "=== 正文改动（前 12 条示例） ===\n";
$k = 0;
foreach ($log as $l) {
    if ($l[1] !== 'content') continue;
    printf("%d | %s => %s\n", $l[0], $l[2], $l[3]);
    if (++$k >= 12) break;
}
echo ($MODE === 'real' ? 'STRIP_DONE' : 'DRY_DONE') . "\n";
