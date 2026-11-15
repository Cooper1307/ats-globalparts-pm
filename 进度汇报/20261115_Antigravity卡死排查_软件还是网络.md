# Antigravity 卡死排查：软件还是网络

日期：2026-11-15 19:30
问题：用户反馈 Antigravity「容易卡死」，判断是软件缺陷还是网络问题。

## 结论（先说结果）

**当前这一刻没卡死，和网络无关，是 Antigravity 软件自身的问题。**

- 22 个进程全部有响应，内存最高 205MB、CPU 都不高，没有卡住或资源耗尽迹象。
- 网络层干净：之前那个 Google 400「地区不支持」错误现在是 0 条——说明代理/TUN 路线生效了，网络这条路已经通了。连接重置 0、真的超时 1 条、程序崩溃 0。
- 真凶在软件内部：日志里 625 行有 411 行是同一条错误——本地状态服务往界面推消息时「打包失败」，原因是消息里混进了不合法的字符编码（invalid UTF-8）。从 19:22 到 19:30 每秒重试一次，涉及 3 个会话。

## 证据

| 检查项 | 结果 | 说明 |
|---|---|---|
| 进程响应 | 22/22 Responding=True | 当前没卡 |
| 内存/CPU | 最高 205MB，CPU < 41s | 正常，非资源耗尽 |
| 网络 400 地区错误 | 0 条 | 代理生效，地区问题已解决 |
| 连接重置 / fetch 失败 | 0 条 | 网络稳定 |
| 真超时 | 1 条（网格路由探测） | 偶发，无害 |
| 程序崩溃/panic | 0 条 | 没崩 |
| **本地消息编码错误** | **411 条** | **agent_state_server.go:132，marshal invalid UTF-8，每秒重试** |

日志位置：`C:\Users\Lenovo\AppData\Roaming\Antigravity\logs\language_server.log`

## 这条错误是什么意思（大白话）

Antigravity 内部有一个「汇报员」，负责把 AI 思考的进度实时推送到界面上。它每次汇报前要把消息打包好再送出去。现在消息里混进了一段坏字符（多半是某个工具输出或模型返回的文本编码不对），每次打包都失败，于是它不停地重试、刷日志。界面收不到正常汇报，表现就是「卡住不动、转圈、消息不更新」——看起来像死机，其实程序活着，只是汇报机制卡住了。

这是 Google Antigravity 这版程序的缺陷，不是我们这边配置或网络能修的。

## 建议怎么办

1. **卡住时先等或重开会话**：很可能是某一次对话里的坏字符触发的。关掉出问题的那个会话、新开一个，通常能恢复。
2. **彻底卡死就重启进程**：任务管理器结束 Antigravity 相关进程后重开。
3. **网络不用再折腾**：代理已经生效，地区错误没有了，继续调代理解决不了这个卡死。
4. **跟进官方修复**：这是 Antigravity 软件 bug，等 Google 更新版本。遇到可复现的触发场景（比如某种操作后必卡），记下来反馈给官方。
5. **别在坏会话里反复发消息**：越触发坏字符，重试刷得越多，越卡。换新会话最省事。

## 复查命令（下次再卡时照跑）

进程状态：
```
Get-Process | Where-Object { $_.ProcessName -match 'Antigravity' } | Select-Object Id,StartTime,CPU,WorkingSet64,Responding
```
错误统计（看 invalid UTF-8 是不是还在涨）：
```
Select-String -Path 'C:\Users\Lenovo\AppData\Roaming\Antigravity\logs\language_server.log' -Pattern 'invalid UTF-8' | Measure-Object
```
