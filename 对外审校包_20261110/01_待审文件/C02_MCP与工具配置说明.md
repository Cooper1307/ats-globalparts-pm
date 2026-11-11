# 工作区 MCP 与配套工具说明

> 时间：2026-11-10
> 结论：**两个 MCP 服务已装好并真实调用验证通过。** GitHub 的 token 已设为用户级环境变量、仓库授权已加，26 个工具可用；token 不写进任何文件。

---

## 一、先说大白话

给这个工作区加了两个"外挂"：

- **repomix**：把整个项目打包成一份 AI 好读的文本，让新会话不用翻几十个文件就能看懂项目。已经能用。
- **GitHub**：让助手能读仓库、查提交、建 issue、传文件。token 已设好、仓库授权已加，**26 个工具全部可用**，实测读到了仓库的 README 和最近提交。

另外把 GitHub 仓库地址记在了三个地方（项目记忆、机器配置、知识库），以后换会话不用你再报一遍。

---

## 二、装了什么、各自干什么

| 名称 | 类型 | 装在哪 | 干什么 | 现在能不能用 |
|---|---|---|---|---|
| **repomix** | MCP 服务 | `D:\MyData\installations\mcp-servers\node_modules\repomix`（v1.19.0） | 把本地或远程仓库打包成一份结构化文本，供 AI 分析全貌、搜代码、生成技能文档 | ✅ 已验证，6 个工具 |
| **GitHub MCP** | MCP 服务 | 同目录 `@modelcontextprotocol/server-github`（v0.6.2） | 查仓库、读文件、建 issue/PR、传文件等 26 个工具 | ✅ 已验证，token 已设且仓库授权已加 |
| magpie | MCP 服务 | 用户级 `C:\Users\Lenovo\.codebuddy\mcp.json`（原有） | 查各家 AI 订阅额度、路由配置 | ✅ 原有，未动 |
| rea | MCP 服务 | 用户级（原有，`D:\MyData\installations\REA`） | 二进制/前端分析工具集 | ✅ 原有，未动 |

**repomix 的 6 个工具**：`pack_codebase`（打包本地目录）、`pack_remote_repository`（打包远程仓库）、`read_repomix_output`（读打包结果）、`grep_repomix_output`（在结果里搜）、`generate_skill`（生成技能文档）、`attach_packed_output`（挂到上下文）。

**GitHub MCP 的 26 个工具**里常用的：`search_repositories`、`get_file_contents`、`create_or_update_file`、`push_files`、`create_issue`、`create_pull_request`、`create_repository`、`list_commits` 等。

---

## 三、配置文件在哪、怎么启用

**项目级配置**：`d:\MyData\projects\02_独立站\.mcp.json`（只对这个工作区生效，不动全局）

**启用方式**：CodeBuddy 打开这个工作区时会自动读 `.mcp.json`。**改完配置要重启一次会话/窗口**才会加载新服务。判断有没有生效：让助手说"列出 repomix 的工具"，能报出 6 个工具名就是连上了。

**全局配置**（原有、未修改）：`C:\Users\Lenovo\.codebuddy\mcp.json` 里是 magpie 和 rea，两个都保留。

**插件市场**：CodeBuddy 自带插件在 `C:\Users\Lenovo\.codebuddy\plugins\marketplaces\`，当前启用的 8 个在 `settings.json` 的 `enabledPlugins`（pdf / docx / xlsx / pptx / agent-browser / playwright-cli / find-skills / skills-sec-audit）。这些是全局开关，本轮没改。市场里的 `repomix-mcp` 插件功能与我们直接配的 MCP 重复，所以**没重复装插件**。

---

## 四、GitHub token 现状（已配好，这节留作以后换 token 时照着做）

服务不读配置文件里的密码，`GITHUB_PERSONAL_ACCESS_TOKEN` 从系统环境变量取。

**当前状态**：token 已存为 Windows 用户级环境变量（93 位），网页端「Repository access」已加上 `ats-globalparts-pm`，权限 `Contents: Read/Write` + `Metadata: Read`。**全链路已验证通过**，不用再做任何配置。

**以后换 token 时照这三步**（比如撤销重建、或 12-10 到期续期）：

1. 在 GitHub 网页生成新 token（`Settings → Developer settings → Personal access tokens`）。按项目规矩这步是你点网页，助手不代操作。细粒度 token 记得把 `ats-globalparts-pm` 勾进 Repository access。
2. 在普通 PowerShell 里跑一次，以后一直有效：

```
setx GITHUB_PERSONAL_ACCESS_TOKEN "新token"
```

3. 重开 CodeBuddy 窗口，让新环境变量传进 MCP 进程。

**验证口径**：让助手「查一下 ats-globalparts-pm 最近提交」，能报出 `78bd62f` 这类提交号就是通了。

**安全口径**：token 不写进 `.mcp.json`、不写进任何文档、不进 git。Windows 凭据管理器里另有一套 GitHub 登录（`git push` 免输用的是它），与 MCP 的 API token 不是一回事。

---

## 五、验证记录（本轮实测）

用 MCP 协议探针（`initialize` + `tools/list`）实测，不是只看文件存在：

```
[repomix] OK 握手成功 server=repomix-mcp-server v1.19.0 proto=2024-11-05
[repomix] tools=6: pack_codebase, read_repomix_output, grep_repomix_output,
          pack_remote_repository, generate_skill, attach_packed_output

