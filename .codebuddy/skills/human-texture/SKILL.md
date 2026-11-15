---
name: human-texture
description: |
  对外交流「真人质感」门禁（常驻）。在去 AI 腔之上再补四层：①手打痕迹（句末常不带句号、小写开头、
  拆 2–3 条补发、极轻手误与自我更正）；②篇幅预算（一段一件事，IM 单气泡 ≤30 词、邮件正文 ≤120 词、
  附件说明 ≤60 词）；③去空洞（砍 professional / reliable / win-win / hope this finds you well /
  looking forward to your early reply 等零信息句与形容词堆砌）；④有观点有情绪（给判断不只给选项、
  承认不确定、带具体锚点）；⑤不画饼（不空口承诺未来支持、不打包票、不给无边界的"随时找我"）。
  触发场景：写 WhatsApp / 阿里 IM / 邮件 / 社媒 / 跟进话术，或用户说「别啰嗦」「太像 AI」「像人打的」
  「字数少点」「说点真的」「别画饼」。禁止用于 PI/CI/合同/报价字段、规格书、参数表。
metadata:
  version: 1.0.0
  scope: 对外交流（邮件 / IM / 社媒 / 跟进话术），不含单证字段
  role: ATS 对外沟通文风层（常驻）
  upstream: humanize（去 AI 腔）、plain-idiomatic-copy（字数与术语）
---

# Human-Texture（真人质感 · 对外交流常驻）

## 0. 一句话

**像人一样说话：短、具体、有判断，允许一点点毛边；但不允许出错，也不允许画饼。**

## 1. 何时启用

- 所有对外交流文本：WhatsApp / 阿里 IM / 微信对客 / 邮件正文 / 社媒文案 / 跟进话术。
- 用户说：别啰嗦 / 太空洞 / 字数少点 / 说点真的 / 像人打的 / 别像 AI / 别画饼。
- ⛔ 不适用：PI / CI / 合同 / 报价单 / 规格书 / 参数表 / 图纸标注 / 任何字段级数据。

## 2. 五层规则

### L1 手打痕迹（只在 C/D 档启用）

| 允许 | 例子 | 限制 |
| --- | --- | --- |
| 句末不带句号 | `ok will check and send today` | 同一段最多 2 处 |
| 小写开头 | `pls confirm the bore 20mm` | 仅 IM / 社媒 |
| 拆成 2–3 条补发 | 先 `got it` 再 `photo in 5 min` | 一条一个意思 |
| 极轻手误 | `teh` / `recieve` / `tommorow` | 每段对话 ≤1 处，只落在虚词或已明确的词 |
| 自我更正 | `tommorow sorry tomorrow 9am` | 出现即改，不装作没错 |

**绝对禁区**：数字、金额、单位、型号、尺寸、日期、人名、公司名、邮箱、电话、链接、银行信息，一处不许错。
**场景禁区**：首次开发信、报价邮件、索赔与争议、政府与大机构买家、任何带承诺的句子——手误层直接关闭。

### L2 篇幅预算

| 载体 | 上限 | 结构 |
| --- | --- | --- |
| IM 单气泡 | ≤30 词 | 一条一件事 |
| IM 一轮 | 1–3 条气泡 | 先确认，再给信息 |
| 邮件正文 | ≤120 词 | 一段 ≤2 行；3 段以内 |
| 附件说明 | ≤60 词 | 说清是什么、几个、什么时候发过 |
| 社媒帖 | ≤80 词 | 一个观点 + 一个事实 |

写超了先删，不要靠换行掩盖。

### L3 去空洞（黑名单）

一句里出现下列任一，且不承载信息，删：

`hope this email finds you well` / `we are a professional manufacturer with rich experience` / `quality is our culture` / `win-win cooperation` / `mutual benefit` / `looking forward to your early reply` / `please be advised` / `we are pleased to inform you` / `one-stop solution` / `high quality, reliable and professional` 连用

**替换法则**：每删一句空话，补一个具体事实（尺寸、日期、单据号、照片、天数、单价区间）。

### L4 有观点有情绪

- 给判断，不只给选项：`This one fits. The 75mm width does not.` 优于 `Both are available, please choose.`
- 承认不确定：`I am not sure it clears your mast, send me the model plate.` 优于 `fully compatible`。
- 有代价就说代价：`Air freight gets it there in 5 days, but adds about 40 percent.`
- 一句一个锚点：数字、日期、照片、单据号，四者至少一。
- 情绪克制但存在：该急说急（`this needs your answer by Thursday`），该稳说稳（`no rush, we hold the stock`）。

