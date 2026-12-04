<?php
/**
 * Plugin Name: ATS Google Tag Manager embed
 * Description: 在站点前台注入 Google 标签管理器容器 GTM-TBP926MB（head 段 + body 起始 noscript 段）。
 * 背景：站长 2026-12-03 在 GTM 建容器；PixelYourSite 未配任何像素，无重复计数风险（源码 class-pys.php 确认）。
 * 移除方式：删除本文件即可。
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

const ATS_GTM_ID = 'GTM-TBP926MB';

// 官方 head 段：紧跟 <head> 之后尽量靠前
add_action( 'wp_head', 'ats_gtm_head', 1 );
function ats_gtm_head() {
	$id = ATS_GTM_ID;
	echo "\n<!-- Google Tag Manager (ATS) -->\n";
	echo "<script>(function(w,d,s,l){w[l]=w[l]||[];w[l].push({'gtm.start':new Date().getTime(),event:'gtm.js'});"
		. "var j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;"
		. "j.src='https://www.googletagmanager.com/gtm.js?id=" . $id . "'+dl;"
		. "var f=d.getElementsByTagName(s)[0];f.parentNode.insertBefore(j,f);"
		. "})(window,document,'script','dataLayer');</script>\n";
	echo "<!-- End Google Tag Manager (ATS) -->\n";
}

// 官方 body 起始 <noscript> 段（iframe 回退，noscript 用户才用）
add_action( 'wp_body_open', 'ats_gtm_body', 1 );
function ats_gtm_body() {
	$id = ATS_GTM_ID;
	echo '<!-- Google Tag Manager (ATS) noscript -->' . "\n";
	echo '<noscript><iframe src="https://www.googletagmanager.com/ns.html?id=' . $id . '&l=dataLayer" height="0" width="0" style="display:none;visibility:hidden"></iframe></noscript>' . "\n";
	echo '<!-- End Google Tag Manager (ATS) noscript -->' . "\n";
}
