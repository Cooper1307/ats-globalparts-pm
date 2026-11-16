<?php
/**
 * 收起首页那片演示小工具：分类、近期文章、Instagram、近期评论。
 *
 * 现状（2026-11-13 只读实测）：四个部件全在侧栏 sidebar-1，
 *   分别是 categories-1、woodmart-recent-posts-2、woodmart-instagram-3、recent-comments-4。
 *   前台首页会出现 /category/decoration/ 等家居装修链接，与叉车配件无关。
 * 改法：
 *   把这四个部件从 sidebar-1 移到 wp_inactive_widgets（停用区）。
 *   部件的配置数据一份不删，随时能拖回去；不碰商店页、页脚等其它侧栏。
 * 只改一个站点选项，不改商品、不改分类、不删任何表记录。
 *
 * 用法：wp eval-file 本脚本 --path=D:\ats-site\public_html --allow-root --user=1
 *   模式由环境变量 REVIEW_MODE 传：dry（默认，只打印）/ real（写入）
 * 可重复跑：sidebar-1 里已没有这四个部件时，命中数为 0。
 * 退回：把 wp_inactive_widgets 里这四个名字按记录的顺序放回 sidebar-1 即可；
 *       或直接用改站前备份 D:\ats-site\env\backup\db_20261113_1431.sql 还原。
 */

$MODE = getenv('REVIEW_MODE') ?: 'dry';
if (!in_array($MODE, array('dry', 'real'), true)) {
    echo "MODE must be dry|real\n";
    exit(2);
}

$SIDEBAR   = 'sidebar-1';
$INACTIVE  = 'wp_inactive_widgets';
$DEMO      = array('categories-1', 'woodmart-recent-posts-2',
                   'woodmart-instagram-3', 'recent-comments-4');

$sw = get_option('sidebars_widgets');
if (!is_array($sw)) {
    echo "sidebars_widgets 读不到，退出\n";
    exit(3);
}
$current   = isset($sw[$SIDEBAR]) && is_array($sw[$SIDEBAR]) ? $sw[$SIDEBAR] : array();
$inactive  = isset($sw[$INACTIVE]) && is_array($sw[$INACTIVE]) ? $sw[$INACTIVE] : array();

$to_move = array();
foreach ($current as $w) {
    if (in_array($w, $DEMO, true)) {
        $to_move[] = $w;
    }
}

echo "MODE=$MODE\n";
echo "SIDEBAR_BEFORE=" . implode(',', $current) . "\n";
echo "HITS=" . count($to_move) . "\n";
foreach ($to_move as $w) echo "  $w -> $INACTIVE\n";
$kept = array_values(array_diff($current, $to_move));
echo "SIDEBAR_AFTER=" . (count($kept) ? implode(',', $kept) : '(空)') . "\n";

if ($MODE === 'real' && $to_move) {
    $sw[$SIDEBAR]  = $kept;
    // 追加到停用区末尾，不覆盖已有的停用部件
    foreach ($to_move as $w) {
        if (!in_array($w, $inactive, true)) {
            $inactive[] = $w;
        }
    }
    $sw[$INACTIVE] = $inactive;
    update_option('sidebars_widgets', $sw);
    echo "WIDGET_OPTION_UPDATED\n";
    echo "INACTIVE_NOW=" . implode(',', $inactive) . "\n";
}

echo ($MODE === 'real' ? 'WIDGETS_DONE' : 'DRY_DONE') . "\n";
