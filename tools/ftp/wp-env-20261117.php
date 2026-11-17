<?php
/**
 * 线上只读探针 #3：为"推平"方案取必要的环境参数。
 * 全部只读，不写库、不改配置。跑完必删。
 */
header('Content-Type: text/plain; charset=utf-8');
require_once dirname(__FILE__) . '/wp-load.php';
global $wpdb;

echo "ATS_ENV_OK\n";
echo 'TABLE_PREFIX=' . $wpdb->prefix . "\n";
echo 'DB_VERSION_OPT=' . get_option('db_version') . "\n";
echo 'DB_NAME_LEN=' . strlen(DB_NAME) . "\n";
echo 'TABLE_COUNT=' . count($wpdb->get_col('SHOW TABLES')) . "\n";
echo 'CHARSET=' . DB_CHARSET . "\n";
echo 'COLLATE=' . (defined('DB_COLLATE') ? DB_COLLATE : '(empty)') . "\n";
echo 'PHP_VERSION=' . PHP_VERSION . "\n";
echo 'MEMORY_LIMIT=' . ini_get('memory_limit') . "\n";
echo 'MAX_EXEC_TIME=' . ini_get('max_execution_time') . "\n";
echo 'UPLOAD_MAX_FILESIZE=' . ini_get('upload_max_filesize') . "\n";
echo 'POST_MAX_SIZE=' . ini_get('post_max_size') . "\n";
echo 'DISK_FREE_MB=' . round(@disk_free_space(ABSPATH) / 1048576) . "\n";
echo 'IS_MULTISITE=' . (is_multisite() ? 'yes' : 'no') . "\n";
echo 'WC_DB_VERSION=' . get_option('woocommerce_db_version') . "\n";
echo 'UPLOADS_DIR=' . (defined('UPLOADS') ? UPLOADS : 'default') . "\n";
$up = wp_upload_dir();
echo 'UPLOAD_BASEDIR_SET=' . (strlen($up['basedir']) > 0 ? 'yes' : 'no') . "\n";
// uploads 目录可见性与可写性（不列文件内容）
echo 'UPLOAD_DIR_WRITABLE=' . (is_writable($up['basedir']) ? 'yes' : 'no') . "\n";
$fdir = $up['basedir'];
if (is_dir($fdir)) { $n = 0; foreach ((array) glob($fdir . '/*', GLOB_ONLYDIR) as $d) { $n++; } echo 'UPLOAD_SUBDIRS=' . $n . "\n"; }
echo 'SITEURL=' . get_option('siteurl') . "\n";
echo 'HOME=' . get_option('home') . "\n";
// 线上核心文件时间，判断交付后是否被改过
$vf = ABSPATH . 'wp-includes/version.php';
echo 'VERSION_FILE_MTIME=' . (file_exists($vf) ? gmdate('Y-m-d H:i:s', filemtime($vf)) : 'n/a') . "\n";
echo "ATS_ENV_END\n";
