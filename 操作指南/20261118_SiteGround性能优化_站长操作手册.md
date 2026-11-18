# SiteGround 性能优化操作手册（给站长，手把手）

> 目标：图片和页面加载从 2.4s+ 降到几百 ms。全部在 SiteGround 后台点选完成，不用碰任何代码。
> 按顺序做，每步带"做完后你会看到什么"，方便自查。总耗时约 15-20 分钟。

---

## 前置准备（2 分钟）

1. 打开浏览器，访问 **https://login.siteground.com**
2. 用你注册 SiteGround 时的邮箱/密码登录（就是当年买主机用的那个账号）
3. 登录后首页会列出你的网站——找到 **atsglobalparts.com** 那张卡片，点下面的 **「Site Tools」** 按钮进入管理面板
4. 进入后左侧有一列菜单：Dashboard / Site / Speed / Security / Email / Statistics / WordPress / Developer

**菜单找不到时**：SiteGround 后台支持中文（右上角头像 → Account → Preferences → Language），看不懂英文可以切中文，下面的步骤我中英文都标了。

---

## 第一步：确认页面缓存（Dynamic Caching）已开启

> 根据官方文档，SiteGround 服务器上这个缓存**默认就是开的**，但我们的站实测
> 响应头是 `Cache-Control: no-store`（WP 后台登录态/某插件把它关了），
> 所以这里要做的是"确认开着 + 修掉关它的东西"。

**1A. 服务器侧确认**
- 左侧菜单 **Speed（速度）→ Caching（缓存）**
- 页面顶部应显示三张卡：**Dynamic Caching / File-Based Caching / Memcached**
- **Dynamic Caching** 的开关应为绿色 Enabled。如果是灰色，点开关打开即可

**1B. WordPress 内的 Speed Optimizer 插件（关键，问题多半在这）**
- 左侧菜单 **WordPress → Install & Manage → Speed Optimizer**（旧名 SG Optimizer）
- 确认插件已安装且是 Enabled 状态，点进它的管理页
- 找到 **Caching** 区块：
  - **Dynamic Caching** 主开关 → 打开
  - **Automatic Purge（自动清理）** → 保持打开
- 找到 **Environment**（环境类型）：必须是 **Production（生产）**
  —— 如果显示 Development/Staging，缓存会被跳过，切回 Production
- **File-Based Caching** → 也打开（对未登录访客多一层加速）
- **Memcached** → 打开（数据库查询加速）

**1C. 排查"是谁在关缓存"**
我们实测 `no-store` 响应头说明有东西在禁止缓存，常见两个来源：
- **WooCommerce 购物车**：你在后台登录状态下浏览，Woo 会对登录用户禁缓存——这是正常的。**验证时必须用无痕窗口（不登录）访问前台页面**
- **某个"Coming Soon/维护"类插件**：如果装过，停用它们

---

## 第二步：开启 CDN（免费，自带）

1. 左侧菜单 **Speed（速度）→ CDN**
2. 会看到 CDN 套餐选择——选**基础档**（Basic/免费层）就够用，点 **Activate（激活）**
3. 前提提示：域名必须用 SiteGround 的 DNS（如果当时按我给的域名注册单配的，就是它们的 NS，直接能开）
4. 激活后等 5-10 分钟生效

**做完后你会看到**：Site Tools 的 CDN 页显示 Active 状态。

---

## 第三步：验证效果（无痕窗口操作！）

1. 打开浏览器**无痕窗口**（Ctrl+Shift+N，确保没登录 WordPress）
2. 访问 **https://atsglobalparts.com/shop/**
3. 按 **F12** 打开开发者工具 → Network（网络）标签 → 刷新页面
4. 点第一个请求（shop 那行），看右侧 **Response Headers（响应头）**：
   - `x-proxy-cache: **HIT**` = 缓存生效 ✅（第一次刷新可能是 MISS，再刷一次变 HIT）
   - `x-proxy-cache: BYPASS` = 被跳过（说明还有东西在挡，回到 1B 排查）
   - 时间上看 **Waiting (TTFB)**：从 ~2.4s 降到 **<300ms** 就是成功
5. 再开插件里的验证工具：**Speed Optimizer → Caching → 拉到底部 Test URL Caching Status**，输入 `/shop/` 点 Test

---

## 第四步：发工单（问 FTP 限连数，顺带确认上传没触发风控）

1. SiteGround 后台右上角或 Help 页找 **「Contact Us / 联系我们」**
2. 选 **Open a new ticket（新建工单）**，分类选 **Technical / Technical Support**
3. 主题和正文照抄：

> **Subject: FTP per-IP connection limit & upload review for atsglobalparts.com**
>
> Hello, two questions about our hosted site atsglobalparts.com:
>
> 1. We are migrating ~19,500 thumbnail image files (~8 GB) to wp-content/uploads/2026/11/ via FTPS from our office IP over the past two days. We frequently hit "421 Too many connections (8) from this IP" and transfers get cut every 20-40 minutes. Could you confirm the current per-IP FTP connection limit, and whether it can be temporarily raised (e.g. to 15-20) for the next 24-48 hours until the migration completes?
> 2. Please confirm the volume of uploads has not triggered any security flag or suspension on the account — the transfers are legitimate content migration with valid credentials.
>
> Thank you!

4. 提交后一般 **1-4 小时**内回复（工单通知会发到你的注册邮箱）

**如果想更快**：Help 页右下角通常有 **Live Chat（在线客服）**，把上面这段直接粘给客服，响应几分钟。

---

## 第五步：告诉我结果（我来收尾）

你操作完回来说一声：
- ✅ 缓存开了/HIT 了 → 我立刻做 webp 转换 + 首屏 preload（配合缓存吃满效果）
- ✅ CDN 激活了 → 我把首页图片引用核对一遍确保走 CDN 域名
- 📄 工单回复了 → 我按他们的答复调整补传脚本（比如限连数提到 15，我把并行度调高，补传时间从 8-12 小时缩到 3-4 小时）

---

## 常见坑（提前避）

| 现象 | 原因 | 处理 |
|---|---|---|
| 刷新永远 MISS | 你在后台登录状态 | 用无痕窗口测 |
| 响应头还是 no-store | WooCommerce 登录态/维护插件 | 无痕测；停维护类插件 |
| CDN Activate 灰色 | 域名没走 SiteGround NS | 告诉我，我帮你查当前 NS 指向 |
| 开缓存后首页样式怪 | 缓存把旧 CSS 缓存住了 | Site Tools → Caching → Purge（清一次即好） |
| 测出来时间还是 2s+ | 中国跨境线路波动 | 正常，CDN 开了会明显改善；国内访问速度看工单回复后是否需要加国内加速方案 |
