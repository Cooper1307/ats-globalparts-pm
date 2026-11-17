<?php
/**
 * 线上只读探针（一次性，跑完立刻删）。
 *
 * 作用：证明三件事——
 *   1. 网页根里的 php 能被服务器执行
 *   2. WordPress 能被加载（wp-load.php 找得到、能跑）
 *   3. WordPress 能用它自己的配置连上数据库，读到商品数量
 *
 * 只读，不写任何数据：只调用 $wpdb->get_var 做一次 COUNT，不 UPDATE/DELETE/INSERT。
 * 输出仅版本号与两个数字，不含任何口令、库名、路径或业务明细。
 * 使用完必须由上传脚本立刻删除，不在网页根长期停留。
 */
header('Content-Type: text/plain; charset=utf-8');

// 从本文件所在目录（网页根）加载 WordPress，不硬编码任何站外路径
require_once dirname(__FILE__) . '/wp-load.php';

global $wpdb;

echo "ATS_PING_OK\n";
echo 'WP_VERSION=' . get_bloginfo('version') . "\n";

// 只数数量，不取任何商品内容
$post_count = (int) $wpdb->get_var(
    "SELECT COUNT(*) FROM {$wpdb->posts} WHERE post_type = 'product' AND post_status = 'publish'"
);
echo 'PRODUCT_COUNT=' . $post_count . "\n";

// 站点首页地址，用来复核连的是不是我们要的那站
echo 'SITE_URL=' . get_option('home') . "\n";
echo "ATS_PING_END\n";
