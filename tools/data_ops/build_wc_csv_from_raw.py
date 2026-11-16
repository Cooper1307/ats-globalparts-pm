# -*- coding: utf-8 -*-
"""
把 raw_export 下的阿里商品 JSON 组装成一份统一的 WooCommerce 可导入 CSV。

用法：
    python tools/build_wc_csv_from_raw.py                         # 全量 464 行
    python tools/build_wc_csv_from_raw.py --out 试导.csv --limit 20
    python tools/build_wc_csv_from_raw.py --wholesale            # 不做零售加成（试导留档用）

设计取舍：
- 单源重组：全部从 raw_export 的 JSON 读，不合并两份异构 CSV
- 整机判定：精确读「整机导出」CSV 的阿里商品ID 集合，不靠标题关键词
- 不猜不补：中文标题、型号、状态取不到就留空并登记到异常清单
- 货号：Model Number > 阿里商品ID 兜底；重复以原始货号为计数键加 -B/-C/-D
- 零售价：批发首档价 × 分档系数，算到分，去装饰零尾；9 条缺价留空不编造
- 库存：只标记有货、不填数量（填大数前台会显示「仅剩 99999 件」）
- 图片：阿里 CDN 原始地址，导入时自动抓取

数据依赖提示（2026-11-16 治理）：`raw_export/` 下 464 个原始 JSON 已清盘删除
（回收站可反悔；真源 CSV `全店商品_统一导入_464条_20261109.csv` 在根目录）。
要重跑本脚本，先让 AccioWork 按 `定稿/_过期/20261109_交接指令_AccioWork全店商品导出.md`
的口径重新导出到 raw_export/ 再跑。
"""
import argparse
import csv
import glob
import json
import os
import re
from decimal import Decimal, ROUND_HALF_UP

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW_DIR = os.path.join(ROOT, "raw_export")
DEVICE_CSV = os.path.join(ROOT, "整机导出_全部店铺_20261109.csv")

# WooCommerce 官方列名（新增列已核对 includes/admin/importers/mappings/default.php）
COLUMNS = [
    "Type", "SKU", "Name", "Published", "Is featured?", "Visibility in catalog",
    "Short description", "Description", "Regular price", "Sale price",
    "Categories", "Tags", "Images", "Position",
    "In stock?", "Stock", "Backorders allowed?",
    "Attribute 1 name", "Attribute 1 value(s)", "Attribute 1 visible", "Attribute 1 global",
    "Attribute 2 name", "Attribute 2 value(s)", "Attribute 2 visible", "Attribute 2 global",
    "Attribute 3 name", "Attribute 3 value(s)", "Attribute 3 visible", "Attribute 3 global",
    # 自查列：导入时全部映射成空字符串让导入器跳过
    "来源商品ID", "原始标题", "批发首档价", "零售系数", "所属批次", "缺失项",
]

PRICE_TIER_THRESHOLDS = (10, 50, 500, 2000)
PRICE_TIER_FACTORS = (3.0, 2.0, 1.6, 1.4, 1.25)

VEHICLE_MAP = {
    "manual pallet truck": "manual-pallet-truck",
    "electric pallet truck": "electric-pallet-truck",
    "electric stacker": "electric-stacker",
    "reach truck": "reach-truck",
    "counterbalance forklift": "counterbalance-forklift",
}


