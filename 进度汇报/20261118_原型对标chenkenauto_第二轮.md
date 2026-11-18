# 原型对标 chenkenauto.com — 第二轮实施清单（2026-11-18）

> 输入：`chenkenauto/screencapture-chenkenauto-2026-11-18-17_31_12.png`（参考站全页截图）
> 基线：原型瑞士风第一轮（5577709）已含网格纸背景/mono 价格/kicker 竖杠/卡片悬浮
> 结论：参考站 8 个区块中 6 个值得借鉴，2 个明确不抄。全部落原型（不动主站）。

## 可借鉴清单（按实现顺序）

### B1. 顶栏三承诺带（参考站顶部灰条）✅ 做
参考站：`Fast Order Processing / Replacement Parts for European Vehicles / Worldwide Shipping Support`
原型现状：顶栏只有联系方式。
做法：swiss-hero-kicker 上方加一条 12px 细带，三点式承诺（Bilingual Catalog / Photo-based Fitment Check / Quote within 1 business day）——全部陈述句，不承诺时效绝对值。
**文案**（en/zh 双语）：
- `Bilingual catalog · EN/中文` / `双语目录 · 中英对照`
- `Photo-based part identification` / `旧件拍照核对适配`
- `Quotes replied within 1 business day` / `询价下一工作日回复`

### B2. 品牌车标带（参考站 VW/BMW/Mercedes logo 轮播）✅ 做
原型对应物：Browse by vehicle 区块已有文字卡。
做法：给 vehicle 卡片加品牌识别——用现有商品图即可（搬运车/堆高机图已经是"品牌"），卡片图上方加车型 mono 编号（如 `PT-M` / `PT-E` / `ST-E` / `RT` / `CF`），突出专业感。不找外部 logo 图（版权风险）。

### B3. Popular Categories 图标网格 ✅ 已有对应
参考站 10 个分类图标网格（Engine/Filters/Brakes...）。
原型：catalog-section 的分类筛选已覆盖（5 分类 + 车型词 + 载重），**不需要新增区块**。
可借鉴细节：参考站图标卡是"白底图 + 底部标签"极简样式，原型样式已达到，跳过。

### B4. Hot Selling Products 横滑商品带 ✅ 做（价值最高）
参考站：两行横滑商品卡（划线原价 + 现价 + 红角标）。
原型现状：商品网格是静态 4 列。
做法：不动商品网格，在网格上方加一条 **"Latest Listed"（最新上架）横滑带**——数据用现有 `/api/products` 按 `sort=latest` 取前 8 件（接口已支持 sort 参数），横向滚动卡片复用现有 product-card 样式。角标文案 `New`（红色小标签），**不做划线原价**（464 商品价是真实报价基准，做假划线价违反红线 3 的装饰零尾精神）。

### B5. 三栏服务介绍（Online Q&A / Sales Service / Multi-Location）✅ 做
参考站三张图卡说明服务优势。
原型：AboutContactSection 的 How to Order 三步骤已覆盖询价流程，但缺"服务承诺"三栏。
做法：在 How to Order 下方加三栏卡（复用现有卡样式，无图纯文字+mono 编号）：
- `Bilingual Support` / `双语支持` — EN/中文 reply either language
- `Fitment Verification` / `适配核对` — photo check before quoting
- `Warehouse in Wuhan` / `武汉现货仓` — stock & dispatch from Wuhan
文案全部陈述句（无 30-day guarantee 类承诺——那是参考站的政策页内容，我们政策页还没定稿）。

### B6. Our Blogs 博客卡 ✅ 不做（现阶段）
参考站 6 张博客卡。主站博客还没建内容，原型加空壳区块是负资产。等主站博客有 6 篇真实文章再上。

### B7. Shipping Service Provider 物流商 logo 带 ✅ 改造着做
参考站 UPS/FedEx/DHL logo 墙。
原型：AboutContactSection 里已有联系方式，无物流信息。
做法：不做 logo 墙（用第三方商标有合规风险且我们还没定合作承运商清单），改为**一行文字带**放在 How to Order 后：`Shipping via DHL / FedEx / SF Express / sea freight — quoted per order`（陈述句，实际就是这么操作的）。

### B8. Request Call Back 表单 ✅ 不做（有更好方案）
参考站表单收集姓名/电话/留言。
原型已有 AskAssistant（AI 问件）+ 询价单导出 + 直接联系方式三件套，比"留电话等回访"转化路径强。不加冗余表单。

## 明确不抄的两点（记录理由）

1. **假划线价 + 红角标促销**——464 商品价是真实报价基准，虚构划线价违反金额红线
2. **reCAPTCHA/cookie 弹窗**——等政策页定稿后再考虑合规组件

## 实施范围（第二轮代码改动）

| 文件 | 改动 |
|---|---|
| `配件查询助手原型/src/App.jsx` | +B1 顶栏承诺带 / +B4 Latest Listed 横滑带（复用 /api/products?sort=latest&pageSize=8） / +B5 三栏服务卡 / +B7 物流文字带 |
| `配件查询助手原型/src/styles.css` | 新增 4 组样式（topbar-commit / latest-rail / service-trio / shipping-line），全部独立 class 不动第一轮 |
| `配件查询助手原型/src/server.mjs` | 无改动（sort 参数已支持 latest 需验证，不支持则前端按 id 倒序取） |

## 验收

- `npm run build` 过 + 冒烟 10 项全过 + siteConfig 16/16
- 本机 `npm run dev` 截图 hero/横滑带/服务三栏三张对比图存 `进度汇报/`
- 双语切换无溢出；375px 横滑带可滑动
