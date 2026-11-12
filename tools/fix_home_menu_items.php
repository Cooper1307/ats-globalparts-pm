<?php
/**
 * 修掉 3 个「返回首页」菜单项的错误关联。
 * 现状：ID 29012/29013/29014 都是 Home，_menu_item_object_id 指向演示页 7113（已转草稿），
 *       且 _menu_item_url 写死本地地址 http://127.0.0.1:8080/。
 * 结果：前台生成 /?page_id=7113 回退链接，点进去 404。
 * 改法：object_id 改指真实首页 32814；自定义 URL 置空，让 WordPress 用页面真实链接。
 * 只改这 3 条 postmeta，不动菜单结构、不删项、不碰其他菜单项。
 *
 * 用法：wp eval-file 本脚本 --path=... --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认）/ real
 * 重复执行命中数应为 0。
 */
global $wpdb;

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) {
    echo "MODE must be dry|real\n";
    exit(2);
}

$IDS = array(29012, 29013, 29014);
$REAL_HOME = 32814;

$log = array();
foreach ($IDS as $id) {
    $type = $wpdb->get_var($wpdb->prepare(
        "SELECT meta_value FROM {$wpdb->postmeta} WHERE post_id=%d AND meta_key='_menu_item_type' LIMIT 1", $id));
    $oid  = $wpdb->get_var($wpdb->prepare(
        "SELECT meta_value FROM {$wpdb->postmeta} WHERE post_id=%d AND meta_key='_menu_item_object_id' LIMIT 1", $id));
    $url  = $wpdb->get_var($wpdb->prepare(
        "SELECT meta_value FROM {$wpdb->postmeta} WHERE post_id=%d AND meta_key='_menu_item_url' LIMIT 1", $id));
    $url  = ($url === null) ? '' : (string)$url;
    if ($type !== 'post_type') {
        echo "  SKIP id=$id 类型不符($type)\n";
        continue;
    }
    if ((int)$oid === $REAL_HOME && $url === '') {
        continue;   // 已修好，不算命中
    }
    $log[] = array($id, $oid, $url);
    if ($MODE === 'real') {
        $wpdb->update($wpdb->postmeta, array('meta_value' => (string)$REAL_HOME),
            array('post_id' => $id, 'meta_key' => '_menu_item_object_id'));
        $wpdb->update($wpdb->postmeta, array('meta_value' => ''),
            array('post_id' => $id, 'meta_key' => '_menu_item_url'));
    }
}

echo "MODE=$MODE\n";
echo "HITS=" . count($log) . "\n";
foreach ($log as $l) {
    printf("  id=%-6d object_id %s -> %d | url %s -> (空)\n", $l[0], $l[1], $REAL_HOME, $l[2]);
}
echo ($MODE === 'real' ? 'FIX_DONE' : 'DRY_DONE') . "\n";
