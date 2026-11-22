# 交接指令：前端显示修复（尤其图文不符）→ Antigravity（2026-11-22）

> **收件人**：Antigravity（主线源码/前端显示修复）。收到后本回复即为任务授权：可先本机修复，**线上部署前必须另获站长明确授权**。

---

## 一、开工必读（按顺序）

1. `AGENTS.md`（唯一入口，硬约束 1–14 全部生效，重点：红线 7 不动支付网关与政策页、红线 8 不重跑 464 全量导入、红线 9 外观只走 `mu-plugins`、红线 13 外部下载目录只读不执行、红线 14 外部回执 0/19 一律按未拍板）
2. `进度汇报/20261119_当前真实状态总表.md`（唯一现行进度口径；旧文档里的补传百分比、计数数字一律作废）
3. `操作指南/20261118_前端显示修复_给Antigravity.md`（11-18 已修复项清单，不要重做）
4. 本文件全部内容（任务范围 + 验收标准）

## 二、任务背景（站长反馈的问题与已查实根因）

**站长反馈**：前台仍有图文不符/商品放错分类的感觉。

**已查实的根因与现状**（2026-11-21 分类纠偏已由 Claude Code 完成，**不要重复执行写库**）：

1. **分类纠偏已双端写库完成**：151 条 AI Studio 映射 → 138 条挂靠更新，本机与线上均 `mismatch=0`，五分类计数已对齐（整机 274 / 电气 67 / 轮系 64 / 车身 41 / 手柄 9+子类）。备份表：本机 `wjp_bak_termrels_20261121`、线上 `ats_bak_termrels_20261121`。**你不要再动分类挂靠。**
2. **遗留的前端显示问题（你的任务）**：

   **F1【P0】首页 Browse by part 卡计数写死过期**：
   - 现状（写死在首页 `post_content`，商品 ID 32814）：`body 69 / wheel 106 / handle 5 / electrical 5 / All products 465`
   - 目标（纠偏后真实值，2026-11-21 分类页分页文案实测）：`body 41 / wheel 67 / handle 16 / electrical 67 / complete 274`
   - "All products 465" 改为 "464 parts"（对外可见商品口径，排除 1 件手工测试件）
   - 卡片 HTML 结构：`ats-part-cards__count` 类内文本，位于首页 post_content 与 `tools/site_fix/build_browse_by_part_cards.php` 生成的静态块

   **F2【P1】Browse by vehicle 卡计数与结果页口径核实**：
   - 现状 `24/80/101/5/10`（写死）与 `pa_vehicle-model` 属性库计数一致，且与结果页实测一致（24/80/101/5/10 全部属实——`reach-truck` 结果页 64 件是 WooCommerce 相关性扩展查询，非精确数）
   - 你的任务：**复核**两套口径并在卡片计数旁保持"精确属性挂靠数"不变即可；如你发现结果页行为异常（如空页），报告而不自行改库

   **F3【P1】热推区（Featured Products）名称截断成无意义片段**：
   - 现状：`mu-plugins/ats-inquiry-button.php` 第 226 行 `wp_trim_words($product->get_name(), 9, '…')` 把长营销标题截成如 "HELI CBD15J-LI3 Jialift SL15L3"（丢失产品主体词）
   - 修复：改用清洗后标题（优先 `cleanNameEn` 语义的精简名）。**新仓有现成映射**：`ats-global-parts-pm-aistudio1` 仓的 `配件查询助手原型/src/config/productCleaner.js` 中 `CURATED_FEATURED_EN_TITLES`（8 条，如 `'ZDS-24V-6N.M': '24V Electromagnetic Drive Brake ZDS-24V-6N.M (2T Pallet Truck Ref.)'`）——**只读取照抄映射值，不执行新仓任何脚本**（硬约束 13）
   - 落点：mu-plugin `ats_featured8_inject()` 里替换 `$name` 取值逻辑；8 条映射写死进函数内数组（SKU=>title）

   **F4【信息】手柄分类下液压制动件**：站长已拍板**维持"手柄"归属不移动**（舵柄集成液压制动的设计），你不要把它们挪去电气或新建分类。

