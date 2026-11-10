---
name: 安装配置 REA 逆向分析工具
overview: 在本机升级 Node 到 LTS，全局安装 REA（rea-agents 6.8.0），用 setup 注册到 CodeBuddy 及本机已检测到的其他 agent，最后用乙方演示站做一次不侵入的冒烟验证并留存记录。
todos:
  - id: backup-agent-configs
    content: 备份 5 处助手配置与 npm 全局包清单到 C:\Users\Lenovo\.rea-setup-backup-20261107\
    status: completed
  - id: upgrade-node
    content: 用 winget 把 Node 升到 26.13.0 LTS，绝对路径验证版本与 npm 可用
    status: completed
    dependencies:
      - backup-agent-configs
  - id: install-rea
    content: 全局安装 rea-agents 6.8.0，rea --help 确认命令入口可用
    status: completed
    dependencies:
      - upgrade-node
  - id: register-agents
    content: 先取 rea setup 真实参数，再接入 codebuddy、claude_code、cursor、gemini_cli，跳过 Hopper 与 Ghidra
    status: completed
    dependencies:
      - install-rea
  - id: verify-mcp-json
    content: 校验 mcp.json 合并正确、magpie 未丢、rea 启动路径真实存在
    status: completed
    dependencies:
      - register-agents
  - id: smoke-test-demo-site
    content: 试跑一次站点前端分析，用 [skill:vendor-site-audit] 对照结果并写进度汇报/20261107_REA安装配置.md
    status: completed
    dependencies:
      - verify-mcp-json
---

## 产品概述

在本机装上 GitHub 上的 REA（github.com/morluto/rea，命令行程序名 `rea`），并把它接进 CodeBuddy 与本机其它已装的 AI 助手，之后在任意项目里都能直接让它分析网站前端、Electron 应用、二进制与 .NET 程序。

## 核心功能

- 升级本机 Node 运行环境，满足 REA 的启动条件
- 全局安装 `rea` 命令，终端可直接调用
- 把 REA 作为一个工具服务注册到 CodeBuddy，同时尝试接入本机已探测到的 Claude Code、Cursor、Gemini CLI、Codex
- 不安装 Hopper、Ghidra 这类可选的反编译引擎，只保留默认能力
- 安装完成后做一次可复现的验证：确认命令能跑、配置文件没被写坏、原有的 magpie 服务还在
- 留一份安装记录：装了哪个版本、改了哪几个文件、怎么退回去

## 技术选型

| 层面 | 选择 | 理由 |
| --- | --- | --- |
| 运行时 | Node.js **26.13.0 LTS**（winget 包 `OpenJS.NodeJS.LTS`） | REA 引擎要求 `^22.23.4 \ | \ | ^24.22.1 \ | \ | >=26.12.1`，本机 v22.17.0 不满足；26.13.0 是唯一既能一键装又达标的大版本 |
| 被装对象 | npm 包 `rea-agents` **6.8.0**（MIT） | 这是 REA 的正式发行包，`bin` 里同时提供 `rea` 与 `rea-agents` 两个入口 |
| 接入协议 | MCP，本地 stdio 方式 | 与 CodeBuddy 现有 `mcp.json` 结构一致，不占用端口、不依赖局域网 |
| 注册方式 | `rea setup`（官方推荐），不用 `rea mcp add` | 官方文档点名 `mcp add` 在 stdio 注册上有已知问题 |


## 实施路线

