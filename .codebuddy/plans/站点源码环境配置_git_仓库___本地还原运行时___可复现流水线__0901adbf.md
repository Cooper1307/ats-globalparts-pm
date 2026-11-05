---
name: 站点源码环境配置（git 仓库 + 本地还原运行时 + 可复现流水线）
overview: 把 11-03 收到的整站源码（zip 158.8 MB + 5.5 MB 数据库）纳入版本控制，并把上一会话手工搭起来的本地还原环境固化为「一条命令可重建、可冒烟验收」的基线，使「整站备份能独立运行」从口头结论变成可复现的证据。
todos:
  - id: protect-originals
    content: 登记交付原件 SHA256 清单，并把 zip/sql/密码文本排除出管理仓库
    status: completed
  - id: init-site-repo
    content: 移出 wp-config 后建 D:\ats-site 仓库，写 .gitignore 并打交付基线 tag
    status: completed
    dependencies:
      - protect-originals
  - id: harden-runtime
    content: 清理 D:\atslocal 冗余包，补 my.ini、wp-cli 与按 PID 的启停脚本
    status: completed
  - id: restore-pipeline
    content: 写 restore.ps1：指纹校验、空库导入、三步 search-replace 与 wp-config 生成
    status: completed
    dependencies:
      - init-site-repo
      - harden-runtime
  - id: smoke-test
    content: 写 smoke 断言：四 URL、主题插件、121 表、首页无线上域名残留
    status: completed
    dependencies:
      - restore-pipeline
  - id: clone-rehearsal-mysql84
    content: 补装 MySQL 8.4 并在干净目录二次还原，与 MariaDB 结果对比
    status: completed
    dependencies:
      - smoke-test
  - id: docs-ledger
    content: 用 [skill:plain-language-explainer] 写环境说明，同步 implementation 与工程线台账
    status: completed
    dependencies:
      - smoke-test
---

## 用户需求

为「后续基于原站源码等交付文件开展工作」先配好系统环境，重点是 git 仓库等基础设施。当前实际处境：11-03 已收到整站源码包（158.8 MB zip + 5.5 MB 数据库 + 后台账号），上一会话已在 `D:\atslocal` 手工搭起一套能跑的环境，但它是草台状态——没有版本控制、没有启停脚本、没有还原流程、交付原件与明文密码散落在项目管理目录里。

## 核心功能

1. **源码入库**：把整站源码（`public_html/`，4.2 万文件 / 631 MB）纳入独立 git 仓库，形成「交付基线」版本，此后我方任何改动都可追溯、可回滚、可与乙方交付件做差异比对。
2. **原件保全**：交付 zip、数据库 dump、后台账号文本各自登记指纹（SHA256）并做只读归档；`(1)` 重复副本去重；这些二进制与密码文本**不得进入任何仓库**。
3. **凭据隔离**：线上数据库密码、auth salts、SMTP 凭据、后台明文密码一律不进仓库，仓库内只保留占位符模板，真值统一存放于不入库的 `公司资料/`。
4. **环境可复现**：把本地运行环境（Web 运行器 + 数据库 + 站点管理命令行）固化为带版本号、带配置、带启停脚本的标准化目录，做到「重启电脑后一条命令起站、一条命令停站」。
5. **一键还原**：从原始 zip + dump 出发，脚本自动完成解压、建空库、导入、站点地址本地化，产出与线上一致可访问的本地站点——这才是「整站备份能独立运行」的证据。
6. **冒烟验收**：脚本自动核对首页、商品列表、登录页、接口、当前主题、数据表数量、上传图片可访问、错误日志无致命错误，全部通过才算还原成功。
7. **换机演练**：在干净目录按脚本从零重建一次，证明「只要有源码包和数据库，换任何一台机器都能把站跑起来」，而不是只有这一台能跑。
8. **文档与台账**：新增环境说明（术语 + 大白话双层，非技术同事可照做），并把项目管理侧的卡点、常用命令、目录指向同步更新。

## 视觉与使用效果

无界面改造需求。使用效果体现为：在任意 PowerShell 窗口里执行三条命令（起库、起站、冒烟），浏览器打开本地地址即可看到与线上一致的车种→部位→配件站点；`git log` 能看到一条以交付日期命名、带 tag 的基线提交；任何一次源码改动都能用 `git diff` 看清乙方原始文件被我方改了什么。

## 一、技术选型

用户已裁定：仓库放 `D:\ats-site`、运行时用 PHP 8.2 + MySQL 8.4 便携包、敏感文件一律排除只留脱敏模板、远端暂不配置只做本地。

