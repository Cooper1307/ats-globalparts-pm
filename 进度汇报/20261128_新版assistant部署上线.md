# 新版 /assistant/ 部署上线（2026-11-28，已完成）

## 结果（最终，经 md5 校验）

- 15 个文件全部上传到正确路径，**逐个 md5 比对本机 dist，15/15 一致**
- 线上 `/assistant/` 的 `index.html` 引用新 bundle `index-DSXgv-Zd.js`
- 该 JS（371KB）实测含规格对比功能特征 `spec-compare-table`
- 数据文件 `data/products.json`、`data/meta.json` 为新版，随本次一起覆盖
- 零停机：逐文件原地覆盖，全程线上可访问

备份：旧版 11 个静态文件在 `D:\ats-local-tmp\assistant_backup_20261128_164745`，需回滚可整目录传回。

## 过程与一个必须承认的错误

第一次部署脚本有 bug：传完 `assets/` 里的 bundle 后没有把 FTP 工作目录切回上级，导致后续所有顶层文件（index.html、各 logo、sw.js 等）被误传进了 `assistant/assets/`，并生成了嵌套的 `assets/`、`data/` 空壳。

更要命的是我第一次"部署成功、15/15 校验通过"是**假阳性**——那版校验只比文件**大小**，而新旧 `index.html` 正好都是 2139 字节，大小相同但内容不同。我不该用大小当验证，应该用 md5。这个教训已记进壳经验库。

第二次改用：按正确绝对路径重新覆盖 15 个文件 + **md5 逐个比对** + HTTP 实测引用的是新 bundle，才真正确认上线。

## 遗留死文件清理（2026-11-29 完成）

第一次脚本误放在 `/assistant/assets/` 的 **19 个死文件**已清理：误放的顶层副本（index.html/各 logo/sw.js/manifest/pwa 图标/icon.svg）+ 8 个旧版 bundle 孤儿。

- 白名单精确：只保留线上真正在用的 15 个文件，其余才删
- 清理前全量备份 34/34 → `D:\ats-local-tmp\assistant_backup_before_clean_20261129`
- 删除 19 个，误建的嵌套空目录（`assets/assets`、`assets/data`、`data/data`）一并清掉
- **清理后线上目录**：`assets/` 只剩 `index-D3XIfyV2.css` + `index-DSXgv-Zd.js`；`data/` 只剩 `meta.json` + `products.json`；顶层 9 个文件
- **功能复验**：index.html 200 → 引用新 bundle；新 JS 387258 字节含 `spec-compare-table`；CSS/JS/products.json/meta.json/sw.js/manifest/icon.svg 全部 200（ALL_OK）

安全性：删前确认 `sw.js` 不引用任何 bundle 名、无写死资源清单，删除不影响 PWA 离线缓存。

来源：`clean_dead.py clean` 输出（backed up 34/34、deleted 19、CLEAN_DONE）、`verify_clean.py`（ALL_OK）、`inspect_assistant.py` 目录树。置信度：高。

## 功能回顾

本次上线的 /assistant/ 相比旧版新增：
- 规格对比抽屉（询价篮选最多 4 件并排比价/载重/车型/电压/尺寸，差异高亮）
- 此前已上线项（批量货号查询、拍照找件等）保持不变

来源：`fix_assistant.py deploy` md5 校验输出（15/15）、`diag5.py` HTTP 实测（新 bundle + compare 特征）、线上 FTP 目录树。置信度：高。
