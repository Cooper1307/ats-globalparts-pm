---
name: 20 条试导：验证 WooCommerce CSV 导入链路
overview: 用已生成的全量 CSV 前 20 行做一次真实试导，验证三件事：商品能建出来、图片能从阿里 CDN 自动抓取、分类与属性不报错。试导前先备份数据库，试导后逐项核对，出问题可完整退回。
todos:
  - id: prepare-and-backup
    content: 确认环境在跑、记商品数基线、导出数据库备份、生成 20 行试导 CSV
    status: completed
  - id: write-import-script
    content: 写 wc_csv_import.php：显式列名映射、切管理员身份、支持只解析模式
    status: completed
    dependencies:
      - prepare-and-backup
  - id: dry-run-verify
    content: 跑只解析模式，核对字段映射、图片地址切开、自定义列已跳过
    status: completed
    dependencies:
      - write-import-script
  - id: run-real-import
    content: 正式导入 20 条，逐条记录商品 ID 与图片抓取成败
    status: completed
    dependencies:
      - dry-run-verify
  - id: verify-result
    content: 核对商品数 13→33、分类清单、属性完好、抽查 3 个详情页
    status: completed
    dependencies:
      - run-real-import
  - id: write-record-and-sync
    content: 用 [skill:plain-language-explainer] 写试导记录，同步工程线 L3，用 [skill:ai-memory-durable-pages] 记里程碑
    status: completed
    dependencies:
      - verify-result
---

## 产品概述

把店铺导出的 221 条商品数据，先拿其中 20 条在本地站上真实导入一次，验证「数据能进站、图片能自动抓取、分类和筛选不乱」。这是全量导入前的试水，做完给出能不能继续全量的结论。

## 核心功能

- 只导 20 条，现有 13 个商品一个不动，成功也不自动接着导全量
- 导入前先存一份数据库原样，出问题能完整退回；另有「只删这 20 条」的轻量退法
- 逐项记录：建了几个商品、图片抓成功几张失败几张、有没有多建重复分类、车型属性有没有被弄坏
- 抽查 3 个商品详情页能打开、字段齐全
- 写一份大白话试导记录，同步项目台账，明确「建议继续全量 / 暂缓」及理由

## 边界

整机仍按上一轮口径：导入但不当主力，归到「整机设备」单独分类。缺价格的留空不编造。不删演示商品、不装插件、不改主题、不动线上站。已挂起的三件（域名续费、乙方凭证、企业邮箱）不碰。

## 技术栈

沿用现有环境，不引入新工具、不装插件。

| 用途 | 具体 |
| --- | --- |
| 站点 | WordPress 7.1.4 + WooCommerce 11.2.1 + Woodmart 8.5.5，PHP 服务端渲染 |
| 数据库 | MariaDB 11.4.8，端口 3307，库名 `ats_restore` |
| 命令行 | wp-cli `D:\atslocal\bin\wp-cli.phar`，PHP `D:\atslocal\php\php.exe`，必须带 `--path=D:\ats-site\public_html --allow-root` |
| 导入能力 | WooCommerce 核心自带 `WC_Product_CSV_Importer`（`includes/import/class-wc-product-csv-importer.php`），**不需要人工点后台** |
| 数据文件 | `d:\MyData\projects\02_独立站\配件导出_全量_221条.csv`，221 行 29 列，UTF-8 带 BOM，SKU 221/221 唯一 |
| 转换脚本 | `tools/build_wc_csv_from_raw.py`，已支持 `--limit` |
| 图片来源 | 阿里 CDN 原始地址，实测单张 HTTP 200、125851 字节、0.43 秒 |


## 实现方式

**核心取舍：用命令行导入，不点后台。** 理由是能留完整输出、能分「先只解析不写入」和「正式写入」两步、失败可精确控制。后台 Import 作为备选保留，不作为主路径。

