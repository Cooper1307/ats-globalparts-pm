# 工作区大扫除三坑：add -A 误吞保护区、KEEP 漏脚本输出、gc 被检查点钉住

- id: git-add-all-and-archive-keep-pitfall
- tags: git, 归档, 清理, 排坑
- 日期: 2026-12-01 实测，同日录入

## 问题场景
2026-12-01 工作区轻量化清理时连踩三个坑，前两个当场纠正、第三个查证后按预期放弃：

1. **`git add -A` 误吞 `(4)` 目录**：清理提交时顺手 `git add -A && git commit`，结果把未跟踪、未 ignore 的 `ats-globalparts-pm (4)/`（硬约束 13 只读评估区）825 个文件一起提交进本地库。万幸还没 push，`git reset --soft HEAD^` + 取消暂存该目录后重新精确提交，远端没受污染。
2. **归档脚本 KEEP 漏了"脚本固定输出路径"**：`tools/checks/archive_old_reports.py` 默认把 14 天前的日记挪进 `归档_YYYYMM/`，但 KEEP 白名单只挡"文档被引用"，没挡"脚本会往这个路径写"——`tools/verify_prelaunch_suite.py:17` 的 `OUT` 硬编码写 `进度汇报/20261116_九项测试预跑数据.json`，一归档九项测试下次跑完文件就落错位置。
3. **`git gc --prune=now` 回收不全**：`.git` 151 MB 里约 48 MB 被 `refs/agents/*/checkpoints/turn/N` 这类 Agent 宿主会话检查点 ref 钉住（它们曾整树快照过 `(4)`）。这些 ref 是工具运行态，删了会破坏会话恢复能力，所以那 48 MB 回收不了，属预期。

## 用过的壳
- 工作区里只要存在"未跟踪但绝不能入库"的目录（当前是 `(4)`），**禁止 `git add -A`**，一律显式列文件/目录提交；提交前 `git status --short` 数一遍待提交项，和心里预期不符就停。
- KEEP 白名单判断标准从"有没有被引用"扩成两条：① 被活文档引用 ② **被任何脚本的写路径（输出/OUT/目标文件）硬编码指向**。补了 `20261116_九项测试预跑数据.json`（脚本 OUT）与 `20261116_九项测试本机预跑报告.md`（AGENTS.md 点名）两项。
- 跑 `git gc` 前先 `git for-each-ref refs/agents/ | wc -l` 心里有数：回收上限 = 总大小 − 检查点钉住的量，别按"全回收"预期汇报。

## 效果证据
2026-12-01：误提交在 push 前 reset 救回，重提的 `1fa3f85` 只含 23 个正确文件，`git ls-files | grep -c "globalparts-pm (4)"` = 0；KEEP 补全后 `--dry` 预览从 19 份降到 17 份、两份关键文件留在原地；`git gc --prune=now` 实际把 151 MB 降到 63 MB（双 pack 合并 + 19 MB 孤儿 zip blob 清掉）。归档后 00_阅读索引 141 条路径复验 0 断链。

## 复用条件
任何一轮要动 `进度汇报/`、做 git 提交、或跑 `git gc` 的清理任务都适用。核心是第 1 条：`(4)` 这类"存在但绝不入库"的未跟踪目录在一天，`add -A` 就禁用一天。硬约束 13 撤掉那天，这条自动失效。