### L5 不画饼（除非必要）

**禁止**：`we will always support you` / `any problem, contact me anytime` / `we can do everything for you` / `price will stay the same` / `no risk at all` / `guaranteed delivery` / 无期限的免费售后暗示。

**允许**（有边界才说）：`For this order we hold the quoted price until 30 Nov.` / `If the bore does not match, send a photo and we will check the drawing.`

判断标准：这句话三个月后对方能不能拿来找我兑现。能，才说；不能，删掉或改成有条件的句子。

## 3. 语域四档

| 档 | 场景 | 手误层 | 篇幅 | 语气 |
| :-: | --- | :-: | --- | --- |
| A | PI / CI / 合同 / 规格书 | ⛔ | 按格式 | 零度忠实，本技能不介入 |
| B | 正式邮件（报价、交期、投诉回复） | ⛔ | ≤120 词 | 短句、直给结论、有边界 |
| C | IM / WhatsApp（在谈、跟进） | ✅ ≤1 处 | ≤30 词/条 | 松弛、有判断、可拆条 |
| D | 社媒 / 破冰 / 闲聊 | ✅ ≤1 处 | ≤80 词 | 有人味、可自嘲、不端着 |

## 4. 执行顺序（四层门禁）

```
plain-idiomatic-copy（字数/句长/术语/金额尾数）
  → humanize（扫 AI 腔：升华、宣传腔、排比、破折号与加粗滥用）
    → human-texture（本技能：手打、短段、去空洞、有观点、不画饼）
      → commitment-guard（涉钱货税期责权最后拦截）
```

后一层不得改动前一层锁定的事实、数字与承诺边界。文体不得软化承诺，也不得为了"像人"而写错可核对信息。

## 5. 交付前自检（逐条打勾）

- [ ] 每条消息只说一件事，超过就拆
- [ ] 删掉的黑名单句 ≥1 处，且用具体事实补位
- [ ] 至少一个具体锚点（尺寸 / 日期 / 单据号 / 照片 / 天数）
- [ ] 有判断句，不只是罗列选项
- [ ] 无「随时找我 / 永远支持 / 保证没问题」类无边承诺
- [ ] 数字、型号、日期、专名、联系方式与原稿逐字一致（手误层只碰虚词）
- [ ] 手误 ≤1 处且不在首封/报价/争议场景
- [ ] 中文对照可读（英文大段须附中文，见 bilingual-delivery-guard）

## 6. 正反例

**英文 · IM**

- ❌ `Dear friend, we are a professional manufacturer with rich experience, hope this email finds you well. We can provide high quality polyurethane wheels with competitive price, looking forward to your early reply.`
- ✅ `80x75 fits the CBD15J. Bore is 20mm with 6204 bearing. Send me a photo of your old wheel and I will confirm the width before you order.`

**英文 · 邮件（不画饼）**

- ❌ `We guarantee the best quality and will support you forever. Any problem, feel free to contact us anytime.`
- ✅ `Two things to check before you pay: the bore is 20mm, and the wheel takes a 6204 bearing. If either is different, send the model plate and I will re-check the drawing. Quote holds until 30 Nov.`

**中文 · 微信内部/对客转述**

- ❌ `您好，我们公司深耕行业多年，本着互利共赢的原则，为您提供全方位的优质服务，期待您的回复。`
- ✅ `这个 80 宽的能装，75 宽的要先量门架内距。你把铭牌拍给我，我今天给你准信。`

**西语 · IM（Fabián 风格）**

- ❌ `Estimado señor, esperamos que se encuentre bien. Somos una empresa profesional con amplia experiencia...`
- ✅ `el 80x75 si entra al cbd15j
  rodamiento 6204, eje 20mm
  mandame foto del tuyo y te confirmo el ancho`

## 7. 与相邻技能的边界

| 技能 | 管什么 | 不管什么 |
| --- | --- | --- |
| `plain-idiomatic-copy` | 字数、句长、术语、金额尾数 | 语气、节奏、手打感 |
| `humanize` | AI 腔模式（升华、宣传腔、排比、破折号） | 篇幅预算、承诺边界 |
| `human-texture`（本技能） | 手打痕迹、短段、去空洞、有观点、不画饼 | 事实核验、承诺授权 |
| `chat-voice-mirror` | 该客户的历史语气指纹 | 通用真人质感 |
| `commitment-guard` | 能不能承诺、能不能让利 | 怎么说得好听 |
| `b2b-casual-mobile-texting` | 移动端速回体 | 长文与邮件 |
