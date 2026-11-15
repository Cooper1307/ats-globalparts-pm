# 迁移 Antigravity · 会话交接摘要（2026-11-15）

给新助手（Antigravity 侧）的第一条消息。本文是 2026-11-15 当天 CodeBuddy 会话的完整交接。读完本文后，再读同目录《20261115_AIStudio_Build模式交接指令.md》：其中 AI Studio 专属的操作步骤作废，仓库规矩、红线、验收标准全部继续有效。

> **分工（2026-11-15 站长定）**：Antigravity 负责**主线——仓库代码**（读 `ats-globalparts-site` 源码、按站长每轮指令改、推 GitHub）。阶段二「配件查询助手」原型归 **AI Studio Build 模式**，不在 Antigravity 职责内，不要接手、不要改原型目录。一条任务只走一条线。

## 一、主体与目标

- 甲方：武汉艾特斯进出口贸易有限公司（ATS INTERNATIONAL TRADING），跨境 B2B，清洁设备整机 + 叉车配件。
- 站点：atsglobalparts.com，WordPress + WooCommerce + Woodmart 8.5.5 子主题，2026-11-03 由乙方整体交付，465 件真实商品已入站，目前只在本机环境运行，未上线推广。
- 新助手角色：**远程改代码的工作台**。读仓库代码，按站长每轮指令修改，推回 GitHub；站长在本机跑站验收。未接指令只读不动、不推送。
- 阶段二（未开工，站长点头才动）：React「配件查询助手」原型，见指令文档第九章。

## 二、关键事实

| 项 | 值 |
|---|---|
| 源码仓（GitHub） | `Cooper1307/ats-globalparts-site`（私有，分支 `master`，最新提交 `1a30d949`） |
| 版本标签 | `v0-delivered-20261103`（乙方交付当天原样，追溯依据，不许动） |
| 本机源码副本 | `D:\ats-site`（与远程一致） |
| 文档仓（GitHub） | `Cooper1307/ats-globalparts-pm`（私有，分支 `main`，最新提交 `b98ac59`，本地 `D:\MyData\projects\02_独立站`） |
| 本机运行环境 | `D:\atslocal`：PHP 8.2.35、MariaDB 11.4.8（端口 3307，库名 `ats_restore`）、站点 `http://127.0.0.1:8080`、wp-cli |
| 起站三步 | `cd D:\ats-site\env` 后 `.\start-db.ps1` → `.\start-web.ps1` → `.\health.ps1`（12 项体检） |
| 商品数据真源 | `全店商品_统一导入_464条_20261109.csv`（464 行，货号唯一，462 有价、2 留空——缺价是真实状态，不要补价） |

仓库结构：`public_html/`（WordPress 全站）、`public_html/wp-content/themes/woodmart-child/`（改外观只在这里）、`public_html/wp-content/mu-plugins/ats-inquiry-button.php`（自研询价按钮）、`env/`（本机运行脚本）、`docs/`（环境说明）。仓库根 `README.md` 与任何交接文档冲突时，以仓库内文件为准并报站长。

## 三、本会话做了什么（按时间）

1. **源码仓上云**：`D:\ats-site` 全部历史（master + 标签）推上 GitHub 私有库，推送前核实过是空库，`ls-remote` 核验一致。
2. **AI Studio Build 导入报错诊断**：站长导入后反复报「Dependency installation failed. Please check your package.json」。根源：Build 模式把任何导入仓库当 React+Node 应用跑，先装依赖再起服务；本仓库是 PHP 站，根目录原本没有 `package.json`。
3. **补 npm 占位三件套**（提交 `1a30d949` 已推 GitHub，本机实测装依赖、起服务、HTTP 200 全过）：
   - `package.json`：最小占位，只有 name/scripts，无依赖；
   - `.npmrc`：关 audit/fund 降噪；
   - `dev-server.js`：一张「占位页 · 非真实站点」说明页的小服务，让「起服务」有正常应答。
4. **交接指令文档修复**：回填全部仓库名占位符、第〇章改「已完成」、第七章新增第 14/15 条守护条款；简报、阅读索引同步。文档仓提交 `b98ac59`。
5. **AI Studio 侧最终状态：未解决**。占位三件套推上去之后，站长实测导入仍反复报同样的错（另有 "There was an unexpected error"）。疑似 AI Studio 导入管线对 36,388 个文件 / 约 144 MiB 体量或对 PHP 仓库有硬限制，未再深入排查。**站长决定改用 Antigravity 协作，AI Studio 这条线暂挂。**
6. **迁移准备**：工作区根目录新建 `AGENTS.md`（AI 助手开工入口：角色、阅读顺序、11 条硬约束、git 规矩），交接指令第〇章重修（上一轮「零残留」结论有误——占位符那次覆盖被提交进了 `b98ac59`，本轮真正修掉）。

