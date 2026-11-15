# 本机基线（2026-11-14 实测快照）

> **这是历史值，不是当前值。** 每轮体检必须重新采集；本文件只用于判断"这次比上次更差还是更好"，以及核对配置是否变了（例如换了盘、加了内存）。
> 引用时必须写明「2026-11-14 基线」，不得当作本轮实测数据。

## 采集口径

由 `scripts/00-collect-all.ps1` 采集，Windows PowerShell 5.1 原生只读 cmdlet。
当日另有两次复核（技能脚本实跑），数值略有波动，属进程/缓存瞬时变化，不是配置变更。

## 硬件配置

| 项 | 基线值 |
|---|---|
| 机型 | LENOVO 82SN，x64 |
| 主板 | `LNVNB161216` |
| BIOS | `J4CN36WW`，发布日期 2022-12-29（**近 4 年未更新**） |
| CPU | AMD Ryzen 7 6800H with Radeon Graphics，8C16T，3201 MHz，L2 4 MB / L3 16 MB |
| 内存 | 4 × 4 GB Micron `MT62F1G32D4DR-031 WT`，LPDDR5-6400，总 14,702,026,752 B ≈ **13.69 GiB** |
| 显卡 | AMD Radeon 680M 核显，驱动 `31.0.21024.2004`（约 2023 年版） |
| **虚拟显示适配器** | **3 个**：Todesk Virtual Display Adapter(16.44.2.509)、OrayIddDriver Device(16.54.44.444)、GameViewer Virtual Display Adapter(15.6.5.199)。GameViewer 虚拟屏 3840×2160，物理屏 1920×1080 |
| 电池 | AP16L5J，电量 90%，BatteryStatus=2 |

内存为板载四通道颗粒，**基本不可加装**（推断，需以机型拆机规格确认）。因此内存瓶颈只能靠减负载缓解，不能靠加内存条解决。

## 系统状态

| 项 | 基线值 |
|---|---|
| OS | Windows 11 Pro，Build 22631（23H2），x64 |
| 上次启动 | 2026-11-13 00:10:39（体检时连续运行约 **44 小时**） |
| 电源计划 | Balanced `381b4222-f694-41f0-9685-ff5bb260df2e` |
| 物理内存 | 总 14,357,448 KB（13.69 GiB），可用 **1,863,724 KB（1.78 GiB，仅 13%）** |
| 虚拟内存 | 总 53,069,036 KB（50.60 GiB），可用 5,583,668 KB → **已提交约 45 GiB** |
| 提交/物理比 | 复核时达 **3.35x**（>1.5x 即判断大量换页） |
| Memory Compression | 常驻约 182 MB（系统被迫压缩内存的确认信号；复核时仍在） |

## 存储（最关键）

| 项 | 基线值 |
|---|---|
| 物理盘 | **仅 1 块** `UMIS RPJYJ512MKN1QWY` 512 GB SSD（InterfaceType SCSI，4 partitions，Status OK） |
| C: | 200.10 GiB，剩 **11.51 GiB（5.8%）**，NTFS Healthy |
| D: | 274.64 GiB，剩 **1.18 GiB（0.4%）**，NTFS Healthy |
| 整盘剩余 | 约 13.9 / 476.9 GiB ≈ **2.9%**（技能脚本复核时为 12.59 / 476.94 GiB ≈ **2.6%**） |
| pagefile | `D:\pagefile.sys` 约 **28.66 GiB**，压在濒满分区 |
| 卷健康 | 三个卷 HealthStatus 均 Healthy |
| 温度 / SMART | `MSAcpi_ThermalZoneTemperature` 与 `MSStorageDriver_FailurePredictStatus` **均无数据**（系统未暴露） |

**结论：C: 与 D: 是同一块物理 SSD 的两个分区。** 2026-11-14 曾把 `.workbuddy`/`.accio` 从 C 迁到 D，只是分区间搬移，对整机 IO 压力、发热、寿命**零改善**，仅解决 C 分区 ENOSPC 报错。SSD 剩余 <10% 时写入放大加剧、GC/TRIM 效率下降。

## 后台负载

| 项 | 基线值 |
|---|---|
| 进程数 | 530（复核 524） |
| 自动服务 | 111 个，其中运行中 98（复核） |
| 启动项 | **29** 个 |
| `CodeBuddy CN` | 11 个进程进入内存 Top25，合计约 **3.0 GiB**；PID 3028 累计 CPU 11,401 s |
| 其他常驻 | magpie 298 MB(CPU 6,327 s)、magpie-bun 129 MB、LenovoPcManager 213 MB(CPU 9,813 s)、msedgewebview2 197 MB(CPU 5,360 s)、GameViewerServer 188 MB、Feishu 185 MB、chrome 多个、Everything 139 MB、WorkBuddyAI 101 MB、explorer 98 MB |
| 启动项（部分） | GoogleDriveFS（**三处重复注册**）、OpenClaw Gateway、Snipaste、LetsVPN、Sound Booster、OneDrive、Ditto、uTools、Lantern、阶跃星辰、Proxifier、FoxitCapture、WorkBuddy×2、剪映、magpie、ai-memory、GameViewer、Filee、Edge 自动启动、MultiTerm 2024 Widget、SecurityHealth、RtkAudUService、PDF24、AweSun、Autodesk Access Service×2、Logi Download Assistant |

## 网络

| 项 | 基线值 |
|---|---|
| Wi-Fi | LinkSpeed 1.2 Gbps，IP 192.168.50.68，MAC D0-39-57-BE-AE-99 |
| Mihomo | 虚拟网卡 100 Gbps，198.18.0.1（TUN 代理） |
| LetsTAP | 169.254.252.13 + 26.26.26.1 |
| Bluetooth Network Connection | 169.254.84.120（APIPA，无网关） |
| 已建立 TCP 连接 | 152（复核 88） |
| 连通性 | `ping 223.5.5.5` 26/31 ms，**0% 丢包** |

链路上叠了 Mihomo TUN + LetsTAP + Proxifier + Lantern + AweSun/Todesk 多套代理与远控。

## 蓝屏与事件日志

| 项 | 基线值 |
|---|---|
| 近 30 天 BugCheck 1001 / Kernel-Power 41 / 6008 | **全为 0** |
| `C:\Windows\Minidump` | 无文件；`MEMORY.DMP` 不存在 |
| Critical/Error 事件 | 几乎全是成对出现的 **Schannel 36871**（TLS 握手失败类告警），通常指向代理/证书链，非带宽问题 |

**判定：近 30 天无蓝屏证据。** 不等于"从没蓝屏过"——dump 可能被清理工具删过，或事件早于 30 天窗口。

## 已判定的因果链（2026-11-14）

卡顿主因 = 内存超配（13.69 GiB 仅剩 13%、提交约 45 GiB）+ 单块 SSD 濒满（整盘 2.9%）+ 换页落在该盘 28.66 GiB pagefile + 530 进程 / 29 自启叠加。
发热为持续换页、内存压缩、多虚拟显示器合成的高负载所致（**缺传感器数据，不能定量**）。
蓝屏未证实。CPU 与显卡性能本身不是瓶颈。

## 关联资产

- 历史报告：`d:\MyData\projects\02_独立站\C盘清理\双盘垃圾排查报告_20261113.md`
- 迁移记录：`d:\MyData\projects\02_独立站\C盘清理\应用数据迁移记录_20261114.md`
- 环境事实记忆：`C:\Users\Lenovo\.codebuddy\projects\d-MyData-projects-02_独立站\memory\reference_disk_cleanup_env.md`
