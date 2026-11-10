---
name: humanize
description: |
  去除文本中的 AI 生成痕迹，让文字读起来像真人写的。基于维基百科 "Signs of AI writing"
  （WikiProject AI Cleanup 维护）与 blader/humanizer、0xtresser/cn-humanizer 的规约，
  检测并修复：夸大的意义升华、宣传腔、以 -ing 结尾的肤浅分析、模糊归因、破折号/加粗/Emoji 滥用、
  三段式排比、AI 高频词（delve / crucial / pivotal / testament）、否定式排比、填充短语与过度对冲、
  空洞正能量结尾。触发场景：审阅或改写对外邮件、商品文案、SOP、公众号/社媒文稿等需要"去 AI 味"
  的文本；也用于交付前对人类化改写结果做反 AI 痕迹终检。
metadata:
  version: 2.5.1
  source: blader/humanizer · 0xtresser/cn-humanizer · Wikipedia:Signs of AI writing
  license: MIT
---

# Humanize（去 AI 写作文风）

把 AI 生成文本改写成自然、有人味、有观点的文字。**去 AI 味只做一半**——干净但没有灵魂的文字，和 AI 生成的一样明显。

## 1. 何时启用

- 用户要求「去 AI 味 / 人性化 / 改得像人写的 / 润色得更自然」；
- 审阅或改写**对外**文本（商务邮件、商品文案、SOP、社媒文稿）；
- 交付前对改写结果做**终检**（还有哪些地方一眼看着像 AI）。

## 2. 路由：按语言取用参考文件

| 文本语言 | 加载文件 |
| --- | --- |
| 中文 | `humanizer-zh.md` |

本工作区（atsglobalparts 独立站）对外产出**只有中文**，故**只加载 `humanizer-zh.md`**；
英文参考 `humanizer-en.md` 已移出本技能目录归档（见 `定稿/历史plan/skills_backup/`），不在默认加载路径内。

`read_file` 取 `humanizer-zh.md`，按其中的**完整模式清单**逐条扫描与改写。该文件是上游 MIT 原文，保留其 frontmatter 作为出处凭证，不要改写其内容。

## 3. 核心流程

1. **先读输入**，识别所有命中的 AI 模式，不要急着改写。
2. **逐段重写**：保留原意、匹配目标语调（正式 / 随意 / 技术）。
3. **注入灵魂**（比去痕迹更容易被忽略）：
   - 有观点，别只做中性陈述；
   - 长短句交替，打破匀速节奏；
   - 承认复杂与不确定，「impressive but also unsettling」优于「impressive」；
   - 用「我」——第一人称不是不专业，是诚实；
   - 允许一点毛边：跑题、插叙、没想透的念头，都有人味。
4. **反 AI 终检**：自问「下面这段为什么一眼看着是 AI 写的？」列出剩余痕迹，再问「现在让它不那么明显是 AI 写的」，据此改出终稿。

## 4. 输出格式

1. 初稿改写
2. 「为什么一眼看着像 AI 写的」（简短 bullet，列剩余痕迹）
3. 终稿
4. 改动摘要（可选，有帮助时才附）

## 5. 与相邻技能的边界

- **`casual-social-texting`**：短消息网聊体，只取本技能中「去升华 / 去机械排比 / 长短句突发度」三条，不用整套长文规约。
- **`b2b-casual-mobile-texting`**：买家短气泡商务速回，同理。
- 单证、PI、CI 等**字段级数据**不适用本技能——那是零度忠实问题，见 `rules/project_rules.md`，改一字即失真。
