# tools/ 脚本清单

> 全部为本地只读或生成类脚本，无外发、无破坏性操作。跑之前先看对应脚本顶部的 docstring。
> 统一用 `python -X utf8`（防 Windows GBK 终端崩中文与 emoji）。

## 四件前端收口（2026-11-14，四个脚本）

四个脚本共用 `REVIEW_MODE=dry|real`。改站前先备份，D 盘紧张时把输出指到 C 盘：

```powershell
$env:ATS_BACKUP_OUT = 'C:\ats-backups\db'
python tools\backup\local_backup.py --keep 10
python tools\backup\local_restore.py          # 演练能还原
```

跑法（`dry` 先打印改前改后，`real` 才写，之后再 `dry` 应为 0 命中）：

```cmd
set PATH=D:\atslocal\mariadb-11.4.8-winx64\bin;%PATH%
set REVIEW_MODE=dry&& D:\atslocal\php\php.exe D:\atslocal\bin\wp-cli.phar eval-file D:\MyData\projects\02_独立站\tools\site_fix\clean_demo_mega_menu.php --path=D:\ats-site\public_html --allow-root --user=1
```

| 脚本 | 改什么 | 退回 |
|---|---|---|
| `clean_demo_mega_menu.php` | 菜单项 29012 / 29013 / 29014 / 28970 上的演示巨型菜单 meta 摘掉，`_menu_item_design` 设 `default`。`cms_block` 732 / 8364 数据保留 | 按 dry 打印的原值加回 meta；或整库还原 |
| `fix_contact_page.php` | 页面 4439 的演示版 `_elementor_data` 与 `_elementor_element_cache` 等清掉，让自家正文成为唯一内容源 | 原值存 `C:\ats-backups\db\contact_4439_elementor_meta_20261114.json`，可逐项加回 |
| `unify_site_language.php` | 三个参数显示名、三个词条显示名改英文。内部名与 slug 一个不动 | 按 dry 对照表把显示名改回中文 |
| `build_browse_by_part_cards.php` | 首页「Browse by part」四条文字换成四张带图卡片 | `ATS_RESET=1 REVIEW_MODE=real` 还原成原来的文字列表 |

**两个已知坑**：

1. Elementor 把渲染好的 HTML 存在 `_elementor_element_cache`，前台优先读它。改了构建器数据不删这个缓存，前台不变。
2. WordPress 的 `wpautop` 会把正文换行变成 `<br>`，而 `<br>` 在 CSS 网格里被当成独立格子，卡片会被挤成错行。卡片区含 CSS 的整段 HTML 必须挤成一行输出，标签之间不留换行。

`local_restore.py` 的恢复演练只把商品 / 文章 / 用户三项当严格判定。`options` 会被 WordPress 自动增删（临时缓存、定时任务），只提示差值不参与判定，否则会误报 `RESTORE_FAIL`。

实测与退回办法见 `进度汇报/归档_202611/20261114_四件前端收口记录.md`。

## 页脚白色 logo（2026-11-15）

两步，顺序不能反：

```cmd
python tools\docs\make_white_logo.py
set PATH=D:\atslocal\mariadb-11.4.8-winx64\bin;%PATH%
set REVIEW_MODE=dry&& D:\atslocal\php\php.exe D:\atslocal\bin\wp-cli.phar eval-file D:\MyData\projects\02_独立站\tools\site_fix\fix_footer_logo_white.php --path=D:\ats-site\public_html --allow-root --user=1
```

| 脚本 | 做什么 |
|---|---|
| `make_white_logo.py` | 把原 logo 非透明像素改成白色，alpha 与形状不动，生成主图和 8 个尺寸文件到 uploads |
| `fix_footer_logo_white.php` | 注册白色版为附件（ID 32827），把 `cms_block` 1033 的图片组件 `7341eac` 换过去，清 `_elementor_element_cache` |

原图本来就是透明底，问题是图形深蓝 `RGB(0,32,96)` 撞上深蓝页脚。页头是白底，仍用原图，所以**不能改原文件**。`220x30` 那张直接把旧缩略图变白，不从方图重裁，形状才不变。

退回：

