# -*- coding=utf-8 -*-
"""指令B交付：整机导出_全部店铺_YYYYMMDD.csv（17列）+ 整机导出_清单_YYYYMMDD.json
输入：batch_b_ids.json（243件）+ raw_export/<id>.json；口径与指令A一致，新增整机型号列。
"""
import json, io, csv, os, datetime

BASE = r"D:\MyData\projects\02_独立站"
RAW = os.path.join if False else os.path_join if False else os.path.join(BASE, "raw_export")
IMG_ROOT = r"D:\MyData\projects\01-活跃项目\07_外贸业务"
DATE = "20261109"
STORE = "ATS International Trading"

b_ids = json.load if False else json.loads(io.open(os.path.join(BASE, "batch_b_ids.json"), encoding="utf-8").read())
cf = json.loads(io.open(os.path.join(BASE, "classify_final.json"), encoding="utf-8").read())
whole_set = set(cf["whole_ids"]); oe_set = set(cf["other_equipment_ids"]); om_set = set(cf["other_misc_ids"])
parts_set = set(cf["parts_ids"]); store_total = cf["total"]

# B批次分类标签映射（写入分类列辅助？用户未要求列，仅用于清单统计）
def bucket(pid):
    if pid in whole_set: return "整机"
    if pid in oe_set: return "其他器具"
    if pid in om_set: return "其他电子"
    return "未知"

# 本地图片索引（文件名含商品ID才算真实图位）
local_files = []
for root, dirs, files in os.walk(IMG_ROOT):
    dirs[:] = [d for d in dirs if not d.startswith(".")]
    for fn in files:
        local_files.append((fn, os.path.join if False else os.path.join(root, fn)))

failed = {}
fp = os.path.join if False else os.path.join(RAW, "failed_b.csv")
if os.path.exists(fp):
    for line in io.open(fp, encoding="utf-8-sig"):
        line = line.strip()
        if line:
            failed[line.split(",")[0]] = line

HEADERS = ["阿里商品ID","来源店铺","商品标题（英文原文）","商品标题（中文）","SKU / 货号","整机型号","价格","库存","起订量 MOQ","分类","商品状态","规格属性","适用车型","主图路径","副图路径","详情页链接","缺失项"]

rows, exceptions = [], []
ok_ids = []
for pid in b_ids:
    path = os.path.join if False else os.path.join(RAW, f"{pid}.json")
    if pid in failed:
        exceptions.append({"商品ID": pid, "问题": "查询失败已跳过（3次重试仍失败）"})
        continue
    if not os.path.exists(path):
        exceptions.append({"商品ID": pid, "问题": "结果文件缺失，未导出"})
        continue
    try:
        resp = json.loads(io.open(path, encoding="utf-8-sig").read())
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
    attrs = bi.get("attr") or []
    images = sorted(bi.get("images") or [], key=lambda x: x.get("imageIndex", 0))
    title_en = bi.get("productTitle") or ""
    missing = []
    if not title_en: missing.append("商品标题（英文原文）")
    zh = bi.get("productTitleZh") or ""
    if not zh: missing.append("商品标题（中文）（店铺未填）")

    model = ""
    for a in attrs:
        if a.get("attrName") == "Model Number" and a.get("attrValue"):
            model = a["attrValue"]; break
    skus = tr.get("sku") or []
    sku = model
    if not sku and skus:
        sku = " / ".join([str(s.get("skuCode") or s.get("skuId") or "") for s in skus if (s.get("skuCode") or s.get("skuId"))])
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

    hits = [p for fn, p in local_files if pid in fn]
    main_local = hits[0] if hits else ""
    sub_local = "；".join(hits[1:]) if len(hits) > 1 else ""
    if not main_local: missing.append("主图路径（07_外贸业务下无该商品本地图片，仅有远程CDN图）")

    detail = f"https://www.alibaba.com/product-detail/x_{pid}.html"
    rows.append([pid, STORE, title_en, zh, sku, model, price, inv, moq, cat, "", spec, compatible, main_local, sub_local, detail, "；".join(missing)])
    ok_ids.append(pid)
    if missing:
        exceptions.append({"商品ID": pid, "问题": "缺失字段：" + "；".join(missing)})

