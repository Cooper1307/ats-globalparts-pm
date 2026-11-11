# 通用 MCP 服务配置说明（2026-11-10）

> **一句话**：给项目配了 9 个 MCP 服务，覆盖文件、仓库、联网、记忆、推理、时间、代码打包、GitHub 协作。全部按同一套字段结构写，逐个握手验证过；**真正生效的是全局配置**，项目级那份是可移植副本。

---

## 先看这段（大白话版）

MCP 就是给 AI 插外接设备。以前这个工作区只有两个：一个管模型额度（magpie），一个分析二进制（rea）。这次补齐了一组常用的：能读限定目录的文件、能查本地 git 和 GitHub、能抓网页、能记住实体关系、能分步想复杂问题、能报时间、能把整个项目打包成一份给 AI 读的文本。

**九个服务全部实测能启动、能报出工具清单**，GitHub 那个还真实读了一次仓库。

但有句话得先说清楚：**上轮我讲「项目级 `.mcp.json` 已生效」是不准确的**。实测 IDE 日志里没有加载记录，本会话能调用的 MCP 也只有全局配置里的 magpie 与 rea。所以这次把配置写进了 `C:\Users\Lenovo\.codebuddy\mcp.json`——那里才是已证实生效的位置；项目根 `.mcp.json` 保留成一份可移植副本，换机器时复制过去用。

**现在该做什么**：重开一次 CodeBuddy 窗口让新配置加载。然后说「列出 repomix 的工具」，能报出 6 个名字就是通了。

---

## 二、九个服务：名称、用途、适用场景

| 名称 | 作用 | 什么时候用 | 工具数（实测） |
|---|---|---|---|
| `magpie` | AI 订阅额度、模型路由；后面还挂 11 组 86 个工具的网关 | 查额度、切模型、需要用它网关后的 `git` / `github` 等 | 网关 2 个入口 |
| `rea` | 二进制、前端应用、Swift/Dart/Flutter 等分析 | 逆向或分析第三方程序时 | 229 |
| `filesystem` | 受限目录的文件读写、列目录、搜索、移动 | 需要批量处理项目文件，且不想让 AI 碰整个磁盘时 | 16 |
| `memory` | 知识图谱：实体、关系、观察的增删查 | 跨会话记住「谁是谁、什么和什么有关」这类结构化关系 | 9 |
| `sequential-thinking` | 把复杂问题拆成可回溯的推理步骤 | 架构判断、多条件取舍、排查疑难问题 | 1 |
| `time` | 当前时间、时区换算 | 记时间戳、算跨时区会议时间、判断「几天前」 | 3 |
| `fetch` | 抓网页转 Markdown | 读官方文档、抓公开网页正文 | 1 |
| `repomix` | 把本地或远程仓库打包成一份 AI 好读的文本 | 换会话快速了解项目全貌、在代码库里搜内容 | 6 |
| `github` | 仓库、提交、文件、issue、PR、分支 | 查提交记录、读仓库文件、开 issue | 26 |

**覆盖的场景对照**：文件操作（filesystem）、版本与协作（github + magpie 后的 git）、资料获取（fetch + magpie 后的文档搜索）、知识与推理（memory、sequential-thinking、time）、代码理解（repomix、rea）、额度与路由（magpie）。

---

## 三、统一配置结构

所有 `stdio` 服务都用**同一套字段、同一顺序**，方便一眼看出差别、也方便以后加第十个：

```json
"服务名": {
  "type": "stdio",
  "command": "可执行文件的绝对路径",
  "args": ["参数1", "参数2"],
  "env": { "环境变量名": "值" },
  "description": "一句话说清这个服务干什么"
}
```

`magpie` 是唯一的 `http` 类型，字段不同，属于结构性例外：

```json
"magpie": {
  "type": "http",
  "url": "http://127.0.0.1:3425/mcp/magpie/hub/codebuddy",
  "description": "..."
}
```