```cmd
set ATS_RESET=1&& set REVIEW_MODE=real&& D:\atslocal\php\php.exe D:\atslocal\bin\wp-cli.phar eval-file D:\MyData\projects\02_独立站\tools\site_fix\fix_footer_logo_white.php --path=D:\ats-site\public_html --allow-root --user=1
```

**判定口径两个坑**：脚本改 `_elementor_data` 不要用引用递归（`foreach (array)` 会生成副本，改不到原数组）；静态缓存会在前台访问时自动重建，`dry` 要按「缓存里是否还残留旧文件名」判定，不能按「缓存键在不在」，否则永远收敛不到 0。

详见 `进度汇报/归档_202611/20261115_页脚白色logo修复记录.md`。

## 对外文档

| 脚本 | 用途 | 命令 |
|---|---|---|
| `make_vendor_scope_docx.py` | 生成《建站需求与效果确认单》docx（8 条，每条带「回复」空位） | `python -X utf8 tools/docs/make_vendor_scope_docx.py` |
| `append_tracked_followup.py` | 在**对方回传件**上以修订痕迹追加我方待补四项；自动调用 `docx_harden` 做保护与元数据 | `python -X utf8 tools/docs/append_tracked_followup.py` |
| **`docx_harden.py`** | **通用加固工具**：给任意 docx 加文档保护 + 写文件元数据 + 打印 SHA256 指纹。不重写正文，只改 `docProps` 与 `settings`（选了例外区时另在 `document.xml` 插两个空标记） | `python -X utf8 tools/docs/docx_harden.py in.docx --out out.docx [--mode readonly] [--editable-after 锚点 --editable-before 锚点]` |
| **`verify_returned_docx.py`** | **回传核验**：查对方回的件有没有抹掉我方修订（文字是否消失、修订数是否被削减、是否被标记删除） | `python -X utf8 tools/docs/verify_returned_docx.py --mine 我方件 --returned 回传件` |
| **`.codebuddy/skills/file-hardening/SKILL.md`** | **Skill（不在本目录）**：文件加固与防冒用的完整规则——四层保护、分格式能力矩阵、硬规则、踩坑清单、交付检查表、新会话启动指令 | AI 按需自动加载，或手动读取 |

### 文档保护：三档，别搞混

| 模式 | XML | Word | WPS | 对方能做什么 |
|---|---|---|---|---|
| `tracked`（默认） | `w:edit="trackedChanges"` | ✅ 认 | ❌ **多数版本不认** | 只能以修订方式写字，接受/拒绝按钮被禁 |
| `readonly` | `w:edit="readOnly"` | ✅ 认 | ✅ 一般认 | 不能改正文，整篇只能在**批注**里回 |
| `readonly` + 例外区 | `readOnly` + `w:permStart`/`w:permEnd` | ✅ 认 | ✅ 一般认 | 指定章节内可打字（自动记修订），其余仍只读 |

> **问卷 / 确认单 / 对照表一律用第三档。** 整篇只读会把文档里「回复：」这类作答空行
> 一起锁死，对方只能加批注——2026-11-02《第二轮问题清单》就是这么错的。

> **文档保护是编辑器自觉遵守的约定，不是密码学意义上的锁。** WPS 打开 `tracked` 版可以随意编辑就是证据。
> 所以真正的兜底是 `verify_returned_docx.py` + 每次发出的 SHA256 指纹，两者都不依赖对方软件。

### docx_harden 常用写法

```powershell
# 加保护 + 写本项目标准元数据（推荐对外发只读版，WPS 兼容）
python -X utf8 tools/docs/docx_harden.py 待发.docx --out 待发_定稿.docx --mode readonly

# 待填件：只读为主，只放开第三、四节（锚点用全文唯一的章节标题）
python -X utf8 tools/docs/docx_harden.py 待发.docx --out 待发_定稿.docx --mode readonly `
    --editable-after "三、功能逐项确认" --editable-before "五、时间"

# 只看现状与指纹
python -X utf8 tools/docs/docx_harden.py 待发_定稿.docx --show

# 解除保护（对方卡住或自己要改）
python -X utf8 tools/docs/docx_harden.py 待发_定稿.docx --unprotect