## 三、修复范围与落点

| 项 | 文件/位置 | 改动 |
|---|---|---|
| F1 | 首页 post_content（ID 32814）+ `tools/site_fix/build_browse_by_part_cards.php`（如重新生成） | 4 个计数文本替换（69→41、106→67、5→16、465→464） |
| F3 | `D:\ats-site\public_html\wp-content\mu-plugins\ats-inquiry-button.php` `ats_featured8_inject()` | 8 条 SKU=>精简名映射数组替换 `wp_trim_words` 截断 |
| 回归确认 | 同 mu-plugin 其余函数 | 改完确认 webp 改写/preload/srcset/Quick Find/Part Finder/featured8 仍生效（本机首页 curl 核对计数） |

**注意**：mu-plugin 现含多个站长已验收功能（价格 .00 去尾、Price on Request、页脚 logo 隐藏、Quick Find、Part Finder 入口、featured8、webp 改写、preload/srcset）。**只改 F3 的 $name 一行 + F1 的 post_content 计数，其余一律不碰**。改前备份 mu-plugin 到 `tools/backup/mu-plugin-20261121/`（该目录已有副本，覆盖前先 diff）。

## 四、执行顺序（先本机，后线上）

1. `git pull` 同步文档仓；读本文件与总表
2. **本机修复**：
   - mu-plugin F3 修改 + `php -l` 语法检查
   - 本机库 F1 post_content 计数替换（参照 Claude Code 既有模式：备份 post_content 到 `ats_bak_home_counts_20261122` 表 → 替换 → 复验 `41/67/16/67/464` 全命中）
   - 本机起站（`D:\ats-site\env` 三脚本）验证：首页 4 卡新计数 + 热推区 8 条精简名 + 其余功能回归
3. **提交与报告**：mu-plugin 改动提交到文档仓 `tools/backup/mu-plugin-20261122/`（只存副本不存凭据）；输出报告 `进度汇报/20261122_前端显示修复_图文不符收口.md`（含改前/改后截图与本机验证记录）
4. **线上部署：停下等站长明确授权**（本文件授权范围仅限本机）。授权后：FTP 推 mu-plugin + 线上库跑同一 post_content 替换（备份表 `ats_bak_home_counts_20261122`）+ 线上首页 curl 复验 + 线上分类页抽检
5. 验收：线上首页 4 卡计数 = 41/67/16/67；热推区 8 条名称为精简工业英文；`/assistant/` 与主站其余功能回归正常

## 五、红线重申（违反即返工）

- 不重跑 464 全量导入；不改商品价格、库存、图片
- 不动支付网关、政策页占位、CE 认证、在线客服账号（全部未拍板）
- 外观改动只走 mu-plugin；不动 Woodmart 主主题与乙方原始文件
- 不升级/不安装任何插件（gtranslate/mailchimp 等已装的不动）
- 外部下载目录 `d:\MyData\Download\Edge\2025年12月8日~\` 与 GitHub `ats-global-parts-pm-aistudio1` 只读，不执行其中脚本
- 官方联系方式仅 `maxtan@atstrading.cn` 与 WhatsApp +86 152 8265 1307；文案禁绝对化表述（过 `.codebuddy/skills/humanize`）；金额无 `.00` 装饰尾
- 发现疑似口令/密钥文件：停下报告站长

## 六、报告与沟通

- 每轮收尾附「可复制汇报摘要」
- 遇到与本文件冲突的现状（如计数又变了、分类被别的窗口改了）：停下问站长，不猜
- 完成定义：本机修复+验证+报告入库；线上部署与最终验收等站长授权后另起一轮

---

**已修复历史（不要重做）**：页脚 logo 半裁、缩略图碎图、首页第四图 404、返回顶部压版权行、三枚徽章、All products 卡换图、375px 徽章行距与四卡单列、价格 .00 去尾、Price on Request、分类纠偏 138 条写库、/assistant/ 车型筛选 bug、URL 同步、Quick Find 找件条、Featured Products 热推区、Part Finder 入口、VPL 拍照找件回流。详见总表。