**风格约定（以后加服务照着抄）**：
1. 路径一律用正斜杠 `/`，避免 JSON 里反斜杠转义踩坑。
2. 一律写绝对路径，不用 `npx` / `python` 这类依赖 PATH 的命令。
3. Node 服务统一用 `D:/MyData/installations/REA/node/node.exe`（Node 26）；Python 服务统一用 `uvx.exe --from <包> <命令>`，不装进系统 Python。
4. `description` 必填，写用途不写版本号（版本会变）。
5. **不要在配置里写中文 `cwd`**——本轮踩过编码坏掉的坑；需要限定目录时用 `args` 传（filesystem 就是这么做的）。

---

## 四、可选参数与默认值

| 字段 | 必填 | 默认值 | 说明 |
|---|---|---|---|
| `type` | 否 | `stdio` | 另一种是 `http`，需要配 `url` |
| `command` | **是**（stdio） | 无 | 可执行文件绝对路径 |
| `args` | 否 | `[]` | 参数数组，按服务要求传 |
| `env` | 否 | 继承 IDE 进程环境 | 写了会覆盖同名变量；**token 不写这里**，靠继承用户级环境变量 |
| `url` | **是**（http） | 无 | 仅 http 类型 |
| `description` | 否 | 空 | 本项目的风格约定要求必填，便于维护 |
| `cwd` | 否 | IDE 当前工作目录 | 本项目**不使用**，避免中文路径编码问题 |

**各服务的可选启动参数**：

| 服务 | 可选参数 | 本项目取值 | 不填会怎样 |
|---|---|---|---|
| `filesystem` | 允许访问的目录（位置参数，可多个） | `02_独立站`、`D:/ats-site/env` | 报错「没有可访问目录」，服务起不来 |
| `memory` | `MEMORY_FILE_PATH` | `mcp-servers/data/memory.json` | 用包自带默认位置，数据可能随包升级丢 |
| `time` | `--local-timezone` | `Asia/Shanghai` | 用系统时区 |
| `fetch` | `--ignore-robots-txt`、`--user-agent`、`--proxy-url` | 都不填（遵守 robots） | 默认遵守 robots.txt |
| `repomix` | `--mcp`（必需，启用 MCP 模式） | 已填 | 不填就是普通命令行，握手失败 |
| `github` | `GITHUB_PERSONAL_ACCESS_TOKEN` | 不写进配置，由环境变量继承 | 只能访问公开仓库，私有库 404 |
| `rea` | 无 | — | — |

**Node 版本要求**：filesystem / memory / sequential-thinking 三个官方包要求 **Node ≥ 24**，本机系统默认 `node` 是 22.17.0 会报 `EBADENGINE`。所以统一指定 REA 自带的 Node 26.13.0。以后换机器，这条要一起核对。

---

## 五、生效方式与优先级

### 顺序（按实测与官方说明，分开标注）

| 层 | 位置 | 状态 |
|---|---|---|
| **1 · 全局配置** | `C:\Users\Lenovo\.codebuddy\mcp.json` | ✅ **实测生效**。里面的 magpie、rea 一直能调用 |
| **2 · 项目级配置** | `d:\MyData\projects\02_独立站\.mcp.json` | ⚠️ **未证实被 IDE 加载**。日志无记录，工具列表里没有它声明的服务。本轮保留为可移植副本 |
| **3 · 插件自带配置** | 各插件目录下的 `.mcp.json`（如 `repomix-mcp`） | 随插件启用，本工作区未启用这类插件 |

**官方写明**：设置 → **MCP** 标签 → **Add MCP** 打开 JSON 配置；MCP Market 一键安装（绿灯/红灯）；装完点 **Try to Run** 验证。**官方没写**配置文件的磁盘路径，也没写项目级与全局同名时谁覆盖谁——所以「同名覆盖规则」标 `[待核]`，不要当成定论。

**本项目的处理**：把 9 个服务全放全局（第 1 层，唯一证实生效），项目级副本里**不放 magpie 与 rea**（这两个是机器级工具，不是项目资产），其余 7 个结构完全一致。这样既不会两边同名打架，也保留换机器时可复制的一份。

### 怎么生效