# 只写元数据、不加锁
python -X utf8 tools/docs/docx_harden.py 待发.docx --no-protect
```

**共同约束**

- 文案是唯一真源：前者改 `SECTIONS`，后者改 `APPEND_ITEMS`
- **生成后自动回读断言**，任一不通过即非零退出、不产半成品
- 目标文件被 Word / WPS 打开时会报「无法写入」并退出，不会写坏原文件
- 对外文案不出现费用类字样（`MONEY_WORDS` 硬拦）
- 口令**不写在脚本里**：取 `--password` → 环境变量 `DOCX_PROTECT_PWD` → `公司资料/文档口令.md`

**解除保护**（对方卡住或口令对不上时）：

```powershell
python -X utf8 tools/docs/append_tracked_followup.py --unprotect "定稿/xxx.docx"
```

## 域名与邮件

| 脚本 | 用途 | 命令 |
|---|---|---|
| `check_domain_whois.py` | 三段式查域名：WHOIS（注册商） / **RDAP（注册局实时，锁以它为准）** / 解析（223.5.5.5 + 权威 SOA） | `python -X utf8 tools/checks/check_domain_whois.py atsglobalparts.com` |
| `probe_mail_receipt.py` | **只读**探测邮箱是否存在（只走到 RCPT 就断开，绝不发信） | `python -X utf8 tools/checks/probe_mail_receipt.py` |

> ⚠️ 别用 `nslookup ... 8.8.8.8` 代替第一条 —— 本机会误报「域名不存在」（代理/fake-ip 干扰）。

## 会议

| 脚本 | 用途 | 命令 |
|---|---|---|
| `transcribe_meeting.py` | 本地 CPU 转写录音（不依赖付费服务） | `python -X utf8 tools/checks/transcribe_meeting.py <音频>` |

> 转写结果**必须核对说话人**：2026-10-30 那份曾把老板与负责人完全记反，见 `01_录音与沟通记录/清单核验探讨录音转写结果.md` 顶部说明。

## 本地站改动脚本（先看再跑）

四个脚本共用一套约定：**模式从环境变量 `REVIEW_MODE` 读，只认 `dry` / `real`**。
`dry` 只打印命中清单与条数、不写库；`real` 才写入并打印完成标记；正式跑后再 `dry` 应该是 0 命中。
动库之前先跑 `python tools\backup\local_backup.py` 备份，并用 `python tools\backup\local_restore.py` 演一次能还原。

| 脚本 | 改什么 | 退回办法 |
|---|---|---|
| `align_nav_vehicle_entries.php` | 主导航与移动导航各补五个英文车种入口 | 删 32815–32824 十个菜单项，或用备份还原 |
| `clear_home_demo_widgets.php` | 首页四个演示部件移到停用区 | 后台「外观 → 小工具」拖回 `sidebar-1` |
| `apply_vehicle_models.php` | 按标题给商品挂适用车型属性、改英文词条名、合并重名 | 用备份还原，或按 dry 清单逐件清属性 |
| `apply_category_rules.php` | 新增电气类、分类改英文名、合并同义类、纠 7 件错放 | 用备份还原 |

命令形状（PowerShell 里用 `cmd /c` 包一层最稳）：

```cmd
set PATH=D:\atslocal\mariadb-11.4.8-winx64\bin;%PATH%
set REVIEW_MODE=dry
D:\atslocal\php\php.exe D:\atslocal\bin\wp-cli.phar eval-file ^
  D:\MyData\projects\02_独立站\tools\site_fix\align_nav_vehicle_entries.php ^
  --path=D:\ats-site\public_html --allow-root --user=1
