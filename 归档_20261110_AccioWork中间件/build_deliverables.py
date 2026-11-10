# -*- coding=utf-8 -*-
"""生成最终交付：配件导出_全部店铺_YYYYMMDD.csv + 配件导出_清单_YYYYMMDD.json
数据源：raw_export/*.json（每件商品 product_query_information 原始响应）
口径：价格原样字符串、标题逐字、本地图片仅在盘上真实存在才填、缺失全登记。
"""
import json, io, csv, os, sys, glob, datetime

BASE = r"D:\MyData\projects\02_独立站"
RAW = os.path.join(BASE, "raw_export")
IMG_ROOT = r"D:\MyData\projects\01-活跃项目\07_外贸业务"
DATE = "20261109"
STORE = "ATS International Trading"

cf = json.load(io.open(os.path.join if False else os.path.join(BASE, "classify_final.json"), "r", encoding="utf-8"))
parts_ids = cf["parts_ids"]
store_total = cf["total"]

# 本地图片索引（一次性扫描，仅文件名含商品ID的才算真实图位）
local_files = []
for root, dirs, files in os.walk(IMG_ROOT):
    dirs[:] = [d for d in dirs if not d.startswith(".")]
    for fn in files:
        local_files.append((fn, os.path.join(root, fn)))

def find_local_images(pid):
    hits = [p for fn, p in local_files if pid in fn]
    return hits  # 通常为空

# 失败清单
failed = {}
fp = os.path.join if False else os.path.join(RAW, "failed.csv")
if os.path.exists(fp):
    for line in io.open(fp, encoding="utf-8-sig"):
        line = line.strip()
        if line:
            pid = line.split(",")[0]
            failed[pid] = line

HEADERS = ["阿里商品ID","来源店铺","商品标题（英文原文）","商品标题（中文）","SKU / 货号","价格","库存","起订量 MOQ","分类","商品状态","规格属性","适用车型","主图路径","副图路径","详情页链接","缺失项"]

rows, exceptions = [], []
ok_count = 0
for pid in parts_ids:
    path = os.path.join(RAW, f"{pid}.json")
    if pid in failed or not os.path.exists(path):
        exceptions.append({"商品ID": pid, "问题": "查询失败已跳过（3次重试仍失败）" if pid in failed else "结果文件缺失，未导出"})
        continue
    try:
        resp = json.load(io.open(path, "r", encoding="utf-8-sig"))
    except Exception as e:
        exceptions.append({"商品ID": pid, "问题": f"结果文件解析失败：{e}"})
        continue
    if resp.get("success") is not True or not resp.get("data"):
        exceptions.append({"商品ID": pid, "问题": f"接口返回失败 errorCode={resp.get('errorCode')} errorMsg={resp.get('errorMsg')}"})
        continue
    d = resp["data"]
    if isinstance(d, str):
        d = json.loads(d)
    bi = d.get("basicInfo") or {}
    tr = d.get("trade") or {}
    title_en = bi.get("productTitle") or ""
    attrs = bi.get("attr") or []
    images = sorted(bi.get("images") or [], key=lambda x: x.get("imageIndex", 0))

    missing = []
    if not title_en:
        missing.append("商品标题（英文原文）")

    # 中文标题：响应无中文字段
    zh = bi.get("productTitleZh") or ""
    if not zh:
        missing.append("商品标题（中文）（店铺未填）")

    # SKU/货号：Model Number 属性 → trade.sku 兜底
    sku = ""
    for a in attrs:
        if a.get("attrName") == "Model Number" and a.get("attrValue"):
            sku = a["attrValue"]; break
    skus = tr.get("sku") or d.get("sku") or []
    if not sku and skus:
        codes = [str(s.get("skuCode") or s.get("saleProps") or s.get("skuId") or "") for s in skus]
        sku = " / ".join([c for c in codes if c])
    if not sku:
        missing.append("SKU/货号（店铺未填）")

    # 价格原样（含阶梯全档、接口无币种字段统一登记口径）
    lp = tr.get("ladderPrices") or []
    price = ""
    if lp:
        price = " ; ".join(f"≥{p.get('minQuantity')} 件: ${p.get('unitPrice')}" for p in lp)
    else:
        for s in skus:
            up = s.get("unitPrice") or s.get("price")
            if up is not None:
                price = (price + (" ; " if price else "") + f"SKU价: ${up}")
    if not price:
        missing.append("价格（接口未返回）")

    inv = tr.get("inventory", "")
    if inv in ("", None):
        missing.append("库存（接口未返回/店铺未填）")

    moq = tr.get("moq", "")
    if moq in ("", None):
        missing.append("起订量MOQ（接口未返回）")

    cat = d.get("categoryId", "")
    cat_s = f"categoryId: {cat}" if cat else ""
    if not cat:
        missing.append("分类（接口仅返回categoryId，本件未返回）")

    status = ""  # 查询接口不返回商品状态
    missing.append("商品状态（查询接口不返回在售/下架/草稿标记）")

    # 规格属性：全键值对，同名合并
    seen = {}
    for a in attrs:
        k = a.get("attrName") or ""
        v = a.get("attrValue") or ""
        if k:
            seen.setdefault(k, []).append(v)
    spec = " | ".join(f"{k}: {'; '.join([x for x in vs if x])}" for k, vs in seen.items())
    if not spec:
        missing.append("规格属性（店铺未填）")

    compatible = ""
    for a in attrs:
        if a.get("attrName") in ("Compatible Model", "Compatible Vehicle") and a.get("attrValue"):
            compatible = (compatible + ("; " if compatible else "") + a["attrValue"])
    # 适用车型允许留空（口径：识别不了留空），不算异常

    imgs_local = find_local_images(pid)
    main_local = imgs_local[0] if imgs_local else ""
    sub_local = "；".join(imgs_local[1:]) if len(imgs_local) > 1 else ""
    if not main_local:
        missing.append("主图路径（07_外贸业务下无该商品本地图片，仅有远程CDN图）")

    detail = f"https://www.alibaba.com/product-detail/x_{pid}.html"

    rows.append([pid, STORE, title_en, zh, sku, price, inv, moq, cat_s, status, spec, compatible, main_local, sub_local, detail, "；".join(missing)])
    ok_count += 1
    if missing:
        exceptions.append({"商品ID": pid, "问题": "缺失字段：" + "；".join(missing)})

