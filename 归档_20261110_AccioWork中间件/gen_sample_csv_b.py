# -*- coding=utf-8 -*-
"""指令B样例：1台整机全字段 → 整机导出_样例_20261109.csv（17列，新增整机型号）"""
import json, io, csv, os

SRC = r"D:\MyData\projects\02_独立站\raw_export\1601918160086.json"
OUT = r"D:\MyData\projects\02_独立站\整机导出_样例_20261109.csv"
PID = "1601918160086"
STORE = "ATS International Trading"

resp = json.load(io.open(SRC, "r", encoding="utf-8-sig"))
d = resp["data"]
if isinstance(d, str):
    d = json.loads(d)
bi = d.get("basicInfo") or {}
tr = d.get("trade") or {}
attrs = bi.get("attr") or []
images = sorted(bi.get("images") or [], key=lambda x: x.get("imageIndex", 0))

title_en = bi.get("productTitle") or ""
missing = []
zh = bi.get("productTitleZh") or ""
if not zh: missing.append("商品标题（中文）（店铺未填）")

# SKU/货号 与 整机型号：都看 Model Number，但整机型号专列
model = ""
for a in attrs:
    if a.get("attrName") == "Model Number" and a.get("attrValue"):
        model = a["attrValue"]; break
sku = model
skus = tr.get("sku") or []
if not sku and skus:
    sku = " / ".join(str(s.get("skuCode") or s.get("skuId") or "") for s in skus if (s.get("skuCode") or s.get("skuId")))
if not sku: missing.append("SKU/货号（店铺未填）")
if not model: missing.append("整机型号（Model Number属性未填）")

lp = tr.get("ladderPrices") or []
price = " ; ".join(f"≥{p.get('minQuantity')} 件: ${p.get('unitPrice')}" for p in lp)
if not price:
    for s in skus:
        up = s.get("unitPrice") or s.get("price")
        if up is not None:
            price = (price + (" ; " if price else "") + f"SKU价: ${up}")
if not price: missing.append("价格（接口未返回）")

inv = tr.get("inventory", "")
if inv in ("", None): missing.append("库存（接口未返回/店铺未填）")
moq = tr.get("moq", "")
if moq in ("", None): missing.append("起订量MOQ（接口未返回）")
cat = f"categoryId: {d.get('categoryId','')}" if d.get("categoryId") else ""
if not cat: missing.append("分类（未返回categoryId）")
missing.append("商品状态（查询接口不返回在售/下架/草稿标记）")

seen = {}
for a in attrs:
    k = a.get("attrName") or ""
    if k: seen.setdefault(k, []).append(a.get("attrValue") or "")
spec = " | ".join(f"{k}: {'; '.join([x for x in vs if x])}" for k, vs in seen.items())
if not spec: missing.append("规格属性（店铺未填）")

compatible = ""
for a in attrs:
    if a.get("attrName") in ("Compatible Model", "Compatible Vehicle") and a.get("attrValue"):
        compatible = (compatible + ("; " if compatible else "") + a["attrValue"])

# 本地图片核验：文件名含商品ID才算
IMG_ROOT = r"D:\MyData\projects\01-活跃项目\07_外贸业务"
hits = []
for root, dirs, files in os.walk(IMG_ROOT):
    dirs[:] = [x for x in dirs if not x.startswith(".")]
    for fn in files:
        if PID in fn: hits.append(os.path.join(root, fn))
main_local = hits[0] if hits else ""
sub_local = "；".join(hits[1:]) if len(hits) > 1 else ""
if not main_local: missing.append("主图路径（07_外贸业务下无该商品本地图片，仅有远程CDN图）")

detail = f"https://www.alibaba.com/product-detail/x_{PID}.html"

HEADERS = ["阿里商品ID","来源店铺","商品标题（英文原文）","商品标题（中文）","SKU / 货号","整机型号","价格","库存","起订量 MOQ","分类","商品状态","规格属性","适用车型","主图路径","副图路径","详情页链接","缺失项"]
row = [PID, STORE, title_en, zh, sku, model, price, inv, moq, cat, "", spec, compatible, main_local, sub_local, detail, "；".join(missing)]

with io.open(OUT, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer if False else csv.writer(f)
    w.writerow(HEADERS)
    w.writerow(row)

print("size=", os.path.getsize if False else os.path.getsize(OUT))
print("model=", model or "(空)")
print("price=", price[:200])
print("spec_keys=", len(seen))
print("missing=", missing)
print("img_hits=", len(hits))
print("attr_raw_first8=")
for a in attrs[:8]:
    print("  ", a.get("attrName"), "=", a.get("attrValue"))
