---
name: 安装 Filee 并创建桌面快捷方式
overview: 从 GitHub 官方仓库 KnifeLemon/Filee 下载 Windows 版本并装到本机，安装后在桌面生成指向 Filee 主程序的快捷方式，并做一次启动验证。
todos:
  - id: fetch-release
    content: 用 [mcp:github] 取 KnifeLemon/Filee 的 releases/latest：版本号、Windows 资产清单与官方 SHA256
    status: completed
  - id: download-verify
    content: 下载选定 Windows 资产与 SHA256 校验文件，Get-FileHash 比对一致才继续
    status: completed
    dependencies:
      - fetch-release
  - id: install-filee
    content: 运行安装版到 C:\Users\Lenovo\AppData\Local\Programs\Filee（弹 UAC 时请点是；非自包含先装 .NET 10 运行时）
    status: completed
    dependencies:
      - download-verify
  - id: desktop-shortcut
    content: 创建/确认 C:\Users\Lenovo\Desktop\Filee.lnk 指向主 exe，保证桌面有快捷方式
    status: completed
    dependencies:
      - install-filee
  - id: launch-verify
    content: 启动 Filee 验证 GUI 能打开；遇 CET 无声失败则管理员解除后重试
    status: completed
    dependencies:
      - desktop-shortcut
  - id: write-report
    content: 写 进度汇报/20261107_Filee安装.md：版本、落点、快捷方式、卸载办法、CET 坑
    status: completed
    dependencies:
      - launch-verify
---

## 用户需求

把 GitHub 上的 Filee 装到本机，并在电脑桌面生成一个快捷方式。

## 关键澄清（已核实，请确认时纠正）

- 用户写的 `T6SYZCWKnifeLemon/Filee` 在 GitHub 是 404 不存在。真实仓库应为 **`KnifeLemon/Filee`**（github.com/KnifeLemon/Filee，~1.5 万 star、MIT、韩国开发者 Myeonggu Kim）。用户把上一条消息里的 `T6SYZCW/GitHub` 片段和 `KnifeLemon` 误拼成了 `T6SYZCWKnifeLemon`。
- 若你指的是某个私有/派生仓库，请在确认计划时告诉我，否则按 `KnifeLemon/Filee` 执行。

## 核心功能

- 从官方 GitHub Releases 下载 Filee 的 Windows 版本到本机并安装
- 在桌面生成指向 Filee 主程序的快捷方式
- 做一次启动验证，确认程序能正常打开
- 安装记录存入项目 `进度汇报/` 目录，含卸载/恢复原样办法

## 技术选型

- 来源仓库：`KnifeLemon/Filee`（官方 GitHub Releases），不碰任何第三方网盘
- 技术栈背景：C# / .NET 10 + Avalonia 的本地桌面 GUI 程序，离线运行、不联网、不需要 Office/WPS
- 安装方式：优先 Windows 安装版（exe/msi，自包含 .NET 运行时者优先；若资产是依赖框架版，则先装 .NET 10 Desktop Runtime）
- 落点目录：`C:\Users\Lenovo\AppData\Local\Programs\Filee`（用户级，不污染系统盘根、不碰项目）
- 桌面快捷方式：`C:\Users\Lenovo\Desktop\Filee.lnk` 指向 `<安装目录>\Filee.exe`
- 校验：下载官方 SHA256 校验文件，与本地计算哈希比对，不一致立即中止

## 实施路线

1. **取官方最新发布信息**：用 [mcp:github] 读取 `KnifeLemon/Filee` 的 `releases/latest`，确认版本号、Windows 资产清单（安装版 vs 便携版、是否自包含、是否需 .NET 10 运行时）、各资产官方 SHA256。
2. **下载与校验**：下载选定的 Windows 安装版（或便携版）到本机下载目录，并下载对应 SHA256 校验文件；用 PowerShell `Get-FileHash` 比对，哈希不符则中止并报告。
3. **安装**：运行安装版（可能弹 UAC，需用户点「是」），装到上述用户级目录；若只能拿到便携版，则解压到该目录。非自包含时先装 .NET 10 Desktop Runtime。
4. **桌面快捷方式**：显式创建 `C:\Users\Lenovo\Desktop\Filee.lnk` 指向主 exe；若安装版已自动建了桌面快捷方式，确认其目标路径正确即可，不重复创建。
5. **启动验证**：运行 Filee 一次，确认 GUI 能起来（出现窗口或进程存在）。已知坑：Windows 10 若开了硬件栈保护（CET），Filee 可能无声启动失败，需管理员执行 `Set-ProcessMitigation -Name Filee.exe -Disable CFG` 类命令解除后重试。
6. **写记录**：`进度汇报/20261107_Filee安装.md` 记录版本、落点、桌面快捷方式路径、怎么卸载/恢复原样、CET 坑的处理办法。

## 实施注意

- **安全边界**：仅从官方 GitHub Releases 下载并校验哈希，不执行任何来路不明的二进制；不登录、不上传、不改动任何项目文件
- **影响范围**：会动本机「程序」目录与桌面，属于用户明确要求的系统改动；不动 `d:\MyData\projects\02_独立站` 里任何东西
- **性能/体积**：Windows 安装版约 127MB、便携版约 150MB，下载和解压耗时取决于网速，属一次性开销
- **UAC**：安装版可能弹权限确认，需要用户在屏幕上点「是」
- **措辞**：避免「基线/门禁/断言/幂等/回滚/落盘」等工程黑话，用「恢复原样」「检查项」等日常说法

## 文件影响清单

```
C:\Users\Lenovo\AppData\Local\Programs\Filee\        # [NEW] 程序本体
C:\Users\Lenovo\Desktop\Filee.lnk                    # [NEW] 桌面快捷方式
（可能附带）开始菜单项、.NET 10 运行时（若非自包含）
d:\MyData\projects\02_独立站\进度汇报\20261107_Filee安装.md  # [NEW] 安装记录
```

## Agent Extensions

### MCP

- **github**
- Purpose: 读取 `KnifeLemon/Filee` 的 `releases/latest`，拿到官方 Windows 资产下载链接、版本号与 SHA256 校验值，避免手动拼 URL 出错
- Expected outcome: 取得最新版本号、安装版/便携版资产清单、各资产官方 SHA256，作为下载与校验的唯一可信来源