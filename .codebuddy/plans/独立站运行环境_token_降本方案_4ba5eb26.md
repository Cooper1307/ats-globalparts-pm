---
name: 独立站运行环境 token 降本方案
overview: 以 token 开销为核心目标，对 02_独立站 工作区运行环境（.codebuddy 配置、常驻技能、记忆库、历史产物）做瘦身与治理，每轮会话 recurring token 削减约 10–13K（≈40–50KB），且不降低输出质量与响应时效。跨项目记忆泄漏（平台级、无法靠改本目录削减注入量）以硬边界 + 平台反馈处理。
todos:
  - id: trim-humanize
    content: 读 humanize/SKILL.md 后移除英文版常驻加载并压缩 humanizer-zh.md
    status: completed
  - id: consolidate-config
    content: 重写 CODEBUDDY.md 去重并加固跨项目记忆硬边界，精简两个 rules 文件
    status: completed
    dependencies:
      - trim-humanize
  - id: platform-feedback
    content: 产出「记忆按项目作用域检索」平台反馈建议文档到 进度汇报/
    status: completed
    dependencies:
      - consolidate-config
  - id: archive-runtime
    content: 把 plans/ 11 个历史 plan 与临时 csv 移入 定稿/历史plan/
    status: completed
  - id: section-anchors
    content: 为 implementation.md/工程线.md/工作流.md 加锚点与按需只读约定
    status: completed
---

## 用户需求

以 token 开销优化为核心目标，对「02_独立站」工作区及其 AI 运行环境（`.codebuddy` 配置、常驻技能、本地记忆、历史产物）做顶层设计与落地，削减每轮会话的 recurring token 消耗，同时不降低输出质量与响应时效。

## 现状与已裁定范围

- **最大浪费源是跨项目记忆泄漏**：平台按全局语义检索，把 13 条属于剧本/外贸/4PX/三菱等其它项目的记忆注入了本独立站会话（实体存于其它项目 memory 目录）。这部分注入量无法靠改本工作区文件削减。用户裁定：在本工作区加硬边界（不引用、不套用跨项目记忆）+ 附一份给平台的「按项目作用域检索记忆」反馈建议，不削减注入量本身。
- **本工作区本地记忆（MEMORY.md 8 条）已精简，无关。**
- **可削减的常驻开销**：
- `skills/humanize/humanizer-en.md` ≈28KB：独立站只产中文，英文版每轮白加载。
- `CODEBUDDY.md`(5.9KB)+`rules/人和助手怎么配合.md`(3.2KB)+`rules/工具与平台边界.md`(3.7KB) ≈12.8KB：三者导航/红线/工作方式大量重叠，每轮重复注入。
- `plans/` 11 个历史 plan ≈112KB + `ats-nonexistent-test-20261107.csv`：非运行必需，塞在运行目录。
- `humanizer-zh.md`(19KB)：常驻但可压缩为「判定点+外链细节」。

## 核心特性

- 常驻技能按项目语种裁剪（独立站只加载中文 humanize 参考）。
- 配置层收敛为单一索引 + 边界，消除三文件重复注入。
- 跨项目记忆在本工作区被显式排除，杜绝误用与边界冲突。
- 历史/临时产物移出运行目录（保留不删）。
- 大文件加分节锚点与按需读取约定，降低单次读取 token。

## 技术栈与方案性质

本任务不涉及应用框架或代码改写，全部为**运行环境配置治理（Markdown / 技能清单 / 目录归整）**。核心策略是「量化→裁剪→去重→加固边界→归档」，在不删除任何功能性规则的前提下压减每轮 recurring 上下文。

## 实施方法

1. **常驻技能语种裁剪**：独立站对外产出只有中文。先读 `skills/humanize/SKILL.md` 确认加载关系，再将 `humanizer-en.md` 从常驻加载路径移除（移出技能目录或改为不默认读取），仅保留 `humanizer-zh.md`；对 `humanizer-zh.md` 做压缩——保留「触发判定 + 硬规则清单」，把长示例外链/折叠，预计再省数 KB。这是单点最大、零质量损失的收益（≈7–9K token/轮）。
2. **配置层去重**：以 `CODEBUDDY.md` 作为唯一「索引 + 边界」入口，把两个 rules 文件里与 CODEBUDDY.md 重复的导航/红线/配合规矩收敛掉，rules 只留不可替代的操作细则（如网页后台必须人点、存盘路径）。目标把「项目说明+规则」每轮注入从 ≈16KB 压到 ≈9KB（≈1.5K token/轮）。
3. **跨项目记忆硬边界**：在 `CODEBUDDY.md` 的「边界」段加硬规则——本工作区只认本地 `memory/` 下 8 条记忆；系统注入的跨项目全局记忆（剧本/外贸/4PX/三菱/国别定价等）一律不引用、不作依据、不套用到独立站。产出一份给平台的反馈建议文档（建议记忆检索按当前项目作用域隔离）。此举不削减注入量，但消除误用风险与边界冲突，反而提升质量。
4. **历史产物归整**：把 `plans/` 11 个历史 plan 与根目录 `ats-nonexistent-test-20261107.csv` 移出运行目录到 `定稿/历史plan/`（保留不删），减少目录噪音与误读。
5. **大文件分节 + 读取约定**：给 `implementation.md`/`工程线.md`/`工作流.md` 加 YAML 前置锚点与目录，并在文件头写明「跨会话续接按需只读当前节」，把整文件全量灌入改为定向读取。

## 性能与可靠性

- **收益估算（每轮 recurring）**：humanize 英文版移除 ≈28KB + zh 压缩 ≈5KB + 配置去重 ≈5KB ≈ 38KB（≈10–13K token/轮）；一次性清理运行目录 ≈112KB+。
- **质量/时效保障**：humanize 对中文产出行为不变；规则是合并而非删除，功能语义完整；记忆边界只排除外来项、不删本地项；归档=移动不删除，可回退。
- **避免回归**：所有改动保留原文意图，rules 内容不得丢失；humanize 裁剪后需验证中文 humanize 仍被触发。

## 架构与目录结构

```
d:\MyData\projects\02_独立站\
├── .codebuddy/
│   ├── CODEBUDDY.md                          # [MODIFY] 收敛为唯一索引+边界；加跨项目记忆硬排除规则；去重 rules 内容
│   ├── rules/
│   │   ├── 人和助手怎么配合.md                # [MODIFY] 删除与 CODEBUDDY.md 重复段落，仅留操作细则
│   │   └── 工具与平台边界.md                  # [MODIFY] 同上，去重
│   ├── skills/humanize/
│   │   ├── SKILL.md                          # [MODIFY] 改为只默认加载 humanizer-zh.md，移除英文版加载
│   │   ├── humanizer-zh.md                   # [MODIFY] 压缩为判定点+外链，保留硬规则
│   │   └── humanizer-en.md                   # [MOVE]   移出常驻技能目录（独立站用不到）
│   └── plans/                                # [MOVE]   11 个历史 plan 整体迁出到 定稿/历史plan/
├── ats-nonexistent-test-20261107.csv         # [MOVE]   移出运行根目录到 定稿/历史plan/
├── 定稿/历史plan/                             # [NEW]    归整目标目录（新建）
├── implementation.md                         # [MODIFY] 加 YAML 锚点+目录+按需只读约定
├── 工程线.md                                  # [MODIFY] 同上
├── 工作流.md                                  # [MODIFY] 同上
└── 进度汇报/
    └── 平台反馈_记忆按项目作用域检索_20261108.md  # [NEW] 给平台的反馈建议文档
```