1. **先备份再动手**：把 5 处助手配置和 npm 全局包清单一并复制到 `C:\Users\Lenovo\.rea-setup-backup-20261107\`。setup 会同时改多个助手的配置文件，不留备份就没有退路。
2. **升级 Node**：`winget install OpenJS.NodeJS.LTS`。这是就地覆盖 `C:\Program Files\nodejs` 的升级，装完当前终端里的 `node` 可能还是旧进程缓存，必须用绝对路径 `& "C:\Program Files\nodejs\node.exe" -v` 或新开终端再验。
3. **装 REA**：`npm install --global rea-agents@6.8.0`，然后 `rea --help` 确认入口可达。npm 的全局 bin 目录在 `%APPDATA%\npm`，安装后 `rea.cmd` 应出现在那里。
4. **注册助手**：先跑 `rea setup --help` 取真实参数（文档只给了 `--client` 取值表，没写 `--all-detected` 是否真实存在，不能凭猜），再按取到的参数一次性接入 `codebuddy`、`claude_code`、`cursor`、`gemini_cli`；`codex` 目录在但 `codex.cmd` 缺失，setup 检测不到就跳过，不硬塞。任何关于 Hopper / Ghidra / 可选引擎的提问一律答否，非交互场景用 `--yes` 类参数前置。
5. **校验配置合并**：`~/.codebuddy/mcp.json` 里原本只有 `magpie` 一个条目，setup 追加 `rea` 后必须仍然是合法 JSON，且两个条目都在。
6. **冒烟验证**：CLI 层面跑一次真实分析（用 `99_参考站快照/` 的本地文件或乙方演示站地址），确认能出结果并给出证据与限制说明。CodeBuddy 会话内的工具列表要重开 IDE 才会刷新，这一步只能给操作提示，不能假装当场生效。

## 关键配置形态

setup 写进 CodeBuddy 的条目应等价于下面这种结构（`command` 用 Node 绝对路径 + 包内脚本，避免 PATH 变动后失效）：

```
{
  "mcpServers": {
    "magpie": { "type": "http", "url": "http://127.0.0.1:3425/mcp/magpie/hub/codebuddy" },
    "rea": { "type": "stdio", "command": "C:\\Program Files\\nodejs\\node.exe", "args": ["C:\\Users\\Lenovo\\AppData\\Roaming\\npm\\node_modules\\rea-agents\\scripts\\rea.mjs", "mcp"] }
  }
}
```

## 实施注意

- **影响范围**：Node 升级是全机生效的，本机其它依赖 node 的项目和全局 npm 包会跟着变；升级后要 `npm ls -g --depth=0` 看一眼有没有包的入口失效。
- **能力边界要提前说实话**：Windows 上没有 Hopper，Ghidra 只是实验性支持，进程行为捕获、Linux 内核与固件类分析在 Windows 跑不了；能用的主要是网站 / JavaScript / Electron / .NET / Android（需完整 JDK）。宣传口径不要超出这条线。
- **性能**：MCP 每次会话会拉起一个 node 子进程，首次调用有 1–2 秒冷启动；分析大型站点时应限制抓取深度与页面数量，避免一次性拖几百个 JS。
- **安全**：REA 只做本地分析、默认不外传样本；但分析第三方站点要守住只读——不登录、不提交表单、不触发下单与支付。
- **改动克制**：只动 `mcp.json` 与各助手配置目录，不碰项目里的 `implementation.md`、`tools/` 等既有内容。

## 文件影响清单

```
C:\Users\Lenovo\
├── .rea-setup-backup-20261107\        # [NEW] 备份区：mcp.json、.claude.json、.cursor\mcp.json、
│                                      #       .gemini\settings.json、.codex\config.toml、npm-global-list.txt
├── .codebuddy\
│   └── mcp.json                       # [MODIFY] 追加 rea 条目，保留 magpie，校验 JSON 合法
├── .claude.json                       # [MODIFY] 由 setup 写入 rea 的 MCP 条目（文件存在则改，不存在则跳过）
├── .cursor\mcp.json                   # [MODIFY] 同上
├── .gemini\settings.json              # [MODIFY] 同上
├── .codex\config.toml                 # [MODIFY] 同上（检测不到命令则跳过）
└── AppData\Roaming\npm\
    └── node_modules\rea-agents\       # [NEW] 全局包本体 6.8.0

d:\MyData\projects\02_独立站\
└── 进度汇报\
    └── 20261107_REA安装配置.md        # [NEW] 装了什么、改了哪些文件、怎么验、怎么退回去
```

## Agent Extensions

### Skill

- **vendor-site-audit**
- Purpose: 冒烟验证阶段，用它的核查清单去对照 REA 扒出来的结果（主题、插件、图片处理、功能有无），判断 REA 的输出是否可信、有没有漏项
- Expected outcome: 一份能说明「REA 跑通了、结论与人工核查一致」的对照记录，而不是只看命令返回 0