**分两步走，先验证再写入**：`WC_Product_CSV_Importer` 构造时传 `parse=true` 只解析，检查解析出来的字段是否正确（尤其列名有没有被认出来、图片地址有没有被切开）；确认无误后重新构造、`parse=false` 并调 `import()` 真正写入。这样 20 条里若列名有问题，不会先写进库再返工。

### 本轮读源码确认的三件事（直接决定脚本怎么写）

1. **必须显式传列名映射。** `set_mapped_keys()` 里 `isset($mapping[$key]) ? $mapping[$key] : $key`——不传 `mapping` 时列名保持原样（如 `Attribute 1 name`、`来源商品ID`），`set_parsed_data()` 会把它们当成无用的 data 键，字段全部落空。映射规则在 `includes/admin/importers/mappings/default.php`：`Attribute %d name → attributes:name`、`value(s) → attributes:value`、`visible → attributes:visible`、`global → attributes:taxonomy`；其余标准列（`Type/SKU/Name/Published/Regular price/Categories/Images`...）按同名映射。`来源商品ID`、`原始标题`、`缺失项` 三列是我们自己加的自查列，**映射成空字符串**，让 `empty($mapped_keys[$id]) → continue` 直接跳过，不污染商品数据。

2. **必须切到管理员身份。** `parse_categories_field()` 第 515 行 `if ( ! current_user_can( 'manage_product_terms' ) ) break;`——wp-cli 默认无登录用户，分类会全部建不上；图片附件的抓取同样受影响。脚本开头 `wp_set_current_user( 1 )`（或命令带 `--user=1`）。

3. **分类按名复用，不会建重复。** 第 519 行 `wp_insert_term()`，若返回 `term_exists` 就取已有 term id（522–525 行）。所以库里已有的「车身」「轮系」「手柄」等中文分类会被复用，`手柄 > 操纵开关` 按 `>` 解析成两级（510 行 `explode('>')`），也能对上已建好的层级。**「整机设备」是库里没有的新分类，会被新建一个**——这符合上一轮「整机单独归类」的口径，允许。执行后仍要列出「新建了哪些分类」逐项核对，防止中文名细微不一致导致意外多建。

### 执行顺序

```
确认 3307/8080 在跑、记商品数基线 13、导出数据库备份
   ↓
用 --limit 20 生成试导 CSV（单独存一份便于复现）
   ↓
写导入脚本：显式 mapping + wp_set_current_user(1)
   ↓
第一步 parse=true 只解析，检查字段映射与图片地址
   ↓
第二步 import() 正式写入 20 条（update_existing=false，绝不碰现有 13 个）
   ↓
核对商品数 13→33、图片成功/失败数、分类清单、属性、抽查 3 个详情页
   ↓
写记录、同步工程线 L3、记里程碑
```

## 实现说明（防踩坑）

- **PowerShell 单行命令里的 `$变量` 会被外层 shell 吃掉**：需要变量的一律写成 `.php` / `.ps1` 文件执行；本次主要逻辑放 PHP 文件，避开这个坑。
- **临时 PHP 文件写 UTF-8 不带 BOM**：用 `[System.IO.File]::WriteAllText` + `UTF8Encoding($false)`；带 BOM 会让 PHP 首行输出异常。
- **`eval-file` 的额外参数在 `$args` 数组里，不在 `$argv`**：脚本读 `$args[0]` 拿 CSV 路径，回退 `$argv[1]`。
- **`$pid` 是 PowerShell 只读保留变量**：一律用 `$procId`。
- **`curl` 在 PowerShell 是别名**：真 curl 写 `curl.exe`。
- **图片列**：CSV 用逗号分隔，导入器 `explode_values()` 会切开；每张单独记成功/失败，不整批算「成功」。阿里 CDN 限流或文件名特殊字符是本次最大不确定点，若失败率高二话不说停下报原因，不反复重试。
- **价格口径**：试导 20 条里含 3 条空价格，导入器会写成「无价格」而非 0 元，正好符合「询价」口径，比之前单条脚本好。有实小数的（如 438.43）原样保留，不四舍五入。
- **`update_existing=false`**：按 SKU 撞上现有商品时不覆盖。这是保护现有真实件 29046 的关键。
- **失败即停**：任一步报错，把终端原文记进记录并写清原因，不反复重跑（重跑会重复抓图）。
- **退回优先用轻量方式**：按这 20 条 SKU 列表删除，不动整库；只有数据库被弄坏才用备份整库恢复。