# SKU 唯一性检查（同 SKU 不同货）
sku_map = {}
for r in rows:
    if r[4]:
        sku_map.setdefault(r[4], []).append(r[0])
dup_sku = {k: v for k, v in sku_map.items() if len(v) > 1}
for k, v in dup_sku.items():
    exceptions.append({"商品ID": ",".join(v), "问题": f"同SKU多品：{k}"})

csv_path = os.path.join(BASE, f"配件导出_全部店铺_{DATE}.csv")
with io.open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
    w.writerow(HEADERS)
    w.writerows(rows)

manifest = {
    "各店铺数据": {
        STORE: {"商品总数": store_total, "判定配件数": len(parts_ids), "实际导出数": ok_count}
    },
    "对账结果": {
        "是否一致": len(parts_ids) == ok_count,
        "差异说明": ("" if len(parts_ids) == ok_count else
                  f"判定配件{len(parts_ids)}件，实际导出{ok_count}件，差{len(parts_ids)-ok_count}件（见异常清单中的失败/缺失项）"),
    },
    "口径与限制": [
        "商品总数464=全店圈品接口(list_products_by_score 0–5分)返回数，不区分在售/下架/草稿；商品状态列因此整体留空并逐条登记。",
        "价格列：接口unitPrice为无币种字段数字，$ 为平台默认USD口径；阶梯档数按接口返回全档照录，未做任何舍入。",
        "分类列：接口仅返回categoryId数字ID，无中文类目路径名。",
        "主图/副图路径：仅登记07_外贸业务盘上真实存在的本地文件（按文件名含商品ID匹配）；未找到的留空并登记，远程CDN图URL可在原始JSON核对。",
        "详情页链接为按商品ID构造的标准商详地址，非接口返回字段。",
    ],
    "异常清单": exceptions,
    "导出时间": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
}
mp = os.path.join(BASE, f"配件导出_清单_{DATE}.json")
json.dump(manifest, io.open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print(f"rows={ok_count} expected={len(parts_ids)} csv_bytes={os.path.getsize(csv_path)} manifest={mp}")
print(f"exceptions={len(exceptions)} dup_sku={len(dup_sku)} failed={len(failed)}")
