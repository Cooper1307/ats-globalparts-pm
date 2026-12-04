<?php
/**
 * Plugin Name: ATS tawk.to chat embed
 * Description: 在站点前台页脚输出 tawk.to 在线客服嵌入代码。
 * 背景：站点装了官方 tawk.to Live Chat 插件但未激活（大陆环境授权登录框常连不上），
 *       故按站长 2026-12-01 提供的官方 Widget Code 用 mu-plugin 直接注入，效果等同。
 * Property: 6b0e9cf3d2865f3cfed01d54  Widget: 1k8oha6t0
 */

if (!defined('ABSPATH')) {
    exit;
}

add_action('wp_footer', 'ats_tawk_chat_embed', 20);

function ats_tawk_chat_embed()
{
    echo "\n<!--Start of Tawk.to Script-->\n";
    echo "<script type=\"text/javascript\">\n";
    echo "var Tawk_API=Tawk_API||{}, Tawk_LoadStart=new Date();\n";
    echo "(function(){\n";
    echo "var s1=document.createElement(\"script\"),s0=document.getElementsByTagName(\"script\")[0];\n";
    echo "s1.async=true;\n";
    echo "s1.src='https://embed.tawk.to/6b0e9cf3d2865f3cfed01d54/1k8oha6t0';\n";
    echo "s1.charset='UTF-8';\n";
    echo "s1.setAttribute('crossorigin','*');\n";
    echo "s0.parentNode.insertBefore(s1,s0);\n";
    echo "})();\n";
    echo "</script>\n";
    echo "<!--End of Tawk.to Script-->\n";
}