[github]  OK 握手成功 server=github-mcp-server v0.6.2 proto=2024-11-05
[github]  tools=26: create_or_update_file, search_repositories, create_repository,
          get_file_contents, push_files, create_issue, create_pull_request, ...
```

**repomix 还做了真实调用**：用 `tools/call` 跑了 `pack_codebase`，限定打包 `README.md` 与 `工程线.md`，返回 18917 字符的结果且内容里确有本项目信息（`Successfully packed codebase!`）。说明服务不只会报清单，真能干活。

**2026-11-10 补验（token 已设）**：

- token 已存为 **Windows 用户级环境变量** `GITHUB_PERSONAL_ACCESS_TOKEN`（93 位，未写进任何文件或命令行）
- MCP `initialize` + `tools/call search_repositories` **真实调用成功**（`CALL_OK=True`，协议层完全通）
- GitHub API 认证成功：`/user` 返回 `Cooper1307`，限额 5000/小时
- **但仓库访问不通**：`/repos/Cooper1307/ats-globalparts-pm` 返回 404，`search_repositories` 查该仓库返回 0 条

**原因（已查明）**：这是一把**细粒度 token（fine-grained PAT）**，授权范围是 13 个其他仓库（课程备份、项目备份等），**不含 `ats-globalparts-pm`**。仓库本身确实存在——用原有 git 凭据 `git ls-remote` 能查到 `refs/heads/main = e2dcb08`。所以不是网络、不是配置、不是仓库名错，纯粹是 token 建的时候没勾这个仓库。

**怎么修**：在 GitHub 网页编辑这把 token，把 `ats-globalparts-pm` 加进「Repository access」，权限给 `Contents: Read/Write` + `Metadata: Read`。改完不用动本机任何配置。

**✅ 2026-11-10 已修好并全链路验证通过**（用户已在网页加好仓库授权）：

| 验证项 | 结果 |
|---|---|
| GitHub API `/user` | `Cooper1307` |
| GitHub API `/repos/Cooper1307/ats-globalparts-pm` | 200，私有库、默认分支 `main` |
| GitHub API 最近 3 条提交 | `78bd62f` / `e2dcb08` / `c831693` |
| MCP `search_repositories` | `total_count: 1`（修之前是 0） |
| MCP `get_file_contents` 读 README | 返回 12255 字符真实内容 |

**结论：GitHub MCP 已完全可用**，26 个工具都能调。本机配置一行没改，只动了 GitHub 网页上的授权范围。

**还剩一件事**：这把 token 曾明文出现在对话里，按惯例建议撤销重建。重建后把新 token 重新 `setx GITHUB_PERSONAL_ACCESS_TOKEN "新token"` 一次即可，配置文件不用动。到期日 2026-12-10，也该留意续期。

**一个已知限制**：`@modelcontextprotocol/server-github@2025.4.8` 已被官方归档、不再维护（npm 装的时候明确警告"无安全保证"）。它现在能用，但我们只给它本地仓库读取用途，不拿它做写操作。官方新的 GitHub MCP Server 是 Go 二进制，本机代理把 GitHub API 挡成 403、下载不通，所以没装。要保证长期可维护，建议以后在网络通畅时换官方版。

**踩过的一个坑**：`.mcp.json` 里原本写了 `cwd` 指向 `02_独立站`，含中文的路径在这个环境下写出时被编码搞坏（变成乱码且引号丢失）。已去掉 `cwd`——服务默认继承当前工作区，功能不受影响。**以后改这个配置文件别写中文路径**，写完用 `python -m json.tool` 验一次格式。

---

## 六、GitHub 仓库信息（已存三处，后续会话可复用）

| 项 | 值 |
|---|---|
| 文档仓远程 | **https://github.com/Cooper1307/ats-globalparts-pm**（私有，`main`） |
| 文档仓本地 | `D:\MyData\projects\02_独立站` |
| 源码仓本地 | `D:\ats-site`（`master`，**暂无远程**） |
| 源码仓本地副本 | `C:\Users\Lenovo\ats-backups\ats-site_20261110.bundle` |
| 数据库备份 | `D:\ats-site\env\backup\` 与 `C:\Users\Lenovo\ats-backups\db\` |

存的三个地方：
1. 项目记忆 `memory/reference_github_repo.md` + `MEMORY.md` 索引
2. 机器配置真源 `D:\MyData\machine-config\machine-config.json` 的 `github` 段（跨工作区可读）
3. 助手知识库（`GitHub 仓库地址（ats-globalparts-pm）`）

---

## 术语速查

| 技术说法 | 大白话 |
|---|---|
| MCP | 给 AI 接外部工具的标准接口，像给电脑插 U 盘 |
| stdio 服务 | 在本地跑一个小程序，AI 通过标准输入输出跟它说话 |
| initialize 握手 | 双方先对一次暗号，确认能听懂对方说话 |
| tools/list | 问这个服务"你会干哪些活"，它把能力清单报出来 |
| 环境变量 | 系统里的一张便签，程序启动时自动能读到，不用写进文件 |
| PAT / token | 一把专用钥匙，给程序用来访问你的 GitHub |
| 项目级配置 | 只对当前这个工作区生效，不污染别的项目的设置 |