```

把 `dry` 换成 `real` 才写入。**`wp eval-file` 下 `$args` 是空的、`__DIR__` 指向临时目录**，所以模式只能走环境变量、路径写死。`wc_csv_import.php` 是例外，它仍用 `$args` 收 CSV 路径与模式。

四批改动、实测数字与验收结果见 `进度汇报/归档_202611/20261113_一期界面基准对齐记录.md`、`归档_202611/20261113_首页演示小工具清理记录.md`、`归档_202611/20261113_车型与类目真动手记录.md`。

## 云端推进脚本（凭据零接触）

两个脚本共用环境变量 `ATS_PROBE_MODE=dry|real`：`dry` 只打印、不登录不写入；`real` 才执行。

| 脚本 | 做什么 | 边界 |
|---|---|---|
| `verify_vendor_export.py` | 把建站方 11-13 发来的线上库导出导进一次性验证库 `ats_vendor_check`，逐表盘点订单客户，验完删库 | 只导验证库，不碰正式库 `ats_restore`、不碰线上库、不起站；口令经 `MYSQL_PWD` 环境变量 |
| `ftp_probe_upload.py` | 往线上网页根新增一个 45 字节静态小文件，验生效后**同一进程内立刻删除**并验消失 | 只发 `STOR` / `DELE` 两个写命令，上传前查同名，绝不覆盖；凭据从 `ATS_FTP_USER` / `ATS_FTP_PASS` 读 |

```powershell
$env:ATS_PROBE_MODE = 'dry'
python tools\data_ops\verify_vendor_export.py

$env:ATS_FTP_USER = '...'; $env:ATS_FTP_PASS = '...'
$env:ATS_PROBE_MODE = 'real'
python tools\ftp\ftp_probe_upload.py
```

`ftp_probe_upload.py` 的连接照抄 `ftp_readonly_probe.py`：`FTP_TLS` → `connect(HOST,21)` → `login()` 单次调用，Python 3.13 的 `login()` 内部自己升级 TLS，手动再 `auth()` 会被服务器回 5xx。结果文件写在临时目录，不入 git。

三份记录与口径见 `进度汇报/归档_202611/20261113_线上导出库验还原与盘点记录.md`、`归档_202611/20261113_地址替换方案.md`、`归档_202611/20261113_试传与退回记录.md`。

## 前端显示修复

`fix_frontend_display.php` 用 `REVIEW_MODE=dry|real`，改四项（2026-11-13 浏览器实测后）：

| 改动 | 存在哪 |
|---|---|
| 五个车种入口并成 `Shop by Vehicle` 二级菜单 | 菜单 67 / 68 的 `nav_menu_item` |
| 首页关掉「Home」大标题横幅 | 首页 32814 的 `_woodmart_title_off` |
| 关掉浮动 EN 英国旗切换器 | `GTranslate` 选项的 `floating_language_selector` / `widget_look` |
| 清空模板假地址假电话 | Header Builder 选项 `whb_header_383034` 的两个 infobox |

跑法同上面的本地站脚本：`set REVIEW_MODE=dry` 看命中，改 `real` 才写，之后再 dry 应全 0。改站前先跑 `python tools\backup\local_backup.py`。实测与退回办法见 `进度汇报/归档_202611/20261113_前端显示问题修复记录.md`。

前端要看真实排版时，用本机 Chrome 无头渲染截图，不要只抓 HTML 文本：

```cmd
C:\Progra~1\Google\Chrome\Application\chrome.exe --headless=new --disable-gpu ^
  --no-proxy-server --window-size=1440,900 --virtual-time-budget=20000 ^
  --screenshot=输出.png http://127.0.0.1:8080/
