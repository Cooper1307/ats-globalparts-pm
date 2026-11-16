# 本机九项测试预跑脚本的四个坑与对法

- id: prelaunch-suite-gotchas
- tags: 测试, 脚本, 排坑, Python, 站点地图
- 日期: 2026-11-16

## 问题场景
用 `tools/verify_prelaunch_suite.py` 对本机站（http://127.0.0.1:8080）做只读全站预跑（连通/搜索/筛选/图片/速度/死链）时，第一版 quick 跑出来"全 200 但商品数全是 0"，图片又报 2 张"坏图"，全是误报。

## 用过的壳
四个坑与对应改法（都已在脚本里落地）：
1. **商品计数别按 `li.type-product` 数**——Woodmart 8.5.5 的列表卡片 class 里没有这个类。改为按商品链接去重数：`PROD_URL_RE = re.compile(r'href=["\']([^"\']*/product/[^"\']*)["\']')`，`len(set(...))`。/shop/ 实测 15 件/页，与 WooCommerce 默认每页 15 对上。
2. **中文文件名必须先百分号编码**——`公司logo图_透明底.png` 这类图 curl 能开，Python urllib 直接抛异常记成 status=0。fetch() 里先 `urlparse` 拆段、`quote(parts.path, safe=...)` 重组再请求。
3. **`same_site()` 要按前缀排协议**——`mailto:maxtan@atstrading.cn` 的 netloc 也是空串，会被误判成站内链接去 GET。改成必须先匹配 `http://127.0.0.1:8080` / `/` 前缀。
4. **status=0 不算已测**——本地 PHP 单线程服务器偶尔僵死，僵死期间记下的 0 会在断点续跑时被当成"测过了"永远跳过。`is_tested()` 里 status==0 的条目不放行，重跑自动重试；真实 404 算已测，不反复撞。

## 效果证据
2026-11-16 凌晨全量跑 723 条 URL：修复后图片段 42/42 全过（此前误报 2）；商品计数正常；死链段把误抓的 mailto 消掉了。真问题只剩站点地图里 8 个演示品牌 404，随后用 `tools/site_fix/clean_demo_brand_terms.php` 清掉并复测通过。报告见 `进度汇报/20261116_九项测试本机预跑报告.md`。

## 复用条件
适用：对本机 WP 站写任何只读巡检/走查脚本（上线后把 BASE 换成 https://atsglobalparts.com 即可复用，但线上可以多线程，本地一定串行）。不适用：WooCommerce 官方主题站（li.type-product 是有效的）；不需要按图计数时坑 2 可忽略。
