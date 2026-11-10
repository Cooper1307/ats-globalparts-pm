# 项目启动器（Launcher）

一个网页版的集中启动器：自动扫描工作区里各项目的 `launcher.json`，一屏看清名称 / 路径 / 启动命令 / 运行状态，点按钮启停。桌面浏览器、手机浏览器都能用。

## 一、启动 / 停止启动器

| 操作 | 双击 / 命令 |
|---|---|
| 启动 | 双击 `start.bat`（`pythonw` 无控制台常驻） |
| 打开界面 | 桌面 `http://127.0.0.1:7777`；手机用电脑局域网 IP，如 `http://192.168.x.x:7777` |
| 停止 | 双击 `stop.bat`（按 7777 端口结束） |

仅依赖 Python 3 标准库，不用装任何包。配置（监听地址、端口、扫描根目录）在 `launcher.conf.json`。

## 二、界面能做什么

- 每个项目一张卡：名称、说明、清单路径、启动目录、端口、启动命令、当前状态。
- **启动 / 停止 / 状态查看**：状态每 8 秒自动刷新，操作后会连刷几次看翻转。
- **状态徽标**：运行中 / 已停止 / 端口冲突 / 异常。
- **错误提示**：端口被占用、启动命令报错、下发后迟迟不就绪，都会在卡片上显示原因和对应日志 `logs/<id>.log`。
- 响应式布局，手机上单列、大按钮，好点。

## 三、怎么接入一个新项目（关键）

在**项目根目录放一个 `launcher.json`** 即可，启动器会自动扫描到。字段：

```json
{
  "name": "显示名称",
  "description": "一句话说明",
  "cwd": "启动命令的工作目录",
  "start": "启动命令（短命令/带 && 链；跑完即退出的那种）",
  "argv": ["python", "xxx.py", "--watch"],   // 可选：常驻守护用数组，无 shell、PID 精确
  "stop": "停止命令（可选）",
  "ports": [8080],                            // 可选：service 型按端口判活
  "healthUrl": "http://127.0.0.1:8080",       // 可选：按 URL HEAD 判活
  "trackPid": true,                           // 可选：常驻守护按 PID 判活与停止
  "startupSeconds": 5                         // 可选：判定超时窗口
}
```

- **服务型**（有端口/URL，如网站）：填 `ports` / `healthUrl`，用 `start` + `stop`。
- **常驻守护型**（`--watch` 死循环）：填 `argv`（数组）+ `trackPid: true`，停止时按 PID 杀整棵进程树。
- 已接入示例：`D:\ats-site\launcher.json`（本地站）、`D:\MyData\machine-config\launcher.json`（配置同步守护）。

## 四、设计要点（防踩坑）

1. **非阻塞**：启动/停止只下发命令立即返回，状态由前端轮询判定；HTTP 请求线程不 `sleep`，不会卡死。
2. **子进程隔离**：用 `argv` 无 shell + `CREATE_NO_WINDOW` + stdin/stdout/stderr 全重定向到日志，PID 精确、不弹窗、不拖垮启动器。
3. **判活可靠**：Windows 上用 `tasklist` 判 PID（`os.kill(pid,0)` 对 pythonw 派生进程会误判）。
4. **端口占用**：声明的端口被别的进程占着时，徽标会提示「端口冲突」并阻止重复启动。
5. **零删除**：日志、状态只增不删；`launcher.state.json` 记录各项目上次动作与 PID。

## 五、文件

```
launcher/
├── server.py            # 后端：扫描 + 启停 + 状态 + HTTP
├── index.html           # 前端：响应式界面
├── launcher.conf.json   # 监听/扫描配置
├── launcher.state.json  # 运行时状态（自动生成）
├── start.bat / stop.bat # 启停启动器
└── logs/                # 各项目启动日志
```
