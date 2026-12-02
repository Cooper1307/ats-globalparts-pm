# SiteGround 对机房出口 IP 弹全站 202 人机验证

- id: siteground-202-captcha-on-datacenter-ip
- tags: SiteGround, 排坑, Clash, 网络, curl, 验收
- 日期: 2026-12-02

## 问题场景
用 curl 频繁抽检 atsglobalparts.com（几十次/短时间，出口是 Clash 美国机房节点 142.202.240.66）后，全站突然返回 `HTTP/1.1 202 Accepted` + 169 字节页面，响应头 `SG-Captcha: challenge` + `X-Robots-Tag: noindex`，body 是 `meta refresh` 跳 `/.well-known/sgcaptcha/?r=/&y=ip...`。首页/商店/robots/sitemap 全中招，第一反应像"站挂了/被黑了"。

## 用过的壳
判定顺序（三条实测即可定性）：
1. 看 202 body 里带不带自己出口 IP（`y=ipc:142.202.x.x:...`）→ 带 = SiteGround 反机器人针对**这个 IP**的挑战，不是站宕。
2. 回访挑战地址本身：带 cookie 请求 `/.well-known/sgcaptcha/?...` 返回 200 + 十几 KB 正常页 → 站活着，只是要浏览器跑 JS。
3. curl 带 cookie 再访仍 202 → 挑战是 JS 型，爬虫永远过不去；**真实浏览器访客会自动通过、基本无感**。被卡的只有脚本流量（自己）。
4. `noindex` 只贴拦截页、不贴真页；SiteGround Bot Protect 默认放行搜索引擎爬虫 IP，收录不会被这个搞坏。

处置：停止批量 curl，等 15–30 分钟冷却或换住宅/家宽出口节点再**单条低频**复测；不要一去 SiteGround 后台关防护。确需真人视角定论：手机走蜂窝流量开一次网站即可。

## 效果证据
2026-12-02：同日上午同站点实测还是 200+完整内容（tawk 嵌入在线），触发前刚做完一轮几十次 curl 排查；202 页内嵌 IP 与本机代理出口一致；挑战地址 200、带 cookie 再访 202 复现成功。

## 复用条件
适用：本机 Clash 机房出口 + curl 批量打本站 + 突然全站 202/SG-Captcha。不适用：全站 5xx、或住宅流量也被挡（那才查 SiteGround 后台 Security→Bot Protect 与站点本身）。顺带教训：对生产站点的验收抽检要限频、合并到少量请求，别为了图快开循环 curl——既慢又自找风控。