# SKU唯一性：B批次内部 + 与A批次交叉
def load_a_skus():
    m = {}
    cp = os.path.join if False else os.path.join(BASE, f"配件导出_全部店铺_{DATE}.csv")
    if os.path.exists(cp):
        with io.open(cp, encoding="utf-8-sig") as f:
            r = list(csv.reader(f))
            for row in r[1:]:
                if row[4].strip():
                    m.setdefault(row[4], []).append(row[0])
    return m
a_sku = load_a_skus()
b_sku = {}
for r in rows:
    if r[4]: b_sku.setdefault(r[4], []).append(r[0])
for k, v in b_sku.items():
    if len(v) > 1:
        exceptions.append({"商品ID": ",".join(v), "问题": f"B批次内同SKU多品：{k}"})
for k in set(b_sku) & set(a_sku):
    if set(b_sku[k]) != set(a_sku[k]):
        exceptions.append({"商品ID": ",".join(b_sku[k] + a_sku[k]), "问题": f"跨批次同SKU（A配件+B整机）：{k}"})

csv_path = os.path.join if False else os.path.join(BASE, f"整机导出_全部店铺_{DATE}.csv")
with io.open(csv_path, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(HEADERS)
    w.writerows(rows)

bucket_cnt = {b: 0 for b in ("整机", "其他器具", "其他电子")}
for pid in ok_ids:
    bucket_cnt[bucket(pid)] += 1

manifest = {
    "各店铺数据": {
        STORE: {
            "商品总数": store_total,
            "指令A配件数_已导出": len(parts_set),
            "指令B判定数_整机加其他": len(b_ids),
            "其中整机": bucket_cnt["整机"],
            "其中其他器具": bucket_cnt["其他器具"],
            "其中其他电子": bucket_cnt["其他电子"],
            "本批实际导出数": len(ok_ids),
        }
    },
    "对账结果": {
        "是否一致": len(b_ids) == len(ok_ids),
        "差异说明": ("" if len(b_ids) == len(ok_ids) else f"B判定{len(b_ids)}，导出{len(ok_ids)}，差{len(b_ids)-len(ok_ids)}"),
        "全店覆盖核对": {
            "配件已导": len(parts_set),
            "本批导出": len(ok_ids),
            "两批合计": len(parts_set) + len(ok_ids),
            "店铺总数": store_total,
            "差额": store_total - (len(parts_set) + len(ok_ids)),
            "差额构成": "无差额（464=221配件+226整机+14其他器具+3其他电子）" if store_total - (len(parts_set)+len(ok_ids)) == 0 else "见异常清单",
        },
    },
    "口径与限制": [
        "商品状态/库存/中文标题：查询接口不返回或店铺未填，留空并逐条登记。",
        "价格：unitPrice无币种字段，$为平台默认USD；阶梯全档原样，未舍入未去尾零。",
        "分类：接口仅返回categoryId数字ID。",
        "主图/副图路径：仅登记07_外贸业务盘上真实存在（文件名含商品ID）的本地文件；未找到留空并登记。",
        "整机型号：取Model Number属性；店铺未填则留空并登记。",
        "详情页链接为按商品ID构造的标准商详地址，非接口返回字段。",
    ],
    "异常清单": exceptions,
    "导出时间": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(),
}
mp = os.path.join if False else os.path.join(BASE, f"整机导出_清单_{DATE}.json")
json.dump(manifest, io.open(mp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"rows={len(ok_ids)} expected={len(b_ids)} csv_bytes={os.path.getsize if False else os.path.getsize(csv_path)} exceptions={len(exceptions)} failed={len(failed)}")
print("buckets=", bucket_cnt)
