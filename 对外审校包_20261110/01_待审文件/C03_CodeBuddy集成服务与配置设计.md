# CodeBuddy 集成服务与配置设计（2026-11-10）

> **一句话**：CodeBuddy 里能接的外部服务分三堆——官方文档写明的、这台电脑实际挂着的、以及只看到名字还没核实的。**对这个项目，绝大多数用不上**：站是本地 WordPress，自带数据库和商店，不需要再挂一套云端后端。
>
> **本篇讲「各云服务是干什么的、要不要配」**；具体的 MCP 服务清单、统一配置结构、参数默认值与生效优先级，见 `操作指南/20261110_通用MCP服务配置说明.md`（2026-11-10 已配齐 9 个并逐个验证）。

---

## 先看这段（大白话版）

把 CodeBuddy 想成一张书桌。「集成服务」就是往桌上插的外接设备：有的能帮你查 GitHub 仓库，有的能帮你把网页搬到云上，有的能把设计稿变成网页代码。

但你**不需要把能插的都插上**。我们这个站现在跑在自己电脑上，数据库是本地 MariaDB，商店是 WooCommerce——这就像家里已经有冰箱和灶台了，再买一套商用中央厨房回来只会占地方、多一堆账号要管。

所以这份文档分两半：前半老老实实说每个服务是干什么的、哪些是查证过的、哪些只是猜测；后半给一套「真要用时照着点」的四步流程。

**现在该点哪里**：如果只是想确认现有能力，不用点任何东西——让助手「列出 repomix 的工具」或「查一下仓库最近提交」，能答上来就是通的。真要新接服务，跳到第四节。

---

## 二、三堆证据，别混在一起

### A 类 · 官方文档写明（可引用）

来源：CodeBuddy 官方文档 `User-guide/Overview`、`User-guide/Integration`、`User-guide/MCP` 三页，2026-11-10 实读。

| 服务 / 概念 | 官方说的用途 | 适用场景 |
|---|---|---|
| **MCP（协议本身）** | 让 AI 接外部工具：共享文件与数据库上下文、把 API 变成可调用工具、组合多个服务成工作流；本地进程运行，敏感数据不上传第三方 | 任何需要 AI 读写外部系统的活 |
| **MCP 配置入口** | 侧栏设置 → **MCP** 标签页；两种装法：MCP Market 一键安装（绿灯成功 / 红灯失败）、**Add MCP** 手写 JSON（`type` / `command` / `args` / `env`）；装完点 **Try to Run** 验证 | 要加新工具时 |
| **Supabase** | 托管 SQL 数据库 + 用户认证 + 边缘函数（可对接 Stripe），无需运维 | 需要标准数据库与登录体系的 Web/App，尤其国际化项目 |
| **CloudBase / 腾讯云 TCB** | 登录认证 + Serverless 数据库 + 云函数 + 云存储，开通即用、免运维 | 国内项目、腾讯云生态、小程序与 Web 应用 |
| **Figma** | 设计稿转代码：输入框「添加 Figma 文件」或 `Add from Figma` 导入设计稿，转成生产级前端代码 | 有正式 UI 设计稿、要从零做前端页面时 |
| **Cloud Studio** | Overview 页列入原生支持的集成，与云端开发、部署预览打通 | 想把项目放到云端 IDE 里跑、给别人预览 |

**通用连接管理**（官方写明）：侧栏 **Integration** 右侧设置 → **Integrations** 标签页，可断开或切换服务。连接失败先查三件：网络、账号是否登录、授权是否完成。

**官方没写的两件事，如实说**：MCP 配置文件的具体磁盘路径没给；MCP Market 里具体有哪些服务、各自什么用途，文档也没列清单。所以下面 B 类得靠本机实测。

### B 类 · 这台电脑实际挂着的（第一手实测）

**本工作区项目级 `.mcp.json`**（只对这个工作区生效）：

| 服务 | 工具数 | 状态 |
|---|---|---|
| repomix | 6 | ✅ 握手成功、`pack_codebase` 真实调用返回 18917 字符 |
| GitHub MCP（`@modelcontextprotocol/server-github`） | 26 | ✅ 握手成功、搜仓库返回 1 条、读 README 返回 12255 字符 |

**用户级 `C:\Users\Lenovo\.codebuddy\mcp.json`**（全局，未改动）：magpie（模型路由与额度）、rea（二进制与前端分析，装在 `D:\MyData\installations\REA`）。