## 架构设计

不改架构，沿用既有三层分工：

```mermaid
flowchart TD
    A[项目文档层<br/>02_独立站<br/>CSV / 记录 / 台账] -->|数据| B[源码层<br/>D:\ats-site\env<br/>导入脚本 + wp-cli]
    B -->|命令| C[运行层<br/>D:\atslocal<br/>PHP / MariaDB / wp-cli 本体]
    C -->|写入| D[(ats_restore 库<br/>3307)]
    D -->|呈现| E[站点 8080<br/>详情页 + 筛选]
    F[阿里 CDN 图片] -.->|抓取入库| D
```

数据流：20 行 CSV → 导入脚本显式映射 → `WC_Product_CSV_Importer` 解析并写入 → 商品表 + 附件表 → 站点 8080 呈现 → 抽查脚本回读判定。

## 目录结构

```
d:\MyData\projects\02_独立站\
├── tools\
│   ├── build_wc_csv_from_raw.py              [不改，仅调用] 用 --limit 20 出试导 CSV；可复跑
│   └── wc_csv_import.php                     [新建] 导入脚本。显式列名映射、wp_set_current_user(1)、
│                                              支持 --dry 只解析不写入 / 正式写入两种模式、
│                                              逐条输出 SKU/ID/图片成败/分类名，写日志到 stdout
├── 试导_20条.csv                             [新建] 从全量 CSV 取前 20 行，单独存便于复现
├── 配件导出_全量_221条.csv                   [只读] 全量数据，本次不改
├── 进度汇报\
│   └── 20261109_20条试导记录.md              [新建] 导入命令、parse 验证结果、逐项数据、图片成败清单、
│                                              新建分类清单、属性影响、3 个详情页抽查、是否建议继续全量
└── 工程线.md                                 [改] L3 条目补「20 条试导」结论

D:\ats-site\
├── env\
│   └── backup\
│       └── 试导前_20261109-HHMM.sql          [新建] 导入前数据库原样，供完整退回
└── public_html\wp-content\uploads\2026\11\  [受影响] 新抓的图片落这里，约 100 张含缩略图

C:\Users\Lenovo\.codebuddy\projects\d-MyData-projects-02_独立站\memory\
└── project_current_state.md                 [改] 补试导结论，避免下次续接重复试
```

## 成功标准

1. 20 行全部导入，商品数 13 → 33，无报错、无跳过
2. 图片成功/失败有确切数字与失败清单（不写「大概都成了」）
3. 列出新建了哪些分类；除「整机设备」外不出现意外的新分类
4. 已建的 3 大类 / 10 小类 / 3 属性 / 5 车型值保持完好
5. 抽查 3 个商品详情页可打开、标题货号图片分类齐全
6. 现有 13 个商品（12 演示 + 真实件 29046）一条未改

## Agent Extensions

### Skill

- **plain-language-explainer**
- Purpose: 把 `20261109_20条试导记录.md` 写成老板能直接看懂的大白话，术语后补上通俗解释和下一步动作，符合项目「禁工程行话、结论先行」的硬要求。
- Expected outcome: 记录里不出现「基线/门禁/断言/幂等/回滚/落盘」等词，非技术读者能看懂「下一步点哪里、要不要继续全量」。
- **ai-memory-durable-pages**
- Purpose: 把「20 条试导已完成、结论是继续/暂缓、商品数与图片成败」写进项目长期记忆。
- Expected outcome: 项目记忆里留有一条可检索的里程碑，含试导时间、商品数、图片结果、是否建议全量；下次续接或并发对话不会重复试导。