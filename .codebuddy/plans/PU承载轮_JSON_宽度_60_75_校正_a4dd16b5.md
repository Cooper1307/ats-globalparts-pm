---
name: PU承载轮 JSON 宽度 60→75 校正
overview: 按用户裁定（实物凸印 80*75-47，实际发货宽度 75mm；店面 60mm 为上架填错），将独立站商品数据文件 真实配件_AccioWork导出.json 的宽度数字字段由 60 改为 75。sku ATS-PUW8075-6204 与图位文件名 8075 本就与实物一致，保留不动。Alibaba 店面宽度属性本次不改，登记为待运营跟进项。
todos:
  - id: edit-width-json
    content: 修改 JSON 中 nameZh/nameEn 宽度 60→75，保留 sku 与图片名 8075
    status: completed
  - id: verify-json
    content: 校验改后结构：12 字段、sku 不变、五张图片路径仍 EXISTS
    status: completed
    dependencies:
      - edit-width-json
  - id: log-store-defer
    content: 将店面宽度属性修正登记为待运营跟进项，不落改动
    status: completed
    dependencies:
      - edit-width-json
---

## 用户需求

按用户裁定（实物凸印 `80*75-47` 为物理件真实尺寸 80×75，`-47` 对应 6204 轴承外径，编码自洽；店面 Width 60 系上传填错），修正独立站商品数据文件中 PU 承载轮的宽度数字，使其与实物一致。

## 核心改动

- 目标文件：`d:/MyData/projects/02_独立站/真实配件_AccioWork导出.json`
- `nameZh`：`聚氨酯承载轮 80×60mm（6204轴承）` → `聚氨酯承载轮 80×75mm（6204轴承）`
- `nameEn`：`...80x60mm Polyurethane...` → `...80x75mm Polyurethane...`（保留店铺原文 `1.5TWalkie` 缺空格等保真内容不动）
- `sku`（ATS-PUW8075-6204）与图片文件名中的 `8075` 本就与实物一致，保留不动
- 店面（Alibaba）宽度属性本次不改，登记为待运营跟进项

## 校验要求

改后须满足：JSON 仍为 12 个字段、sku 不变、mainImage/gallery 五张图片路径在磁盘仍 EXISTS。

## 技术方案

本任务为单一 JSON 数据校正，不涉及代码逻辑或架构变更，无新增依赖。

### 实现方式

- 仅修改 `真实配件_AccioWork导出.json` 中 `nameZh` 与 `nameEn` 两个字段里的宽度片段，其余字段（sku、categorySlug、vehicleModels、capacity、material、mainImage、gallery、price、sellingPoint、installNote）原样保留。
- 字符级精确替换，避免误伤：
- `nameZh` 用乘号 `×`（U+00D7）：`80×60mm` → `80×75mm`
- `nameEn` 用小写 `x`：`80x60mm` → `80x75mm`
- 不动 `sku` 内的 `6204`（轴承型号）与图片路径中的 `8075`。
- 校验：改后重新读取 JSON，断言键集合仍为 12 个、sku 等于 `ATS-PUW8075-6204`、`mainImage` 与 `gallery` 四个路径在 `d:\MyData\projects\01-活跃项目\07_外贸业务\...` 磁盘位置 EXISTS（路径未被改动，应沿用既有验证结果）。

### 注意事项

- 本任务不触碰店面属性，避免越界改动店铺运营流程。
- 原「JSON 数字字段以店面为准」口径仅在本件被实物证据覆盖，不改全局约定。
- 全工作区内除该 JSON 自身外，无其他文件引用此 JSON 或 `ATS-PUW8075`，改动无连带影响（已搜索确认）。