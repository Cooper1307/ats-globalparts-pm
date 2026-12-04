<?php
/**
 * Google Search Console 所有权验证：在页面 <head> 输出验证 meta 标记。
 * 独立 mu-plugin，不动主题和插件；删除本文件即可撤销。
 * 注意：Google 要求验证通过后保留该标记，不要移除。
 */
defined('ABSPATH') || exit;

add_action('wp_head', 'ats_google_site_verification_meta', 1);
function ats_google_site_verification_meta() {
    echo '<meta name="google-site-verification" content="jP22Hg7Lquk1LCSbqSlSaU5Idbmbc4hy-LHWNYuwolk" />' . "\n";
}
