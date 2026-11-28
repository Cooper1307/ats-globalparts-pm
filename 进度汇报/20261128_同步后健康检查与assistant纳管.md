# 同步后健康检查 + /assistant/ 纳入版本管理（2026-11-28）

## 健康检查

本机库同步与 mu-plugin 改动后复跑 `env/health.ps1`：

| 项 | 结果 |
|---|---|
| 数据库、站点、首页、商品列表、后台、接口、wp-config、数据库口令、git 仓库、C/D 盘空间 | **11/12 PASS** |
| 工作区干净 | FAIL（4 处未提交） |

**FAIL 的原因不是代码遗留**：4 处全是插件运行时自动生成的文件——
- `wp-content/uploads/mailpoet/exports/.htaccess`、`index.php`（Mailpoet 导出目录保护文件）
- `wp-content/uploads/elementor/css/post-465.css`、`post-8364.css`（Elementor 生成的缓存 CSS）

这些不该提交进仓库（提交后插件一运行又会变脏）。**11/12 PASS 是本环境的正常状态**，不是故障。

## /assistant/ 纳入源码仓

检查中发现 `public_html/assistant/`（3MB / 23 文件，含 `data/products.json`）一直是**未跟踪状态**——它是线上正在用的配件查询助手静态子目录，若重新 clone 源码仓就会丢失。

已提交到源码仓：`57954f5`（`4114cdc3..57954f5 master -> master`）。未动线上，纯版本管理。

## 结论

- 本机环境健康：站点、数据库、git、磁盘全部正常
- 已上线的 `/assistant/` 不再有"重新 clone 丢失"的风险
- 健康检查的"工作区干净"项因插件缓存文件长期 FAIL，属已知口径问题，不改脚本（避免掩盖真实未提交代码）

来源：`health.ps1` 实测两次、`git status`、`git push` 回显、`du`/`find` 统计。置信度：高。
