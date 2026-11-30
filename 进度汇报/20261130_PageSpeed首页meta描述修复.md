# PageSpeed 首页修复记录（2026-11-30）

> 用户提供 PageSpeed Insights 报告：桌面性能 93、无障碍 82、最佳实践 100、SEO 92；主要问题之一是“文档缺少 meta 描述”。本次只修这一项，图片体积问题先评估，不批量改图。

## 实测发现

线上首页原本没有 `<meta name="description">`，但有 `og:description`：

```html
<meta property="og:description" content="Forklift &amp; Pallet Truck Parts, Ready to Source ATS INTERNATIONAL TRADING supplies replacement parts and handling equipment for forklifts, pallet" />
```

本机库检查：

- 首页 ID：32814，状态 publish，slug `ats-home`。
- `wjp_postmeta` 没有首页 meta 描述。
- `wjp_yoast_indexable` 首页索引行 `description` 为 NULL。
- 这说明不是缓存造成的，是首页本来就没写 description。

## 修复方式

在现有 mu-plugin 里加一段：

- 文件：`public_html/wp-content/mu-plugins/ats-inquiry-button.php`
- 只在 `is_front_page()` 为真时输出一次 `<meta name="description">`
- 不改数据库、不改主题、不改 Elementor、不改 Yoast 表
- 文案沿用 og:description 的口径：

```text
ATS INTERNATIONAL TRADING supplies forklift and pallet truck parts, replacement components and material handling equipment. Send your part number for a quotation.
```

这段文案没有绝对化承诺，没有个人手机号，符合项目对外文案规则。

## 验证

本机：

- `http://127.0.0.1:8080/` 返回 200。
- 首页 HTML 输出 1 条 `<meta name="description">`。
- PHP 语法检查：`No syntax errors detected`。

线上：

- mu-plugin 通过 FTP 上传，线上文件大小 23424 字节，与本机一致。
- `https://atsglobalparts.com/` 返回 200，HTML 大小 216847 字节。
- 线上 HTML 输出 1 条 `<meta name="description">`，内容正确。
- 没有改支付、邮件、统计、客服设置。

## 提交

源码仓 `master`：

- 提交：`f39c1c4c`
- 已推并核对远端一致。

## PageSpeed 其余问题怎么处理

本次没有动图片。报告里图片相关建议主要是：

- 预计节省 571 KiB，主要来自首页分类卡大图。
- 一张 1080×1080 的透明 logo 用在 95×95 的位置，体积浪费明显。
- 多张 800×800 图显示在 239×239 或 304×304 的位置。
- 字体 `font-display`、渲染阻塞 CSS/JS、DOM 692 个元素等也会影响体验。

这些改动会比加一行 meta 大得多，建议单独做，不要和 meta 修复混在一起。尤其是产品图和 logo 属于站点外观改动，按项目规矩要先经站长本机验收再上线。

## 来源与置信度

来源：本轮 PageSpeed 报告粘贴内容、线上 HTML curl、本机 MariaDB 只读查询、本机 PHP 语法检查、FTP 上传回显、源码仓 git 推送回显。

置信度：高（meta 描述确实已上线）；图片优化建议为中高（来自 PageSpeed 自动分析，具体视觉影响要站长看页面确认）。
