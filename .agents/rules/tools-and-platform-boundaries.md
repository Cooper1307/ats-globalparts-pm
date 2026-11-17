---
trigger: model_decision
description: 判断任务该用命令行脚本、浏览器还是让站长本人手工点网页，或涉及敏感目录、本地站点 D:\ats-site 与本机装包排坑时加载
---

# 工具边界与本机环境规矩

详细对照与原因见 `.codebuddy/rules/工具与平台边界.md`。

## 三层操作怎么分工
| 方式 | 适合做的事 | 怎么用 |
|---|---|---|
| **脚本与命令行（优先）** | 域名与收信只读探测（`tools/checks/check_domain_whois.py`、`tools/checks/probe_mail_receipt.py`）、确认单生成与回传核验（`tools/docs/make_vendor_scope_docx.py`、`tools/docs/verify_returned_docx.py`）、经验检索（`tools/checks/search_shell_memory.py`）、本地站点起停与体检（`D:\ats-site\env\start-db.ps1` / `start-web.ps1` / `health.ps1` / `smoke.ps1`） | 用系统 Python（`python -X utf8 …`，3.13，已含 python-docx/sherpa-onnx 等）或配套脚本。工作区原 `.venv` 是 scrapling 半成品环境，2026-11-16 治理时已删，需要抓取时再重建（`python -m venv .venv`）；在 `D:\ats-site` 改外观与模板只走 `woodmart-child` 子主题与 `mu-plugins` |
| **浏览器子助手** | 检查本机预览站点 `http://127.0.0.1:8080` 的实际画面，或核对公开模板演示效果 | 不代做账号注册、后台改密、绑定收款或付款 |
| **必须站长本人点** | 阿里云账号与域名续费/解析、PayPal / tawk.to / 企业邮箱注册与验证码、对建站方或客户发正式消息/邮件、线上部署 | 助手只把步骤写到“现在点哪里” |

## 本机只读与保密边界
1. **绝不入 Git、绝不外传**：`公司资料/`、真实 `wp-config.php`、`env/.env.local`、商品图 `uploads/`、`env/backup/`、会议录音原件。
2. **只读保全**：`建站方交付内容/` 里的原始交付物一个字节不动。
3. **兼容件不动**：`D:\ats-site` 根目录的 `package.json`、`.npmrc`、`dev-server.js` 保持原样，不在上面另搭前端；真实站点仍是 PHP。
4. **线上操作已放开，支付仍禁**：线上服务器（含文件和数据库）助手可自行操作（2026-11-17 站长定），仍受不索要含口令配置文件红线约束；任何情况下不改支付配置，不重跑 464 件商品全量导入脚本。

## 本机装包与排坑经验
- 用 `uv` 或 `pip` 装依赖、跑构建若遇到奇怪报错，先清空可能被外部工具注入的 `PYTHONPATH` 再试（PowerShell：`$env:PYTHONPATH = ""`，cmd：`set "PYTHONPATH="`）。
- 本机安装新软件优先落 `D:\MyData\installations`，不占 C 盘。
- 关于 `.mcp.json`：里面的通用外接工具以个人全局配置为主，本工作区不在项目里硬挂本机绝对路径，避免不同机器或上下文工具过多拖慢速度。
