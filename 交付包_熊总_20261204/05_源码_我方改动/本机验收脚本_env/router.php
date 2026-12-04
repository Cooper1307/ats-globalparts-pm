<?php
/**
 * PHP 内置服务器的路由脚本 —— 替代 Apache 的 mod_rewrite。
 *
 * 为什么需要：WordPress 的固定链接是 /shop/、/product/xxx/ 这种路径，
 * 实际文件并不存在。不装这个路由，PHP 内置服务器会直接返回 404。
 *
 * 规则与 Apache 一致：
 *   1. 请求的是真实文件 → 交给服务器直接输出（图片、css、js、php）
 *   2. 请求的是目录且目录里有 index.php → 执行它
 *   3. 其它一律交给站点根 index.php，由 WordPress 自己解析路由
 */

/*
 * 站点根目录必须取服务器启动时指定的 -t 目录（$_SERVER['DOCUMENT_ROOT']），
 * 不能用 dirname(__DIR__) 硬推 —— 否则同一份 router 服务第二个站点（比如还原演练
 * 用的独立目录）时，会把请求全都导回本仓库的 public_html，页面看似正常，
 * 实际打开的是另一个站。这个坑只在"一次跑两个站"时才暴露，很难查。
 */
$root = ( ! empty( $_SERVER['DOCUMENT_ROOT'] ) )
	? rtrim( str_replace( '/', DIRECTORY_SEPARATOR, $_SERVER['DOCUMENT_ROOT'] ), DIRECTORY_SEPARATOR )
	: dirname( __DIR__ ) . DIRECTORY_SEPARATOR . 'public_html';

$uri = parse_url( $_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH );
if ( ! is_string( $uri ) || $uri === '' ) {
	$uri = '/';
}
$uri = urldecode( $uri );

/* 防目录穿越：把 .. 与空段全部压掉 */
$segments = array();
foreach ( explode( '/', str_replace( '\\', '/', $uri ) ) as $seg ) {
	if ( $seg === '' || $seg === '.' ) {
		continue;
	}
	if ( $seg === '..' ) {
		array_pop( $segments );
		continue;
	}
	$segments[] = $seg;
}
$clean = '/' . implode( '/', $segments );
$path  = $root . str_replace( '/', DIRECTORY_SEPARATOR, $clean );

/* 1. 真实文件：静态资源或 PHP 脚本 */
if ( is_file( $path ) ) {
	return false;
}

/* 2. 目录：优先 index.php，其次 index.html */
if ( is_dir( $path ) ) {
	$index = rtrim( $path, DIRECTORY_SEPARATOR ) . DIRECTORY_SEPARATOR . 'index.php';
	if ( is_file( $index ) ) {
		chdir( dirname( $index ) );
		$_SERVER['SCRIPT_NAME']     = rtrim( $clean, '/' ) . '/index.php';
		$_SERVER['SCRIPT_FILENAME'] = $index;
		require $index;
		return true;
	}
	$indexHtml = rtrim( $path, DIRECTORY_SEPARATOR ) . DIRECTORY_SEPARATOR . 'index.html';
	if ( is_file( $indexHtml ) ) {
		return false;
	}
}

/* 3. 其余交给 WordPress */
chdir( $root );
$_SERVER['SCRIPT_NAME']     = '/index.php';
$_SERVER['SCRIPT_FILENAME'] = $root . DIRECTORY_SEPARATOR . 'index.php';
require $root . DIRECTORY_SEPARATOR . 'index.php';
return true;
