# Handoff · 2026-12-01 · 助手修复+部署已完成（未提交）/ 四期摸底进行中

## 一句话
任务 A（修 /assistant/ 三伤 + 重新构建 + 上线）**全部完成并已线上验证通过，但还没 git 提交**。
任务 B（四期 OE 摸底 + 反链体检）数据已跑完、结论已有，**两份报告文件还没写**。
插进来的 AccioWork 重导：已答"距上次 22 天"+ 已写好新指令 md + 基线 CSV，**zip 还没打包**。

## 已完成（任务 A，全部线上验证过）
改了 4 个文件，在原型仓 `d:\MyData\projects\02_独立站\配件查询助手原型\`：
1. `src/App.jsx`：
   - import 增加 `findCrossLinkedProducts, buildProductJsonLd, buildFindMoreFallback`
   - `DetailDrawer` 加 prop `staticProducts=[]`（调用点传 `staticProducts={staticProducts}`，见文件末尾）；useEffect 里先 `staticProducts.find(...)` 命中就本地拼 `{...base, group:hit.categories, crossLinked, jsonLd}` 并 return，未命中才 fetch `/api/...`。依赖数组加 `staticProducts`。
   - 静态搜索分支 `runStatic` 里 list 为 0 且有 kw 时 `buildFindMoreFallback(all,{...})` 塞进 `setResult({... findMore})`
   - 文案 464→460 两处（`meta?.total ?? 460`；拍照找件 hint）
2. `tools/export-static-data.mjs`：加 `EXCLUDED_SKUS`（5 件下架：1601781321962/1601962547070/ATS-PUW8075-6204-B/1601722826496/1601892146620）+ `SKU_FIXUPS`（把 -B 行改号成 ATS-PUW8075-6204 并换站内主图）→ 导出 460 件
3. `index.html`：两处 meta 464→460
4. `smoke-test-static.mjs`（新建）：纯静态冒烟 6 项全过
5. 构建链：`npm run build` → `node tools/export-static-data.mjs`（460）→ bundle `index-BHWQcfcO.js`
6. 单测 `node --test src/config/siteConfig.test.mjs` 16/16；Node 冒烟 `node smoke-test.mjs` 10/10
7. 部署：`python -I d:\ats-local-tmp\deploy_assistant_20261201.py`（ATS_DEPLOY_MODE=real）→ 15/15 上传 + HTTPS 回拉 md5 全 OK
8. 线上复核：`?cb=` 拿新 index 引 index-BHWQcfcO.js + 有460无464；products.json count=460、TV 不在、承载轮在；meta total=460；bundle 内含 ats-product-jsonld/crossLinked/findMore 特征；bundle md5 `5a7582809b901b429eb8e080e6fe1de3`（线上=本机）

## 待办（按优先级）
### 1. git 提交（A 已完成必须先提交，否则丢）
- 原型改动属文档仓 `d:\MyData\projects\02_独立站`（配件查询助手原型在文档仓内）。`git add` App.jsx / export-static-data.mjs / index.html / smoke-test-static.mjs，中文提交信息，推 main，`git ls-remote` 核 hash。
- 线上 `D:\ats-site\public_html\assistant\`（源码仓）已换文件：`git -C D:\ats-site add public_html/assistant`（24 跟踪文件里变化的：index.html、assets 新 bundle、删旧 bundle、data/*.json、可能 sw.js）→ 提交推 master。**注意**：dist 的 assets 文件名带 hash，旧 index-CR8Bky6q.js 要 `git rm`，新 index-BHWQcfcO.js 加进来；用 `git status` 看清别漏删旧。

### 2. 任务 B 两份报告（数据已跑完，照抄进文件即可）
#### B2 反链覆盖率（已算，来源：dist/data/products.json + 复刻 findCrossLinkedProducts 口径）
- 在售 460：整机设备 273 / 配件 187（轮系63 电气电池67 车身41 手柄16）
- 名义覆盖 100%（算法总有兜底），**真实有依据（共车型或同载重≥15分）147/187 = 79%**；40 件配件（21%）仅靠"有价格+3分"兜底，top 全是 AC15 = 无依据
- 盲区：无载重 324/460(70%)、无车型 56(12%)、双空 46(10%)
- 整机↔配件：整机自身有车型可被链 258/273
- 写成 `进度汇报/20261201_反链覆盖率体检.md`
#### B1 OE 摸底（抽样已做，正式脚本+报告未写）
- 关键发现：站内"OEM"绝大多数是"可定制 OEM/ODM"营销词，**不是件号**（试扫 249/464 含 OEM 形串，噪声极大，会把 Number/Electric/None/China 吞进来）
- 真正可提炼的件号在：① 规格表 `Model Number:` 字段（如 GE16ES、6205RS、S-1850-0059）② 标题形码（CBD15-170H2LI）③ `for HELI/LIDA`、`fit HANGCHA` 适配段
- 适配品牌词：HELI/HANGCHA/TOYOTA/NISSHINBO/COMATSA/CLARK/HYUNDAI/DOOSAN/EP/LIDA/NIKKO/LIZHIYO/TCM
- 正式做法：写 `tools/data_ops/dryrun_oe_scan.py`（仿 dryrun_attribute_fill.py，纯 SELECT 本机库 460 件 title+content+excerpt），分 A/B/C 档（A=Model Number 字段值且形似件号；B=fit/for+品牌+型号；C=仅 OEM 营销词/无），滤泛词表；出 `进度汇报/20261201_OE适配号候选_只读.md`
- 脚本写完 `python -I` 跑，先 grep 自检无 INSERT/UPDATE/DELETE

### 3. AccioWork zip 打包
- 已备：`临时文件/20261201_AccioWork重导指令/20261201_交接指令_AccioWork全店重导对账.md`、`对账基线_20261109_464条.csv`、`说明_对账基线怎么用.txt`
- 待做：zip 成 `临时文件/20261201_AccioWork重导指令.zip`，发给用户。脱敏已核：connector ID 已改成 alibaba:xxxx。
- 距上次导出结论（已答用户）：上次 11-09（`真实配件_AccioWork导出.json` mtime，但该文件其实是单件样例 dict；真基线是 464 CSV），导入完成 11-10（git 45e214a）；距今约 22 天。

### 4. 文档
- 新进度记录 `进度汇报/20261201_助手静态模式修复与四期摸底.md`
- 现行总表 `进度汇报/20261128_现行状态总表_增补.md` 加"12-01 增补"节（三伤治愈+数据 460 上线）
- 一起提交推 main

## 关键事实/坑
- 承载轮：站内正式件 ID 29046 `ATS-PUW8075-6204`（11-09 后建，不在 CSV）；CSV 里的是重复孪生 `-B`(30501，已下架)。导出用 SKU_FIXUPS 把 -B 归正成 29046，464 剔5=459 + 该件归正=460 对齐线上。
- FTP：SiteGround `gcam1322.siteground.biz:21` 需 FTP_TLS+login+pasv；**数据连接 STOR 可用，MLSD/RETR 会超时**；凭据在 `建站方交付内容/FTP账号.txt`（key: Hostname/Username/Password/Port）；curl 一律 `--noproxy '*'`。
- 部署校验必须 HTTPS 回拉 md5（历史教训：只比 size 假通过）。边缘缓存：index.html 可能返旧，用 `?cb=` 穿透；sw.js 是网络优先缓存，无需手动清。
- server.mjs 未改（本机 dev 读 CSV 全量 464 属预期，只影响本机）。
- 红线：不写库、不碰支付/邮件/统计/mu-plugin/主题/CSV真源；不读 `ats-globalparts-pm (4)/`（硬约束13）。
- context 已 93%，本 handoff 是最新状态。
