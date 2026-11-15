# 本机环境事实与误判教训

判断涉及存储、分区、目录联接、"删除有没有生效"时先读这份。以下都是 2026-11 实测踩出来的，不是推测。

## 1. C: 与 D: 是同一块物理 SSD 的两个分区

`UMIS RPJYJ512MKN1QWY` 512 GB，只有一块盘，4 个分区。C 约 200 GiB、D 约 275 GiB。

**教训**：2026-11-14 把 `C:\Users\Lenovo\.workbuddy`、`.accio` 迁到 `D:\AppData` 后，
C 分区不再报 ENOSPC，但**整机 IO 压力、发热、SSD 寿命一点没改善**——数据还在同一块盘上，
只是换了个目录。SSD 性能取决于**整盘剩余比例**，不是某个分区的剩余。
体检时务必用 `02-storage.ps1` 输出 `Physical disk count` 与 `WHOLE-DISK free`。

推论（写报告时用）：任何"C 盘腾出来了 = 电脑变快了"的说法都不成立；
要根治得减少整盘写入量、或把数据挪到**另一块物理盘**（外接/换盘），不是换分区。

## 2. 删除生效与否，必须用前后 FreeSpace 差值验证

**教训**：曾删除 `D:\MyData\Download\.tmp.driveupload` 共 9661 个文件、脚本报 "freed 38.61 GB"，
但 D 盘余量几乎没变（0.45 → 1.23 GB）。原因是该目录是 **Google 云端硬盘的上传硬链接缓存**：
删的是链接，数据块仍被真实文件引用，一个字节都没释放。

- 判断删除是否有效，只看**删除前后 `Win32_LogicalDisk.FreeSpace` 的差值**，不看删了多少文件/脚本报了多少 GB。
- 遇到"删了大目录但空间没变"，先怀疑硬链接/重解析点，不要立刻断言"有程序在狂写盘"。
- 曾用 `Get-Item <dir> -Force` 检查 `Attributes -band ReparsePoint` 来区分联结点与真实目录，
  这次检查确认 `D:\CDriveOffload` 是真实文件、删除后确实释放 5.99 GB。

## 3. 目录联接（junction）的删除边界

`C:\Users\Lenovo\.workbuddy` 与 `.accio` 现在是指向 `D:\AppData\<同名>` 的**目录联接**。

- 删联接只能用 `cmd /c rmdir <链接>`，**不带 `/s`** —— 只删链接，不动 D 上的数据。
- **严禁** `rmdir /s`、`Remove-Item -Recurse` 或任何递归删除：会沿联接进入目标，连带删掉 D 上的真实数据。
- 迁移时用 `New-Item -ItemType Junction` 建链接，用 `Get-Item` 的 `LinkType` / `Target` 校验。
- 本技能只读，**不做任何删除或建联接**；这条是防止用户在别的流程里误删的知识。

## 4. safe-delete 拦截层

本机存在拦截：PowerShell `Remove-Item` 单次影响文件数 >500 会被直接阻断
（`SAFE_DELETE_BULK_CONFIRM_REQUIRED`，不弹确认框）。

- 对本技能无影响（我们根本不删东西）。
- 但解释"为什么之前某些清理没生效"时会用到：当时只删掉了小目录，大批量的被拦下了。
- 绕过方式（.NET 直接删、`cmd rd`）会**永久删除、不走回收站、立即释放空间**——
  这类知识只用于解释历史，不在本技能的建议里推荐给用户对重要数据使用。

## 5. 勿动目录清单

| 路径 | 性质 |
|---|---|
| `D:\电脑管家迁移文件` | 内含**微信聊天记录搬家 / weixin / JianyingPro / qqlive**，是真实用户数据，不是垃圾 |
| `D:\ats*` / `D:\atslocal` | ats 测试环境（含 MySQL、站点、备份），用户明确"不要动" |
| `D:\MyData` | 项目与真实数据 |
| `D:\pagefile.sys` | 系统分页文件（约 28.66 GiB），不是可删垃圾 |
| `C:\Users\Lenovo\.workbuddy` / `.accio` | 目录联接，见第 3 条 |

曾误把 `D:\电脑管家迁移文件` 当"非核心大目录"举例，看内容后才发现是微信数据，差点删掉。
**判读任何目录性质前，先列顶层内容**，不要凭名字猜。

## 6. 温度与 SMART 常年读不到

`MSAcpi_ThermalZoneTemperature`、`MSStorageDriver_FailurePredictStatus` 均返回空。
消费级笔记本常不向 WMI 暴露传感器。空结果就是空结果 → 报告标 `不可用`，
写清"系统未暴露"，并给第三方工具选项（HWiNFO64 / Lenovo Vantage，需用户自行安装）。
**绝不填数值。** 用户越急着问"是不是过热"，越不能编。

## 7. 蓝屏证据的边界

近 30 天 BugCheck 1001 / Kernel-Power 41 / 6008 全为 0，`C:\Windows\Minidump` 无文件、
`MEMORY.DMP` 不存在 → 正确措辞是「近 30 天**无蓝屏证据**」。
不等于"从没蓝屏过"：dump 可能已被清理工具删除，或事件早于查询窗口。
也不要把应用崩溃、远控黑屏、程序无响应写成蓝屏；请用户回忆具体时间与是否见过蓝底白字界面。

## 8. Schannel 36871 不是断网也不是蓝屏

系统日志里成对高频出现的 `Schannel 36871` 是 **TLS 握手失败类告警**，
通常来自代理 / 证书链 / 中间人场景。它不代表网络不通，也不代表系统崩溃。
判断连通性只看 `ping` 的丢包率与 RTT。

## 9. 一次拉满 530 进程 / 全量事件日志会拖垮采集

进程取 Top 25、事件用 `-MaxEvents 25`、启动项取前 60，是刻意的限流。
输出被截断时**单独补跑对应分段脚本**，不要靠放大输出上限解决。

## 10. 关于外部技能检索（2026-11-14 结论）

准备阶段用 `find-skills` / `skill-finder` 做过分层检索：
本机内部目录**无任何 Windows 体检类技能**；公开库有 `windows-ops`、`system-diagnostics`、
`maintaining-windows-health`、`windows-perf` 等社区候选，但均为**未审核来源**，
且大多自带清理/改注册表/禁服务的写脚本。

用户明确选择**自建技能 + 纯只读诊断**，不安装、不引入任何外部代码。
这份结论已固化，后续体检**不要再重复检索或建议安装外部技能**。

## 11. 存放位置偏离说明

本技能放在项目级 `d:\MyData\projects\02_独立站\.codebuddy\skills\pc-health-diagnostics\`，
而非 `skill-creator` 文档默认的 `~/.accio/accounts/.../agent-core/skills/`。
理由：本机现有 7 个技能全部在项目级目录且能被 `use_skill` 正常加载，
用户未要求跨 agent 共享；遵循既有约定可避免"技能写好了却加载不到"。
