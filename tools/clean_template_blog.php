<?php
/**
 * 清掉演示站遗留、仍对外可见的两条内容。
 * 只把 post_status 由 publish 改为 draft（转草稿，不删除，随时能放回）。
 * 只命中下面两个 ID；其余 8 篇草稿文章、1 篇回收站、1 篇自动草稿、5 个博客分类一律不动。
 *
 * 用法：wp eval-file 本脚本 --path=... --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认，只打印）/ real（写库）
 *   wp-cli eval-file 下 $argv 为 null、__DIR__ 指向临时目录，不用它们推算路径。
 * 重复执行命中数应为 0。
 */
global $wpdb;

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) {
    echo "MODE must be dry|real\n";
    exit(2);
}

$TARGETS = array(
    array(465, 'post', 'Exploring Atlanta modern homes（样板文章）'),
    array(7113, 'page', 'Home Tools（旧模板页）'),
);

$hits = array();
foreach ($TARGETS as $t) {
    list($id, $type, $label) = $t;
    $r = $wpdb->get_row($wpdb->prepare(
        "SELECT ID, post_type, post_status, post_title FROM {$wpdb->posts} WHERE ID=%d", $id));
    if (!$r) {
        echo "  MISSING id=$id，跳过\n";
        continue;
    }
    if ($r->post_type !== $type) {
        echo "  TYPE_MISMATCH id=$id 期望=$type 实际={$r->post_type}，跳过\n";
        continue;
    }
    if ($r->post_status !== 'publish') {
        continue;   // 已是草稿或别的状态，不算命中
    }
    $hits[] = array($id, $r->post_type, $r->post_status, $r->post_title);
    if ($MODE === 'real') {
        $wpdb->update($wpdb->posts, array('post_status' => 'draft'), array('ID' => $id));
    }
}

echo "MODE=$MODE\n";
echo "HITS=" . count($hits) . "\n";
foreach ($hits as $h) {
    printf("  %-6d %-6s %-9s -> draft | %s\n", $h[0], $h[1], $h[2],
        mb_substr((string)$h[3], 0, 46, 'UTF-8'));
}
echo ($MODE === 'real' ? 'CLEAN_DONE' : 'DRY_DONE') . "\n";