```

手机视口别直接用 `--window-size=390,844`（裁切是假象），要用 390 宽的同源 iframe 容器页测，或按 `scrollWidth / clientWidth` 判断有没有真溢出。

## 站点语言与顶栏清理

`fix_site_language_icons.php` 用 `REVIEW_MODE=dry|real`，改四处（2026-11-14）：

| 改动 | 存在哪 |
|---|---|
| 前台语言 zh_CN 改 en_US | 选项 `WPLANG` |
| 管理员后台保持中文 | 用户 1 的 `locale` meta |
| 删掉顶栏两个空图标 | Header Builder `structure/content/2/content/2/content` 索引 0、1 |
| 删掉指向空菜单的顶栏元素（`Wrong menu selected`） | Header Builder 元素 id `qyxd33agi52wruenrb9t` 与同列 divider |

**坑一**：`update_option('WPLANG', ...)` 对这个选项**不生效**，必须 `$wpdb->update()` 直写 `wp_options` 行，再清 `WPLANG` / `alloptions` / `notoptions` 的对象缓存。

**坑二**：`get_locale()` 与 `get_user_locale()` 是两条路——前台走 `get_locale()`（读 `WPLANG`），后台走 `get_user_locale()`（读用户 locale）。所以前台英文、后台中文可以共存；但未登录的登录页仍是英文。

跑法同上面的脚本，改站前先跑 `python tools\backup\local_backup.py`。实测与退回办法见 `进度汇报/归档_202611/20261114_站点语言与顶栏清理记录.md`。

## 首页车种入口与站点修复（2026-11-14）

三个脚本统一 `REVIEW_MODE=dry|real`，改站前备份 `db_20261114_1726.sql` 并演练 `RESTORE_PASS`：

| 脚本 | 改什么 | 退回 |
|---|---|---|
| `fix_menu_order.php` | 主导航 term 67 与手机导航 term 68 的 `menu_order`，父项 9 改 3、Contact Us 挪到 9 | 按 dry 打印的旧值改回，或用备份还原 |
| `fix_category_slug.php` | term 96 别名 `%e6%95%b4...` 改 `complete-machines`，核 256 件归属不变 | slug 改回旧值，或用备份还原 |
| `build_home_vehicle_cards.php` | 往首页 32814 正文插入五张车种卡片（用现有商品主图） | `ATS_RESET=1 REVIEW_MODE=real` 把正文还原成 1233 字节原文 |

命令形状：

```cmd
set PATH=D:\atslocal\mariadb-11.4.8-winx64\bin;%PATH%
set REVIEW_MODE=dry
D:\atslocal\php\php.exe D:\atslocal\bin\wp-cli.phar eval-file ^
  D:\MyData\projects\02_独立站\tools\site_fix\build_home_vehicle_cards.php ^
  --path=D:\ats-site\public_html --allow-root --user=1
```

**两个必须记住的坑**：

1. **WordPress 的 `wpautop` 会把正文里的换行转成 `<br>`**，而 `<br>` 在 CSS grid 里会被当成一个独立格子，把五张卡挤成 3+2 两行。所以卡片区 HTML（含 CSS）必须挤成一行输出，标签之间不留换行。
2. **替换标记不能用落在标签中间的注释**，否则整段替换会残留半截 `<style>`，脚本再 dry 永远不收敛。用完整的 `<style id="...">` 开标签当起点，终点用紧跟结束 div 的注释。

另外 `wp eval-file` 里不能用 `\n` 写死锚点（库里是 CRLF），要用单个 `<h2>` 之类不依赖换行的标记，并校验出现次数为 1。

实测与截图见 `进度汇报/归档_202611/20261114_首页车种入口与站点修复记录.md`。

## 商品卡片样式（2026-11-14 续）

`fix_product_hover.php` 用 `REVIEW_MODE=dry|real`，把主题选项 `products_hover` 从 `info` 改成 `standard`：

- `info`（Full info on image）是「Home Tools」演示站留下的设置，主题源码里 `.top-information` 就是 `position:absolute; top:25px`，标题会浮在图片上，配件目录看着像坏掉。**这不是 CSS 坏了，是选错样式**。
- `standard`（Standard button）把标题、价格、按钮放回图片下方常驻，配套 CSS 已在主题里，不需要新增文件、不改源码、不写自定义 CSS。
- 只改 `xts-woodmart-options` 数组里的一项，改完清 `xts-%-css-data` 等主题 CSS 缓存（实测 12 项）。改站前先备份。

退回：把 `products_hover` 改回 `info`，或用备份还原。

## 用 IDE 内置浏览器看本地站

命令行截图只适合留档，看问题优先用 IDE 内置浏览器（`preview_url`，只接 HTTP/HTTPS）：本地站 `http://127.0.0.1:8080/` 在跑时直接打开首页、分类页、筛选页，能直观看到真实浏览器里的懒加载图与悬停效果。注意无头 Chrome 截图里 `loading="lazy"` 的图偶尔不触发，别误判成缺图，直接请求图片 URL 验 200 即可。

## 备份输出目录（D 盘紧张时）

`local_backup.py` 默认把数据库备份写到 `D:\ats-site\env\backup`，并要求该盘至少 200 MB 空闲。D 盘只剩几十 MB 时可用：

```powershell
$env:ATS_BACKUP_OUT = 'C:\ats-backups\db'
python tools\backup\local_backup.py --keep 10
```

