# -*- coding=utf-8 -*-
"""生成配件导出样例 CSV（1 件全字段），UTF-8 带 BOM。"""
import json, io, csv, os

SRC = r"C:\Users\Lenovo\.accio\accounts\1789756650\agents\MID-13756650U1789119-D6A076-6967-501B52\agent-core\tool-results\CID-03756650U1794207-D6A076-7304-187294\bash_call_a365d447f1cc4af9bfacc846.json"
OUT = r"D:\MyData\projects\02_独立站\配件导出_样例_20261109.csv"
PID = "1601851587117"
STORE = "ATS International Trading"

with io.open(SRC, "r", encoding="utf-8") as f:
    resp = json.load(f)
d = resp["data"]
if isinstance(d, str):
    d = json.loads(d)

bi = d.get("basicInfo", {})
tr = d.get("trade", {})

title_en = bi.get("productTitle", "")
attrs = bi.get("attr", [])
images = sorted(bi.get("images", []), key=lambda x: x.get("imageIndex", 0))

# 规格属性：全部键值对；同名多值合并
kv = []
seen = {}
for a in attrs:
    k, v = a.get("attrName", ""), a.get("attrValue", "")
    seen.setdefault(k, []).append(v)
for k, vs in seen.items():
    kv.append(f"{k}: {'; '.join(vs)}")
spec_str = " | ".join(kv)

# 价格：阶梯价原样
lp = tr.get("ladderPrices", [])
price_str = " ; ".join(f"≥{p.get('minQuantity')} 件: ${p.get('unitPrice')}" for p in lp)

# 适用车型：从属性识别
compatible = ""
for a in attrs:
    if a.get("attrName") in ("Compatible Model", "Compatible Vehicle"):
        compatible = (compatible + ("; " if compatible else "") + a.get("attrValue", "")).strip("; ")

# SKU/货号：Model Number 属性或 sku 组件
sku = ""
for a in attrs:
    if a.get("attrName") == "Model Number":
        sku = a.get("attrValue", "")
skus = tr.get("sku") or d.get("sku") or []
if skus and not sku:
    sku = " / ".join(str(s.get("skuCode") or s.get("skuId", "")) for s in skus)

inventory = tr.get("inventory", "")
moq = tr.get("moq", "")
status = ""  # 本查询接口不返回上架状态 → 缺失登记
missing = []
if not bi.get("productTitleZh"):
    missing.append("商品标题（中文）（店铺无中文字段）")
if not sku:
    missing.append("SKU/货号（Model Number 属性未填且无 SKU 列表）")
if inventory == "" or inventory is None:
    missing.append("库存（接口未返回）")
if not status:
    missing.append("商品状态（查询接口不返回，需商详页核对）")
main_local = ""  # 本地07_外贸业务下未找到该商品图位 → 缺失登记
sub_local = ""
if not main_local:
    missing.append("主图路径（07_外贸业务下无本地图片，仅有远程CDN图6张）")

main_remote = images[0]["originalImageUrl"] if images else ""
sub_remote = "；".join(i["originalImageUrl"] for i in images[1:])
if not main_remote:
    missing.append("主图URL（接口未返回）")

detail_url = f"https://www.alibaba.com/product-detail/x_{PID}.html"

headers = ["阿里商品ID","来源店铺","商品标题（英文原文）","商品标题（中文）","SKU / 货号","价格","库存","起订量 MOQ","分类","商品状态","规格属性","适用车型","主图路径","副图路径","详情页链接","缺失项","（附）主图远程URL","（附）副图远程URL"]
row = [PID, STORE, title_en, "", sku, price_str, inventory, moq,
       f"categoryId: {d.get('categoryId','')}", status, spec_str, compatible,
       main_local, sub_local, detail_url, "；".join(missing), main_remote, sub_remote]

with io.open(OUT, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, quoting=csv.QUOTE_MINIMAL)
    w.writerow(headers)
    w.writerow(row)

print("rows_written=1")
print("size_bytes=", os.path.getsize(OUT))
print("missing_fields=", missing)
print("price_raw=", price_str)
print("spec_count=", len(seen))