| 层 | 选型 | 理由 |
| --- | --- | --- |
| 版本控制 | git 2.50.1（本机已有） | 用户选定；仓库级 `core.autocrlf=false` 保证 PHP 文件字节不被换行转换污染，`core.longpaths=true` 兜长路径 |
| Web 运行器 | **PHP 8.2.35 NTS VC2019 x64**（`D:\atslocal\php` 已存在，与线上 8.2.35 完全同版本） | 不重装；扩展 mysqli / pdo_mysql / mbstring / curl / gd / intl / zip 已启用 |
| 数据库 | **MariaDB 11.4.8**（`D:\atslocal` 已存在，端口 3307，库 `ats_restore` 已 121 表）→ 另补 **MySQL 8.4 便携包**做对齐复验 | 线上是 MySQL 8.4.11；先用已跑通的 MariaDB 保进度，再用 MySQL 8.4 消除保真度差异 |
| 站点 CLI | `wp-cli.phar`（新增，放运行时区 `bin\`） | 数据库导入、serialize 安全的跨表 search-replace、主题/插件/表数盘点，全部免写 SQL |
| 脚本 | PowerShell 5.1（系统自带）+ Python 3.13（冒烟断言） | 与现有 `tools/` 脚本习惯一致；不引入 Node 依赖 |
| 归档校验 | 7z（已装）+ `Get-FileHash` | 解压与 SHA256 指纹 |


## 二、实现策略

**不动已经跑通的成果，只做「分区 + 固化 + 可复现」。**

三区分离是本方案的骨架：

- **源码区** `D:\ats-site\`（git 仓库，含 `public_html/` 与全部脚本配置）——可入库、可推送、可回滚；
- **运行时区** `D:\atslocal\`（PHP / 数据库程序 / 数据目录 / CLI / 日志 / PID）——体积大、含凭据、**永不入库**；
- **原件区** `D:\MyData\projects\02_独立站\建站方交付内容\`（对方发来的 zip 与 dump）——只读保全，仓库只收录指纹清单，不收二进制。

关键判断与取舍：

1. **源码仓库根 = `D:\ats-site`，`public_html/` 作为子目录**。zip 内最长相对路径 216 字符，短根目录下绝对路径约 226 字符，安全落在 260 限制内；同时避免把脚本目录放进 Web 根被外部访问。
2. **先移走 `wp-config.php` 再 `git init`**。这是不可逆风险点：一旦提交，线上数据库密码与 auth salts 就永久留在 git 历史里，将来推私有远端必须 filter-branch 重写历史。正确顺序是：把它另存到 `公司资料\站点凭据\`（不入库）→ 仓库只留 `wp-config.local.template.php` 占位符 → 由 `restore.ps1` 生成实际文件。
3. **当前「200 是假绿」必须修掉**。现在站点能开，是靠 wp-config 里 `WP_HOME`/`WP_SITEURL` 硬覆盖；数据库里 `home`/`siteurl` 仍是 `https://atsglobalparts.com`，正文 1,408 处绝对链接仍指向线上。正确做法是删掉硬覆盖，用 `wp search-replace`（serialize 安全、`--precise`、跳过 `guid`）在库层完成本地化，从长到短依次替换 `https://www.` → `https://` → `//www.` 变体，替换后回读校验。
4. **数据库每次还原都从 dump 重建，不在旧库上打补丁**。`ats_restore` 是可抛弃的，`restore.ps1` 先 `DROP DATABASE IF EXISTS` 再建，保证多次执行结果一致（幂等）。
5. **启停脚本按 PID 文件管理进程**。上一会话遗留的 `php.exe`(48824) / `mariadbd.exe`(48376) 没有归属记录，是典型隐患；新脚本写 `run\*.pid`，启动前先探端口、发现孤儿进程先报明再处置。
6. **运维成本控制**：首次 `git add` 4.2 万文件预计几十秒、`git status` 约 1 秒级；不使用 Git LFS（本地仓库、无远端，LFS 只会增加指针复杂度）。

## 三、执行要点

