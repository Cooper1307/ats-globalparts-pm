# 壳资产（经验库/rules/脚本）必须入 git 随仓库走，否则云端 AI 查不到

- id: shell-assets-must-travel-with-repo
- tags: 壳, 经验库, gitignore, 多AI分工
- 日期: 2026-11-16

## 问题场景
工作区里给 AI 用的经验库、规则、脚本被 `.gitignore` 当"运行态"排除了。本机 IDE 里看着一切正常，但 Antigravity、AI Studio、Accio Work 这类**云端 AI 是从 GitHub 拉仓库干活的**，拉到的代码里根本没有这些文件——rules 里写"动手前先查经验库"，它们在云端查了个空，红线口径（金额写法、禁绝对化表述等）一条都传不到执行端。

## 用过的壳
1. `.gitignore`：把 `.codebuddy/memory/` 从"Agent 运行态不入库"段摘出来，并在原注释处写清改判原因（经验要跨任务、跨 AI 复用，必须随仓库走）+ 入库前已逐文件核过无口令、无个人手机号。
2. `AGENTS.md` 开工先读第 8 条：`.codebuddy/memory/` 壳经验库，动手前先跑 `python tools/checks/search_shell_memory.py <关键词>`，对外文案/金额单证/装工具/跑构建前必查。
3. `操作指南/20261115_原型续作指令_给AIStudio.md` 第一轮读档清单插入一步：读 `.codebuddy/memory/_索引.md`。AI Studio 不 clone 仓库、走整仓导入，所以靠指令带它进去。

## 效果证据
2026-11-16 本轮实测：改前 `git check-ignore` 确认 9 个经验文件全被排除、`git ls-files` 查不到；改后 `git status` 出现 `?? .codebuddy/memory/`，已提交推送（提交 5b5112e、e2dcfd4）。检索脚本在新壳（VS Code + Claude Code + magpie）里跑通，搜"金额"命中 2 条并给出四要素行号——同一套 `tools/` 脚本换壳无需改动即可用，印证"壳资产与具体 AI 工具解耦"。

## 复用条件
适用于：任何判断"这个目录该不该进 git"——只要它的内容是**给 AI 或跨设备复用的做法与口径**，就入库；只有真正的机器本地状态（挂钩队列、会话临时态、`.local.` 配置、含密钥的文件）才排除。
不适用：`env/.env.local`、`uploads/`、含口令的 wp-config 等仍必须排除（AGENTS.md 红线 6）。入库前先跑一遍敏感词扫描（password、密钥、token、11 位连续手机号），确认无命中再提交。