**magpie 后面实际挂的 11 组服务、86 个工具**（用 `find_tools` 空查询实测，2026-11-10）：

| 组 | 工具数 | 能干什么 |
|---|---|---|
| `github` | 46 | 仓库、issue、PR、Actions、代码搜索等。`github__get_me` 实测已认证为 `Cooper1307`，**但它用的是 magpie 自己的 token，看不到 `ats-globalparts-pm` 这个私有仓库**（`list_commits` 返回 404）。查本项目仓库要用项目级直挂那套，详见下方「两套 GitHub 不是同一把钥匙」 |
| `git` | 14 | 本地仓库的 status / diff / commit / branch / log |
| `memory` | 9 | 知识图谱的实体、关系、观察增删查 |
| `huggingface` | 4 | 搜模型、数据集、Spaces |
| `microsoft-learn` | 3 | 查微软 / Azure 官方文档与代码示例 |
| `time` | 3 | 当前时间、时区换算 |
| `cloudflare-docs` | 2 | 查 Cloudflare 官方文档、Pages 迁 Workers 指南 |
| `magpie-web-search` | 2 | 联网搜索 + 抓页 |
| `fetch` | 1 | 抓网页转 Markdown |
| `magpie-vision` | 1 | 读图片内容 |
| `sequential-thinking` | 1 | 分步推理 |

**配置与实际有一处差异**：`C:\Users\Lenovo\.config\magpie\mcp-hub-servers.json` 里登记了 **13 组、90 个工具**，比上面多 `magpie-browser`（1 个）与 `magpie-image`（3 个）——这两组配了但没暴露给当前会话。别把配置文件里的 13 组说成「都能用」。

**注意这个区别**：用户问的 TCB / Supabase / Cloud Studio / EdgeOne / Lighthouse 属于 **IDE 侧边栏的「集成」**，和上面 magpie 后面挂的 **MCP 服务**是两回事，不在一个清单里。别把两边混着数。

**关键机制**：magpie 对 AI 只暴露 `find_tools` 与 `call_tool` 两个工具，后面 86 个工具的名字 AI 看不见，所以**默认不会自动调用**。要让助手自己想起来，靠 `.codebuddy/rules/外部工具怎么用.md` 这张「任务 → 工具」对照表（已在 `.codebuddy/CODEBUDDY.md` 入口指向）。

**两套 GitHub 不是同一把钥匙**（2026-11-10 实测）：项目级直挂的 26 工具那套用 `GITHUB_PERSONAL_ACCESS_TOKEN`，网页端已把本仓库加进授权范围，能读 README 与提交；magpie 后面的 46 工具那套用另一把 token，虽认证为 `Cooper1307`，但 `list_commits` 返回 404、`search_repositories` 返回 0 条。**查本项目仓库只用直挂那套**。这也说明 `find_tools` 能列出工具不等于有权限，先做一次只读小调用验证再上写操作。

**已启用插件**（`settings.json` 的 `enabledPlugins`，全局）：pdf / docx / xlsx / pptx / agent-browser / playwright-cli / find-skills / skills-sec-audit，共 8 个。本轮没改。

### C 类 · 推断，未证实（不要当事实引用）

| 项 | 现有线索 | 推断 |
|---|---|---|
| **Miora** | 截图里输入框有「添加 Miora 素材」按钮；官方文档三页都没提 | 推断是往对话里注入设计素材资源，服务 UI 生成。**定位未核实** |
| **EdgeOne Makers** | 官方文档未提；按名称与 EdgeOne 产品线 | 推断是边缘部署 / 静态站点发布。**未核实** |
| **Tencent Lighthouse** | 截图对话里写「适合需要完整服务器实例的项目」 | 推断是轻量应用服务器，给需要完整服务器而非 Serverless 的项目。**配置方式未核实** |
| **Cloud Studio 的具体配置** | Overview 只说原生支持，Integration 页没详述 | 本环境有 `cloud_studio_deploy_sandbox` 之类部署工具可用，但免授权范围、端口、有效期未逐一核实 |

这四类要真用，先在 IDE 里打开对应入口看实际描述，别照这份推断去配。

---

## 三、对本工作区的取舍判断

**结论：先别全配。** 理由三条：

