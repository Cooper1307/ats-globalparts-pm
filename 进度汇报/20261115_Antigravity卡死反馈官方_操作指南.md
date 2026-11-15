# 给 Google 官方反馈 Antigravity 卡死 bug — 操作指南

日期：2026-11-15
配套排查报告：`20261115_Antigravity卡死排查_软件还是网络.md`

## 一、走哪个渠道（结论）

**首选 App 内反馈表单**——直接发到 Antigravity 团队，而且能附诊断日志。Google 版主在开发者论坛里也是这么要求的：先走 App 内反馈，别只在论坛发帖。

- **渠道 A（首选）**：Antigravity App → 设置 → Miscellaneous（杂项）→ Feedback，打开反馈表单提交。
  - 官方设置文档路径：`Settings → Miscellaneous → Feedback`
  - 该表单可附 diagnostic logs（诊断日志）
  - 注意：本机版本 2.32.1，已远高于 2.15.0（那个版本修过「附大日志时反馈发送失败」的 bug），所以附日志没问题
- **渠道 B（补充，可选）**：Google AI Developers Forum 的 Antigravity 板块
  - https://discuss.ai.google.dev/c/antigravity/64
  - 版主常问：操作系统、Antigravity 版本、出问题对话的 trajectory ID、精确报错文字、消息下方的 error ID
  - 论坛帖适合描述现象、找同路人；真正进研发流程靠渠道 A

## 二、提交前要准备的 4 项

| 项 | 值 | 来源 |
|---|---|---|
| Antigravity 版本 | **2.32.1**（ProductVer 2.32.1.0） | 本机 exe 版本信息，已查好 |
| 操作系统 | **Windows 11 Pro** | 已查好 |
| 精确报错原文 | `Agent state server failed to send update ... internal: marshal message: string field contains invalid UTF-8` | 日志 language_server.log，已查好 |
| 出问题对话的 ID | 见日志里反复出现的 3 个会话（下方） | 已查好，可能需换成 trajectory ID |

**你需要自己补的**：App 里 Feedback 表单会自动带诊断日志，勾选/确认附上；另外把「出错那一刻的对话」的 trajectory ID 找出来填进去（见第三节）。

## 三、关于 trajectory ID 怎么找

论坛版主要的是 **trajectory ID**（失败对话的轨迹号），它跟日志里的会话 ID 不完全是一回事，最稳的取法：

1. 打开那个会卡死的对话。
2. 界面里找 **Feedback / 反馈** 按钮（对话或消息附近），点它通常会自动把当前对话的 trajectory 信息带进反馈。
3. 或者在消息出错处下方看有没有 **error ID / request ID**，一并复制。
4. 如果找不到，就直接走 App 内 Feedback 并在当前出问题的对话里提交——表单会把上下文带上，比手填 ID 更可靠。

日志里反复刷编码错误的 3 个会话（供定位，非 trajectory ID）：
- `54a79f1e-c28f-43f0-8496-257cd9a7f86c`
- `e6ed5a2b-3823-4bca-8408-9ad82749c015`
- `f650828e-b5e8-4950-b643-3b8d00b0528c`

## 四、可直接复制的反馈正文（英文）

```
[Bug] Agent UI freezes — state update server repeatedly fails with "marshal message: string field contains invalid UTF-8"

Summary:
The Antigravity IDE UI becomes unresponsive / stops streaming agent progress. Root cause in logs is the local agent state service failing to marshal messages because they contain invalid UTF-8, retrying ~once per second.

Environment:
- Antigravity IDE 2.32.1 (ProductVer 2.32.1.0)
- Windows 11 Pro

Error (exact, from %APPDATA%\Antigravity\logs\language_server.log):
ERROR: logging before google.Init: W... agent_state_server.go:132] Agent state server failed to send update to conversation <id>, subscriber <id>: internal: marshal message: string field contains invalid UTF-8

Frequency / impact:
- 411 occurrences between 19:22 and 19:30 (~1/sec), affecting 3 conversations.
- The user-facing symptom is the chat freezing / spinner / no progress updates, while all 22 Antigravity processes stay Responding=True.

What I already ruled out:
- Not a network issue: no 400 region errors, no connection resets, no crashes in the log.
- Happens in the local state-push path (agent_state_server.go:132), before anything reaches the network.

Steps to reproduce:
(please fill in: what you were doing right before it froze — e.g. after a tool output containing non-ASCII/Chinese text)

Attachments:
- Diagnostic logs included via this in-app feedback form.
- conversation / trajectory ID of the failing chat: (please fill in)
```

## 五、提交后的动作

- 提交后如拿到 issue/工单号，记到本文件便于跟进。
- 论坛也发一帖（渠道 B），标题带上版本号，方便搜索到同问题的人。
- 官方回复后把解决版本更新到排查报告。