空闲检查会跟着实际输出盘走，自动建目录。凭据仍在 `wp-config.php` 里读进内存，不写备份文件之外的地方。

## 页脚演示残留清理（2026-11-14）

| 脚本 | 改什么 |
|---|---|
| `clean_footer_demo.php` | `cms_block` 1033 的演示文本换成官方信息、三个空小工具移到停用区 |
| `clean_footer_branding.php` | 1033 的 WoodMart logo 换自有附件 32344、关 prefooter 横幅、关 GTranslate 下拉 |

两个脚本都是 `REVIEW_MODE=dry|real`，real 后再 dry 应为 0 命中。

**关键坑**：Elementor 会把渲染好的 HTML 存进 `_elementor_element_cache`，前台优先读缓存。改了 `_elementor_data` 而不删这个 meta，前台**不会变**。两个脚本 real 时都会 `delete_post_meta(1033, '_elementor_element_cache')`，并把缓存纳入命中判定。

改站前备份 `C:\ats-backups\db\db_20261114_1930.sql`（D 盘紧张时写到 C 盘）。实测与退回办法见 `进度汇报/归档_202611/20261114_页脚演示残留修复记录.md`。

## 设计 MCP 速查

`C:\Users\Lenovo\.codebuddy\mcp.json` 里 `magpie` 是 HTTP 网关，设计相关工具通过它调用，**不用逐个加服务**：

```
mcp_call_tool(magpie, find_tools, {"query": "design image screenshot"})
mcp_call_tool(magpie, call_tool, {"name": "magpie-vision__analyze_image",
              "arguments": {"image": "<绝对路径>", "prompt": "..."}})
```

实测可用：`magpie-vision__analyze_image`（读截图成文字）、`magpie-image__generate_image`（生成图）、`magpie-web-search__web_fetch`。未连接：`magpie-browser__browser`（要装 Magpie 浏览器扩展）、`rea__inspect_web_page`（要显式 CDP 地址）。配置说明与八步解析流程见 `进度汇报/归档_202611/20261114_设计MCP接入评估与工作流.md`。

## 一次性资产（`tools/_rare/`，2026-11-16 治理归档）

低频/一次性资产收在 `tools/_rare/`，**只移动未删除**，路径已同步；日常脚本仍在本目录。

| 资产 | 当时干了什么 |
|---|---|
| `_rare/_inspect_theme.py` | 查参考站主题与插件（发现 chenkenauto 是 Astra + ymm-search） |
| `_rare/_analyze_local_html.py` | 分析本地保存的站点 HTML |
| `_rare/_selftest_embed.py` | 嵌入模型自检（模型在 `_rare/models/`） |
| `_rare/models/campplus_zh_en_16k_advanced.onnx` | 说话人分离模型（28 MB，不入库）。meeting-transcript 技能要用时从这里取 |

这些不对应日常流程，别当常规工具用。

---

## 工作区日常维护（2026-11-16 治理新增）

| 脚本 | 用途 | 命令 |
|---|---|---|
| `archive_old_reports.py` | 把 `进度汇报/` 里够老的日记按月归进 `归档_YYYYMM/`（默认 14 天前；4 份长期口径文件在 KEEP 名单里永不归档）。只移动不删除 | `python -X utf8 tools/checks/archive_old_reports.py --dry` 先看，去掉 `--dry` 执行 |
| `search_shell_memory.py` | 查 `.codebuddy/memory/` 壳经验库（金额写法、对外措辞等验证过的做法）。**动手前先查** | `python tools/checks/search_shell_memory.py <关键词>` |
| `cdisk_health_check.ps1` | C 盘余量体检，可用低于 15% 就该清一次（背景见 `C盘清理/`） | `powershell -File tools\checks\cdisk_health_check.ps1` |

`_sync_archive_refs.py` 是上轮归档配套的一次性引用同步脚本，已用完，留着备查不必再跑。

## 加新脚本的约定

1. 文件名动词开头，`snake_case`；一次性探查用 `_` 前缀；
2. 顶部 docstring 写：用途、用法、设计约定、依赖；
3. 生成类脚本**必须带回读断言**：产出后重新打开校验关键内容，失败非零退出；
4. 不改用户已有的二进制文件——先比对再覆盖，宁可报错也不静默覆盖。