1. **额外后端用不上**。本项目是甲方管理区 + 本地 WordPress（`D:\ats-site`），自带 MariaDB 与 WooCommerce。Supabase / CloudBase 提供的数据库与认证，站里已经有了；再接一套只会多出账号、凭据、同步和维护成本。
2. **部署类服务是上线时的事**。Cloud Studio / Lighthouse / EdgeOne 属于「把站放到云上」的选项，现在站只绑 `127.0.0.1`，本地阶段用不上。真到上线，三选一即可，不用都开。
3. **设计类要有设计稿才有意义**。现在用的是 Woodmart 现成主题，页面靠编辑器改，没有 Figma 设计稿。等真要重做前台视觉，再用 Figma 入口导一次。

**已经配好、值得继续用的**：GitHub MCP（查仓库、查提交、建 issue）、repomix（把整个项目打包给 AI 读，适合换会话时快速上手）、magpie 后面的 `github` 与 `git` 两组。

---

## 四、真要配置时，照这四步走

> 大白话：先在纸上决定要不要，再插线，再给钥匙，最后按一下开关看灯亮不亮。**第 2、3 步要你本人在网页点**，助手不能代操作后台。

**第 1 步 · 先决定要不要**
按上面第三节的判断过一遍。当前建议：不新接任何云端服务。只保留已配置的 GitHub 与 repomix。

**第 2 步 · 找入口并连接**（你本人点）
- 集成类：侧栏 **Integration** → 选服务 → 登录或注册账号 → 完成 API 授权 → **Connect project**
- MCP 类：设置 → **MCP** 标签 → MCP Market 一键安装，或 **Add MCP** 写 JSON
- 断开或换服务：Integration 设置 → **Integrations** 标签 → DisableConnect

**第 3 步 · 给凭据**（你本人点）
按项目红线：**token 不写进 `.mcp.json`、不写进任何文档、不进 git**。做法是设成 Windows 用户级环境变量，配置文件里只留引用：

```
setx GITHUB_PERSONAL_ACCESS_TOKEN "你的token"
```

细粒度 token 记得把目标仓库勾进 Repository access。设完**重开一次 CodeBuddy 窗口**，新环境变量才会传进 MCP 进程。本项目的 GitHub token 已经这么配好并验证过。

**第 4 步 · 验证（不是看灯绿就算）**
1. 点 **Try to Run**，或让助手列出该服务的工具名
2. **再真实调一次工具**：例如让助手「查一下 `ats-globalparts-pm` 最近提交」，能报出提交号才算通
3. 本项目上一轮就是靠真实调用发现「token 能认证但仓库 404」——原因是细粒度 token 没勾这个仓库，光看绿灯发现不了

**助手能帮的部分**：写这份说明、备好可直接粘的配置片段、装本地 MCP 包、跑连通性验证。**必须你做的部分**：账号注册、网页授权、控制台点击、生成与粘贴 token。

---

## 五、已知限制

- `@modelcontextprotocol/server-github@2025.4.8` 已被官方归档、不再维护（npm 装时明确警告「无安全保证」）。现在能用，只给它读取用途，不拿来做写操作。官方新版是 Go 二进制，本机代理把 GitHub API 挡成 403 下载不通，没装成。
- 项目级 `.mcp.json` 里**别写中文路径**：本轮试过 `cwd` 含 `02_独立站`，写出时编码坏掉，已去掉 `cwd`（服务默认继承工作区，功能不受影响）。改完用 `python -m json.tool` 验一次格式。
- magpie 后面那套 `github`（46 工具）比本项目自装的（26 工具）更全，两套并存不冲突，但以后做写操作时要说清用哪套，避免两边同时改。

---

## 六、术语速查（技术话 → 大白话）

| 技术说法 | 大白话 |
|---|---|
| MCP | 给 AI 接外部工具的标准接口，像给电脑插 U 盘 |
| 集成 / Integration | IDE 侧边栏里连接云服务的入口 |
| stdio 服务 | 在本地跑一个小程序，AI 通过标准输入输出跟它说话 |
| initialize 握手 | 双方先对一次暗号，确认能听懂对方说话 |
| tools/list | 问这个服务「你会干哪些活」 |
| 环境变量 | 系统里的一张便签，程序启动时自动能读到，不用写进文件 |
| PAT / token | 一把专用钥匙，给程序用来访问你的账号 |
| 细粒度 token | 只能开指定几扇门的钥匙，得逐扇勾 |
| Serverless | 不用自己管服务器，按用量跑的云端后端 |
| 项目级配置 | 只对当前工作区生效，不污染别的项目 |
| Try to Run | 按一下开关，看这个外接设备通不通电 |
