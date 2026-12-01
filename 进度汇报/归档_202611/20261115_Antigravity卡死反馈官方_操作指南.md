# 给 Google 官方反馈 Antigravity 卡死 bug — 操作指南

日期：2026-11-15
配套排查报告：`20261115_Antigravity卡死排查_软件还是网络.md`

## 一、走哪个渠道（结论）

**首选 App 内反馈表单**——直接发到 Antigravity 团队，而且能附诊断日志。Google 版主在开发者论坛里也是这么要求的：先走 App 内反馈，别只在论坛发帖。

- **渠道 A（首选，入口已修正）**：打开 Antigravity 后，看**窗口右上角**，点 **Feedback 图标**（对话气泡样式的图标），在弹出菜单里选 **Report Issue...**，即打开反馈表单。
  - 官方版主原话：`navigating to the top-right corner of the interface, clicking the Feedback icon, and selecting Report Issue`
  - 出处：Google AI Developers Forum，Antigravity 版主 Abhijit_Pramanik，2026-03-10（帖子 `Workflow not working` 第 6 楼）
  - 之前写的 `设置 → 杂项 → Feedback` 在 2.32.1 里不一定看得到，以右上角图标为准
  - 该表单可附 diagnostic logs（诊断日志）；本机 2.32.1 已远高于 2.15.0（那版修过「附大日志发送失败」），附日志没问题
- **渠道 B（补充，可选）**：Google AI Developers Forum 的 Antigravity 板块，直接发帖粘贴正文
  - 发帖入口：https://discuss.ai.google.dev/c/antigravity/64 （点 New Topic）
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

## 四、可直接复制的反馈正文（英文，无占位符，整段复制即可）

发帖标题（Title）：

```
[Bug] UI freezes — agent_state_server.go:132 repeatedly fails: "marshal message: string field contains invalid UTF-8"
```

正文（Body，从下面第一行到最后一行整段复制）：

```
SUMMARY
The Antigravity IDE UI intermittently freezes: chat stops streaming agent progress, shows a spinner, and messages do not update. All Antigravity processes remain alive and responding, so this is not a crash. The local agent state service fails to marshal its status-update messages because they contain invalid UTF-8, and retries about once per second.

ENVIRONMENT
- Antigravity IDE 2.32.1 (ProductVer 2.32.1.0)
- Windows 11 Pro
- Date of occurrence: 2026-11-15

EXACT ERROR (from %APPDATA%\Antigravity\logs\language_server.log)
ERROR: logging before google.Init: W1115 agent_state_server.go:132] Agent state server failed to send update to conversation <id>, subscriber <id>: internal: marshal message: string field contains invalid UTF-8

FREQUENCY / IMPACT
- 411 occurrences between 19:22 and 19:30 (about 1 per second), across 3 conversations.
- Affected conversation IDs seen in the log:
  - 54a79f1e-c28f-43f0-8496-257cd9a7f86c
  - e6ed5a2b-3823-4bca-8408-9ad82749c015
  - f650828e-b5e8-4950-b643-3b8d00b0528c
- User-facing symptom: chat freezes / spinner / no progress updates while the app stays responsive.

WHAT I ALREADY RULED OUT
- Not a network problem: no HTTP 400 region errors, no connection resets, no crashes in the log.
- The failure is in the local state-push path (agent_state_server.go:132), before anything reaches the network.
- All 22 Antigravity processes showed Responding=True with normal CPU/memory.

STEPS TO REPRODUCE
Open a conversation and let the agent run a task that produces tool output or non-ASCII/Chinese text; the UI then stops updating and the above error repeats in the log. (If you have a more deterministic trigger, add it here.)

EXPECTED VS ACTUAL
- Expected: agent progress streams into the chat continuously.
- Actual: progress updates fail to marshal and the chat appears frozen.

ATTACHMENTS
- Diagnostic logs attached via this in-app feedback form (please include language_server.log).
- conversation / trajectory IDs of the failing chats are listed above.
```

> 说明：`STEPS TO REPRODUCE` 里最后那句 `(If you have a more deterministic trigger, add it here.)` 是唯一一处可选补充——不补也能提交，官方接受。若你能想起「卡死前正在做什么」，把它替换进去会更利于复现；不想动就直接整段粘贴。

## 五、提交后的动作

- 提交后如拿到 issue/工单号，记到本文件便于跟进。
- 论坛也发一帖（渠道 B），标题带上版本号，方便搜索到同问题的人。
- 官方回复后把解决版本更新到排查报告。