- **磁盘**：C 盘仅剩 1.6 GB，所有下载、解压、数据库数据目录一律落 D 盘；7z 解压临时目录显式指定 `-oD:\`；清理 `D:\atslocal\mariadb.zip`（88 MB）与 `db.sql`（5.5 MB 重复副本）释放约 94 MB。
- **移动顺序**：停 Web 进程 → 移动 `site\public_html` → 更新脚本路径 → 重启并发冒烟。数据库数据目录不动，避免 MariaDB 启动参数与绝对路径连带问题。
- **日志**：Web 与数据库日志统一进 `D:\atslocal\run\`，按启动覆盖写（不追加大文件）；冒烟脚本读 PHP error log 与 `wp-content/debug.log`，只断言「无 Fatal/Parse error」，不搬运大段输出。
- **凭据扫描**：入库前对暂存区做敏感串扫描（线上 DB 名/用户/密码、SMTP 密码、`C3157` 明文密码串、身份证号、个人手机号、`api_key`/`token`/`secret`），断言 0 命中才允许提交；扫描只输出命中文件与行号，不打印命中的值。
- **备份前后对照**：原件 zip 的 CRC 已在验收报告确认 42,190 条 0 坏，本次不重复解压核对，只登记 SHA256 并在 `restore.ps1` 里做前置校验（指纹不符直接中止）。
- **不越界**：本轮不改站点任何主题/插件代码、不碰线上站点、不重装已跑通组件；改动只发生在版本控制与脚本层。

## 四、架构设计

```mermaid
graph TD
    A["原件区 建站方交付内容<br/>zip 158.8MB + dump 5.5MB<br/>只读 + 指纹清单"] --> B["restore.ps1<br/>校验指纹 → 解压 → 建空库 → 导入 → 地址本地化"]
    B --> C["源码区 D:/ats-site<br/>git 仓库 + tag v0-delivered"]
    B --> D["运行时区 D:/atslocal<br/>PHP 8.2.35 / MariaDB 3307 / wp-cli"]
    C --> E["start-web.ps1<br/>php -S 8080 + router.php"]
    D --> E
    E --> F["smoke.ps1<br/>8 项断言"]
    F --> G["验收结论<br/>独立可运行 = 通过"]
    C --> H["管理仓库 02_独立站<br/>只存指向说明与台账"]
```

## 五、目录结构

```
D:\ats-site\                              # [NEW] 站点源码仓库根（短路径，避开长路径上限）
├─ .gitignore                             # [NEW] 排除 wp-config、日志、缓存、备份、凭据文本；保留 uploads 图片与 languages
├─ .gitattributes                         # [NEW] `* -text` 禁止换行归一化，保证与乙方交付字节一致
├─ README.md                              # [NEW] 这是什么站、从哪份 zip 来（指纹）、怎么起、怎么还原、敏感文件在 公司资料/
├─ public_html\                           # [MOVED] 从 D:\atslocal\site\public_html 整体移入（4.2 万文件）
│   └─ wp-config.php                      # [MOVED OUT] 移到 公司资料\站点凭据\，不进仓库
├─ env\
│   ├─ env.json                           # [NEW] 唯一真源：端口 3307/8080、运行时路径、库名 ats_restore、版本号
│   ├─ start-db.ps1 / stop-db.ps1         # [NEW] 按 PID 文件启停 MariaDB，启动前探端口、幂等、失败给可读原因
│   ├─ start-web.ps1 / stop-web.ps1       # [NEW] 起 PHP 内置服务器（-t public_html + router），PID 落 run\
│   ├─ restore.ps1                        # [NEW] 一键还原：校验指纹 → 7z 解压 → DROP/CREATE 空库 utf8mb4 → 导入 → wp search-replace 三步 → 生成 wp-config
│   ├─ smoke.ps1                          # [NEW] 冒烟验收（调 env\smoke_checks.py 或内联断言），输出 PASS/FAIL 表
│   ├─ smoke_checks.py                    # [NEW] Python 断言：4 个 URL 200、首页无线上域名残留、主题=woodmart、插件数、表数 121、图片抽样 200、日志无 Fatal
│   ├─ router.php                         # [MOVED] 从 D:\atslocal\router.php 移入，补 SCRIPT_NAME 与目录索引处理
│   └─ wp-config.local.template.php       # [NEW] 占位符模板（DB 名/用户/密码/主机 + DISABLE_WP_CRON + WP_ENVIRONMENT_TYPE=local），不含任何真值
└─ docs\
    └─ 环境与还原说明.md                   # [NEW] 双区职责、启停与还原命令、故障处置、MySQL/MariaDB 差异登记

D:\atslocal\                              # [MODIFY] 运行时区（不入库）
├─ php\                                   # 保留 PHP 8.2.35
├─ mariadb-11.4.8-winx64\                 # 保留
├─ mysql-8.4.x-winx64\                    # [NEW] 补装，对齐线上 MySQL 8.4.11（阶段四）
├─ db\                                    # 保留数据目录
├─ bin\wp-cli.phar                        # [NEW] 站点 CLI
├─ my.ini                                 # [NEW] 固化端口 3307、datadir、utf8mb4、日志路径
├─ run\                                   # [NEW] pid 与 log 统一落点
└─ README.md                              # [NEW] 装了什么版本、端口、账号归属、不要删哪些目录