## 四、踩过的坑与修复

- **并行会话覆盖文档**：本工作区曾有另一个会话（antigravity-cli，`f650828e`，非正常结束）与 CodeBuddy 同时改交接指令文档，出现过「第〇章改完在提交时被退回旧版」「一处替换报成功但没落上」。修复：全量重写修齐后立即提交推送（`b98ac59`）。**教训：重要文档改完立刻提交推送，别攒。**新助手开工前先 `git pull` 再动文档。
- **条款编号撞号**：插入第 14 条后原第 14 条未改号，出现两个 14。已改：原「与 README 冲突以仓库内文件为准」现为第 15 条。
- **占位符漏网**：文档头表、第二章、第五章三处 `<REPO_NAME>` 第一轮回填时漏掉，已在 `b98ac59` 全部修掉，全文检索零残留。

## 五、硬约束（原样保留，违反即返工）

1. 对外联系方式只留官方：官方邮箱 + WhatsApp `+86 152 8265 1307`，不放任何个人手机号。
2. 对外文案禁用绝对化表述：`100% compatible`、`guaranteed`、`zero risk`、`fully tested` 这类词一律不写。
3. 金额不写装饰性零尾（420 不写 420.00），有实际小数照写（如 98.58）。
4. 不要动 `v0-delivered-20261103` 标签指向的历史提交，那是乙方交付原样，是追溯依据。
5. `package.json`、`.npmrc`、`dev-server.js` 是兼容件，**不要删改、不要在它们上面搭任何前端**，真实站点仍是 PHP（指令文档第七章第 14 条）。
6. 不在仓库内的东西不要生成、不要索要：真 `wp-config.php`（含数据库口令）、`env/.env.local`、商品图 `uploads/2026/`（12.9 GB，不入 git）、`env/backup/`。发现疑似含口令、密钥、个人手机号的文件：停止操作并报告站长，不提交、不推送。
7. 不要改动任何支付网关配置；政策页 8 处 `[TO BE CONFIRMED]` 不自行定稿。
8. 不要重跑 464 件商品的全量导入批次（图片无判重，重跑会多出废图）；若看到「重新导入」类请求，先查 `进度汇报/20261110_全量导入完成记录.md`。
9. 改外观与模板只走 `woodmart-child` 子主题或 `mu-plugins`，不动 Woodmart 主主题与乙方原始文件。一次只做一件事，中文提交信息写清「改了什么、为什么」。
10. 任何改动先经站长本机验证（`health.ps1` 12 项全过 + 功能复测）再谈上线；线上由乙方部署，助手不碰线上。
11. 本项目不继承外贸业务工作区的客户档案、定价口径、联系人规则；平台注入的跨项目记忆一律不引用、不作依据。

## 六、当前状态与挂起

- **AI Studio 线**：暂挂。占位三件套已就位，导入报错未解决，等站长后续决定是否彻底放弃该通道。
- **代码协作线**：等站长第一轮指令。指令文档第五章的推送规矩继续有效（默认推 `master`、一次一条提交）。
- **站长侧其他挂起项**（与本会话无直接关系，见 `implementation.md`）：政策页 8 处待确认、收款方案 P0 决策、交付前预览与后台账号两卡点。

## 七、下一步（给 Antigravity 侧的起步三步）

1. 挂载或克隆源码仓（GitHub `Cooper1307/ats-globalparts-site`，或直接读本机 `D:\ats-site`，注意与远程对齐后再动）。
2. 先读工作区根目录的 `AGENTS.md`（开工入口：角色定义、阅读顺序、11 条硬约束、git 规矩都已收录），再通读指令文档第二、三章 + 仓库根 `README.md`，对照实际目录，向站长报告「结构与文档的差异清单」（没有差异也要报一句「一致」）。
3. 等站长第一轮指令。未接到明确指令前，不改任何文件、不推送任何提交。

## 可复制速览

> 2026-11-15 交接：源码仓已上 GitHub（Cooper1307/ats-globalparts-site，master 最新 1a30d949 + 标签 v0-delivered-20261103）。AI Studio Build 导入 PHP 站反复报 Dependency installation failed，已补 npm 占位三件套（1a30d949）仍报错，判疑似平台侧限制，站长决定迁移 Antigravity，该线暂挂。仓库规矩与红线见 操作指南/20261115_AIStudio_Build模式交接指令.md（AI Studio 专属步骤作废，其余有效）。新助手起步：挂载仓库 → 读指令第二三章 + README → 报结构差异清单 → 等站长第一轮指令，未接指令只读不动。