def load_device_ids():
    """精确判定：整机批次 CSV 里的阿里商品ID 集合。"""
    ids = set()
    if not os.path.exists(DEVICE_CSV):
        print(f"[警告] 找不到 {DEVICE_CSV}，整机判定退化为全部按配件处理")
        return ids
    with open(DEVICE_CSV, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            v = (r.get("阿里商品ID") or "").strip()
            if v:
                ids.add(v)
    return ids


def load_one(path):
    """读一个商品 JSON，返回标准化字典；无效返回 None。"""
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except Exception:
        return None
    if not d.get("success"):
        return None
    raw = d.get("data")
    if isinstance(raw, str):
        try:
            inner = json.loads(raw)
        except Exception:
            return None
    else:
        inner = raw
    if not inner:
        return None

    b = inner.get("basicInfo") or {}
    t = inner.get("trade") or {}
    attrs = {}
    for a in (b.get("attr") or []):
        name = (a.get("attrName") or "").strip()
        val = a.get("attrValue")
        if name and val not in (None, ""):
            attrs[name] = str(val).strip()

    pid = os.path.splitext(os.path.basename(path))[0]
    title = (b.get("productTitle") or "").strip()
    if not title:
        return None

    images = []
    for img in (b.get("images") or []):
        u = (img.get("originalImageUrl") or "").strip()
        if u:
            images.append(u)

    ladders = []
    for lp in (t.get("ladderPrices") or []):
        up = lp.get("unitPrice")
        mq = lp.get("minQuantity")
        if up not in (None, ""):
            ladders.append((mq, up))
    ladders.sort(key=lambda x: (x[0] is None, x[0]))

    # 多变体商品（约 15 条）：没有阶梯价，价格放在 trade.sku[].unitPrice，
    # 按规格型号分别定价。取最低的那一档作为批发首档价，其余档写进描述。
    variant_prices = []
    sku_list = t.get("sku")
    if isinstance(sku_list, list):
        for s in sku_list:
            if isinstance(s, dict) and s.get("unitPrice") not in (None, ""):
                try:
                    variant_prices.append(Decimal(str(s["unitPrice"])))
                except Exception:
                    pass

    price_source = ""
    if ladders:
        wholesale = Decimal(str(ladders[0][1]))
        price_source = "阶梯价首档"
    elif variant_prices:
        wholesale = min(variant_prices)
        price_source = "SKU变体最低价"
    else:
        wholesale = None

    missing = []
    if not attrs.get("Model Number"):
        missing.append("货号(用商品ID兜底)")
    if wholesale is None:
        missing.append("价格")
    elif price_source == "SKU变体最低价":
        missing.append("价格取自SKU变体最低档(多变体商品)")
    if not images:
        missing.append("图片")
    # 用户 2026-11-09 裁定：以下三类后续补，本轮留空并登记
    missing.append("中文标题(后续本地AI翻译)")
    missing.append("商品状态(后续补)")
    if not attrs.get("Model Number"):
        missing.append("型号(后续人工确认)")

    return {
        "pid": pid,
        "title": title,
        "sku": attrs.get("Model Number") or pid,
        "wholesale": wholesale,
        "ladders": ladders,
        "variant_prices": variant_prices,
        "price_source": price_source,
        "images": images,
        "attrs": attrs,
        "missing": missing,
    }


def retail_price(wholesale):
    """按分档系数算零售价，算到分并去掉装饰零尾；无价返回 (空串, 空串)。"""
    if wholesale is None:
        return "", ""
    w = float(wholesale)
    idx = 0
    for th in PRICE_TIER_THRESHOLDS:
        if w >= th:
            idx += 1
    factor = PRICE_TIER_FACTORS[idx]
    val = (wholesale * Decimal(str(factor))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    s = format(val, "f").rstrip("0").rstrip(".")
    return s, str(factor)


def dedupe_skus(recs):
    """以原始货号为计数键，重复项加 -B/-C/-D 后缀并登记。"""
    seen = {}
    anomalies = []
    for r in recs:
        orig = r["sku"]
        n = seen.get(orig, 0)
        if n:
            suffix = chr(64 + n + 1)  # 第2条 -B，第3条 -C
            r["sku"] = f"{orig}-{suffix}"
            r["missing"] = list(r["missing"]) + [f"SKU重复加后缀(原{orig})"]
            anomalies.append({
                "来源商品ID": r["pid"], "货号": r["sku"], "原货号": orig,
                "问题": "同货号多品，加唯一后缀", "处置": "保留双行不合并",
            })
        seen[orig] = n + 1
    return anomalies


def guess_category(attrs, title):
    blob = (title + " " + " ".join(f"{k} {v}" for k, v in attrs.items())).lower()
    if re.search(r"\bwheel|tire|tyre|rim|bearing|axle", blob):
        if re.search(r"drive wheel|drive-wheel", blob):
            return "轮系 > 驱动轮"
        if re.search(r"load wheel|load-wheel", blob):
            return "轮系 > 承载轮"
        return "轮系"
    if re.search(r"handle|pump|seal|switch|controller|control board", blob):
        if "hydraulic pump" in blob:
            return "手柄 > 液压泵"
        if "seal" in blob:
            return "手柄 > 密封件包"
        if "handle assembly" in blob:
            return "手柄 > 手柄总成"
        if re.search(r"switch|control", blob):
            return "手柄 > 操纵开关"
        return "手柄"
    if re.search(r"frame|fork|cover|hood|mast|chassis", blob):
        return "车身"
    return ""


def build_row(rec, device_ids, use_retail):
    a = rec["attrs"]
    is_device = rec["pid"] in device_ids
    batch = "整机与设备" if is_device else "配件"

    desc_bits = [f"{k}: {v}" for k, v in a.items() if k != "Model Number"]
    if len(rec["ladders"]) > 1:
        parts = [f"≥{mq} pcs: {float(up):g}" if mq is not None else f"{float(up):g}"
                 for mq, up in rec["ladders"]]
        desc_bits.append("Volume pricing — " + "; ".join(parts))
    if rec.get("variant_prices"):
        vals = sorted(rec["variant_prices"])
        desc_bits.append("Variant prices (by spec): " + "; ".join(f"{float(v):g}" for v in vals))
    if a.get("Model Number"):
        desc_bits.append("Model Number: " + a["Model Number"])

    if use_retail:
        price, factor = retail_price(rec["wholesale"])
    else:
        price = format(rec["wholesale"], "f").rstrip("0").rstrip(".") if rec["wholesale"] is not None else ""
        factor = "1(原样)"

    vehicle_val = ""
    for k, v in a.items():
        if any(w in k.lower() for w in ("vehicle", "applicable", "forklift type")):
            for en, slug in VEHICLE_MAP.items():
                if en in v.lower():
                    vehicle_val = slug
                    break
        if vehicle_val:
            break
    capacity = ""
    for k, v in a.items():
        if "capacity" in k.lower() or "load" in k.lower():
            m = re.search(r"([\d.]+\s*(?:kg|t|ton))", v, re.I)
            if m:
                capacity = m.group(1)
                break
    material = a.get("Material", "")

    return {
        "Type": "simple",
        "SKU": rec["sku"],
        "Name": rec["title"],
        "Published": 1,
        "Is featured?": 0 if is_device else 0,
        "Visibility in catalog": "visible",
        "Short description": a.get("Forklift Attachments & Parts Type", ""),
        "Description": "\n".join(desc_bits),
        "Regular price": price,
        "Sale price": "",
        "Categories": "整机设备" if is_device else guess_category(a, rec["title"]),
        "Tags": "整机设备" if is_device else "",
        "Images": ",".join(rec["images"]),
        "Position": 0,
        "In stock?": 1,
        "Stock": "",
        "Backorders allowed?": "",
        "Attribute 1 name": "Vehicle Model",
        "Attribute 1 value(s)": vehicle_val,
        "Attribute 1 visible": 1,
        "Attribute 1 global": 1,
        "Attribute 2 name": "Capacity",
        "Attribute 2 value(s)": capacity,
        "Attribute 2 visible": 1,
        "Attribute 2 global": 1,
        "Attribute 3 name": "Material",
        "Attribute 3 value(s)": material,
        "Attribute 3 visible": 1,
        "Attribute 3 global": 1,
        "来源商品ID": rec["pid"],
        "原始标题": rec["title"],
        "批发首档价": format(rec["wholesale"], "f") if rec["wholesale"] is not None else "",
        "零售系数": factor,
        "所属批次": batch,
        "缺失项": "; ".join(rec["missing"]),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="全店商品_统一导入_464条_20261109.csv")
    ap.add_argument("--anomaly", default="进度汇报/附件_异常清单_20261109.csv")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--wholesale", action="store_true", help="不做零售加成，原样输出批发价")
    args = ap.parse_args()

    device_ids = load_device_ids()
    files = sorted(p for p in glob.glob(os.path.join(RAW_DIR, "*.json"))
                   if not os.path.basename(p).startswith("orig_"))
    recs, bad = [], []
    for f in files:
        r = load_one(f)
        if r:
            recs.append(r)
        else:
            bad.append(os.path.basename(f))

    anomalies = dedupe_skus(recs)
    if args.limit:
        recs = recs[:args.limit]
        anomalies = [x for x in anomalies if x["来源商品ID"] in {r["pid"] for r in recs}]

    out_path = os.path.join(ROOT, args.out)
    with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
        # 表头必须裸写：加引号会让首列变成 "Type" 导致映射失效
        f.write(",".join(COLUMNS) + "\n")
        w = csv.DictWriter(f, fieldnames=COLUMNS, quoting=csv.QUOTE_MINIMAL)
        for r in recs:
            w.writerow(build_row(r, device_ids, not args.wholesale))

    # 异常清单：逐条登记缺失字段与货号后缀
    anomaly_path = os.path.join(ROOT, args.anomaly)
    os.makedirs(os.path.dirname(anomaly_path), exist_ok=True)
    acols = ["来源商品ID", "货号", "原货号", "问题", "处置"]
    with open(anomaly_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=acols)
        w.writeheader()
        for r in recs:
            for m in r["missing"]:
                w.writerow({"来源商品ID": r["pid"], "货号": r["sku"], "原货号": "",
                            "问题": m, "处置": "留空待补，不编造"})
        for x in anomalies:
            w.writerow(x)

    devices = sum(1 for r in recs if r["pid"] in device_ids)
    no_price = sum(1 for r in recs if r["wholesale"] is None)
    no_img = sum(1 for r in recs if not r["images"])
    print(f"扫描文件(排除orig_) : {len(files)}")
    print(f"有效商品           : {len(recs)}")
    print(f"  整机与设备       : {devices}（归类=整机设备，不设主推）")
    print(f"  配件             : {len(recs) - devices}")
    print(f"无效跳过           : {len(bad)} {bad[:5]}")
    print(f"货号唯一           : {len(set(r['sku'] for r in recs))}/{len(recs)}")
    print(f"货号加后缀         : {len(anomalies)}")
    print(f"缺价（留空）       : {no_price}")
    print(f"缺图               : {no_img}")
    print(f"定价模式           : {'零售价(分档系数)' if not args.wholesale else '批发原价'}")
    print(f"输出               : {args.out}")
    print(f"异常清单           : {args.anomaly}")


if __name__ == "__main__":
    main()