D:\MyData\projects\02_独立站\              # [MODIFY] 项目管理仓库
├─ .gitignore                             # [MODIFY] 增加 建站方交付内容/*.zip、*.sql、C3157*.txt、站点源码/
├─ 建站方交付内容\SHA256清单.txt           # [NEW] 入库；含 zip 与 dump 的哈希、字节数、接收时间
├─ 站点源码环境.md                         # [NEW] 指向说明：仓库在 D:\ats-site、运行时在 D:\atslocal、怎么起站
├─ implementation.md                      # [MODIFY] 卡点 1 更新为「已闭环」+ 常用命令补启停/还原/冒烟
├─ 工程线.md                              # [MODIFY] 建站交付线状态灯与下一步
├─ 进度汇报\20261103_站点环境配置_进度汇报.md  # [NEW] 本轮做了什么、证据、遗留
└─ tools\                                 # 不放站点脚本（站点脚本归 D:\ats-site\env\）
```

## 六、关键配置片段

源码仓库 `.gitignore` 需钉死的规则（其余按现有仓库风格补注释）：

```
# 凭据：真值在 公司资料\站点凭据\，永不入库
public_html/wp-config.php
**/C3157*.txt
*.env

# 运行时产物
public_html/php_errorlog
public_html/wp-content/debug.log
public_html/wp-content/cache/
public_html/wp-content/upgrade/
public_html/wp-content/upgrade-temp-backup/
public_html/wp-content/ai1wm-backups/
public_html/wp-content/uploads/**/*.log

# 保留：wp-content/uploads（439 张图 / 13 MB）、wp-content/languages（547 文件）
```

## 七、验收判据

| 编号 | 断言 | 判据 |
| --- | --- | --- |
| E1 | 源码入库完整 | `git ls-files` 计数与 zip 文件条目一致（扣除排除项），基线 tag 存在 |
| E2 | 凭据零泄露 | 全库历史敏感串扫描 0 命中；`wp-config.php` 不在 `git ls-files` 中 |
| E3 | 一键还原可重复 | 连跑两次 `restore.ps1`，两次冒烟结果一致；表数均为 121 |
| E4 | 站点真正本地化 | 首页 HTML 中不再出现 `atsglobalparts.com` 内链；删除 `WP_HOME` 覆盖后仍 200 |
| E5 | 冒烟全绿 | 4 个 URL 200、主题 woodmart active、19 插件、图片抽样 200、日志无 Fatal |
| E6 | 换机可重建 | 干净目录从原件重建一次，冒烟全绿；MySQL 8.4 与 MariaDB 结果一致 |
| E7 | 台账同步 | 卡点 1 标记闭环、常用命令可复制执行、指向说明可被非技术同事照做 |


## 八、风险与对策

| 风险 | 对策 |
| --- | --- |
| 先把 `wp-config.php` 提交进仓库，凭据永久留史 | 强制顺序：移出 → 扫描 → 才 `git init`；提交后用 `git log --all -- wp-config.php` 空结果复核 |
| 移走 `public_html` 导致运行中 `php -S` 失效 | 先停进程再移动；脚本路径全部读 `env.json`，不硬编码 |
| MariaDB 11.4 与线上 MySQL 8.4 排序规则差异（dump 含 1 处 `utf8mb4_0900_ai_ci`） | 先记录为已知差异项，阶段四用 MySQL 8.4 复验并对比表数/关键 option |
| 4.2 万文件使 git 操作变慢 | 单仓库单次提交；不做逐文件 add；`.git` 与源码同盘（D:），避免跨盘扫描 |
| 端口 3307/8080 被孤儿进程占用 | 启停脚本先读 PID 文件、再探端口，冲突时列出占用进程并明确提示，不静默杀进程 |
| C 盘 1.6 GB | 所有下载/解压/数据目录显式指定 D 盘；清理 94 MB 冗余包 |


## Agent Extensions

### Skill

- **plain-language-explainer**
- Purpose：起草《环境与还原说明》《站点源码环境.md》时执行「术语层 + 大白话层」双层结构，让非技术同事能照着启停站、按步骤还原，而不是只看得懂命令。
- Expected outcome：两份说明文档均含术语表与可直接执行的操作段落，每条命令都配「这一步在干什么、失败说明什么」的大白话解释。