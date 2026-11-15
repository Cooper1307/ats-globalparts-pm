<?php
/**
 * 候选件（未启用）：前台价格去装饰性零尾
 * ------------------------------------------------------------------
 * 状态：等站长拍板（预跑报告 问题 3）。拍板「前台也要去 .00」才复制本文件到
 *       D:\ats-site\public_html\wp-content\mu-plugins\ 下，否则不要动。
 * 做什么：$31.00 → $31、$1,953.00 → $1,953；98.58 这类实小数原样保留。
 * 不做什么：不改数据库里的价格、不改下单/支付金额本身，只改显示。
 * 原理：WooCommerce 出价格都过 wc_price()，里面有
 *       apply_filters( 'formatted_woocommerce_price', ... ) 这道滤镜
 *       （见 woocommerce/includes/wc-formatting-functions.php），
 *       在这里把末尾的 .00 剪掉即可，货币符号和千分位不受影响。
 * ------------------------------------------------------------------
 * 启用前必测（本机 env/health.ps1 + 手工）：
 *   1) 商店页/分类页/详情页价格显示
 *   2) 加购→购物车→结账三处金额一致，与订单邮件一致
 *   3) 有实小数的商品（98.58）不受影响
 *   4) 促销划线价（sale price）两个数都按新规则
 * 已知风险：结账页与邮件同样受影响——这是全站口径变化，所以要拍板。
 */

// 代码本体（拍板后连同本注释一起拷走，删掉本候选说明头也行）：
add_filter( 'formatted_woocommerce_price', 'ats_trim_trailing_zeros', 10, 5 );
function ats_trim_trailing_zeros( $price, $format_price, $decimals, $decimal_separator, $thousand_separator ) {
	// 只剪「小数点后全是 0」的尾巴；带千分位的整数不受影响（没有小数点就原样返回）。
	if ( '' !== $decimal_separator && false !== strpos( $price, $decimal_separator ) ) {
		$price = rtrim( rtrim( $price, '0' ), $decimal_separator );
	}
	return $price;
}