1. 改完 `mcp.json` 后**重开 CodeBuddy 窗口**（MCP 子进程在会话启动时拉起）。
2. 环境变量类改动（如新 token）还要确保 IDE 进程本身能读到，必要时重启 IDE 而不只是重开窗口。
3. 在 MCP 标签页看状态灯，或点 **Try to Run**。
4. **别只看灯**：真实调一次工具才算数。本轮验证脚本在 `C:\Users\Lenovo\AppData\Local\Temp\ats_all_mcp_verify.py`，逐服务发了 `initialize`、`tools/list`，github 还调了 `search_repositories` 并拿到 `total_count=1`。

### 验证结果（2026-11-10 实测）

```
rea                    OK  rea                        v6.8.0        tools=229
filesystem             OK  secure-filesystem-server   v2.2.0        tools=16
memory                 OK  memory-server              v2.1.0        tools=9
sequential-thinking    OK  sequential-thinking-server v2.1.1        tools=1
time                   OK  mcp-time                   v2026.11.4    tools=3
fetch                  OK  mcp-fetch                  v2026.11.4    tools=1
repomix                OK  repomix-mcp-server         v1.19.0       tools=6
github                 OK  github-mcp-server          v0.6.2        tools=26
                       READ_CHECK total_count=1 : True
magpie                 SKIP (http 类型，由 IDE 连接)
```

---

## 六、怎么扩展与维护

**加第十个服务**：在全局与项目级两份配置的 `mcpServers` 里各加一段，照第三节的字段顺序抄，填好 `description`，然后跑一次验证脚本。两份保持一致，别只改一份。

**改版本**：只改 `args` 里的包路径（如果路径带版本）或重装包；`description` 不写版本号，所以不用跟着改。

**停用某个服务**：从 `mcpServers` 里删掉那一段，重开窗口。**不要用注释**——JSON 不支持注释，写了会导致整个配置解析失败。

**备份**：改动前已存 `C:\Users\Lenovo\.codebuddy\mcp.json.bak-20261110-mcp-general`。以后每次改之前照例复制一份。

**上下文占用提醒**：`rea` 一个就暴露 229 个工具，加上其余服务与 magpie 网关后的 86 个，工具总量不小。如果感觉到回答变慢或上下文吃紧，优先把 `rea` 从全局移走、改成需要时临时挂，而不是删掉常用小服务。

---

## 七、已知限制（如实记）

- **项目级 `.mcp.json` 是否被 IDE 读取没查实**。官方文档未提，日志无证据，本会话工具列表也没有它声明的服务。所以本轮把生效寄托在全局配置上；如果哪天 IDE 开始支持项目级，两边同名服务如何合并需要重新核对。
- **`@modelcontextprotocol/server-github@2025.4.8` 已归档不再维护**（npm 明确警告无安全保证）。只给它读取用途，写操作走 magpie 后面那套 46 工具的 github。
- **两套 github 不是同一把钥匙**：直挂这套用你授权好的 `GITHUB_PERSONAL_ACCESS_TOKEN`，能读 `ats-globalparts-pm`；magpie 后面那套用 magpie 自己的 token，读这个私有库返回 404。
- Node 26 是借 REA 自带的，不是独立安装的运行时；REA 若被卸载或升级，要重新核对这个路径。
- `uvx` 首次拉 Python 包需要联网，离线环境下 `time` 与 `fetch` 可能启动慢或失败；其余 7 个都是本地文件，不依赖网络。

---

## 八、术语速查

| 技术说法 | 大白话 |
|---|---|
| MCP | 给 AI 接外部工具的标准接口 |
| stdio / http | 两种接线方式：本地小程序 / 连一个网址 |
| `mcpServers` | 配置文件里所有外接设备的清单 |
| initialize 握手 | 双方先对暗号，确认能听懂对方说话 |
| tools/list | 问这个服务「你会干哪些活」 |
| 环境变量 | 系统里的一张便签，程序启动时自动读到，不用写进文件 |
| `uvx` | 不装包、直接临时跑 Python 小工具的命令 |
| EBADENGINE | 软件嫌你运行时版本太老 |
| 上下文占用 | 工具定义也会占对话篇幅，工具太多会挤掉正文 |
| 项目级 / 全局配置 | 只对一个工作区生效 / 对所有工作区生效 |
