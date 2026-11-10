# -*- coding=utf-8 -*-
"""对全店 464 个商品标题做 配件/整机/其他 初步分类（仅用于第一步清单口径统计）。
判定口径（用户给定）：
- 配件：易损件、替换件、耗材、轮子、轴承、控制板、泵、密封件、手柄总成等
- 整机：整台叉车、整台托盘车等完整设备
规则：先按"部件词"命中=>配件；再按"整机词"命中=>整机；都未命中=>待复核。
输出: classify_result.json + 控制台统计 + 待复核明细
"""
import json, re, io, sys

SRC = r"D:\MyData\projects\02_独立站\collect_full_list_raw.json"

with io.open(SRC, "r", encoding="utf-8") as f:
    data = json.load(f)

items = data["data"]["items"]
total = data["data"]["total"]
assert len(items) == total, f"行数{len(items)} != total{total}"

def norm(t):
    return " " + t.lower() + " "

# 配件类部件词（含总成/备件语境）
PART_WORDS = [
    "parts", "part ", "spare", "replacement", "wear part", "consumable",
    "wheel", "caster", "castor", "tyre", "tire", "bearing",
    "control board", "controller", "circuit board", "pcb", "display", "dashboard", "meter",
    "pump", "seal", "gasket", "o-ring", "o ring", "hydraulic pump", "pump unit", "pump motor", "gear pump",
    "handle", "accelerator", "throttle", "emergency reverse", "rocker switch", "switch",
    "drive unit", "drive motor", "traction motor", "travel motor", "lift motor", "motor",
    "charger", "battery pack", "forklift battery", "battery for",
    "fork", "forks ", "forks", "load backrest", "backrest",
    "chain", "filter", "hose", "valve", "brake", "coupling", "shaft",
    "gearbox", "transaxle", "wheel hub", "hub ", "roller",
    "bumper", "seat ", "cover", "bulb", "lamp", "light",
    "keyswitch", "key switch", "contactor", "relay", "encoder", "sensor",
    "oil seal", "repair kit", "kit for", "assy", "assembly",
    "step", "tread", "profile",  # 三菱梯级类
    "brush", "carbon brush", "fuse", "belt",
]
# 整机词
WHOLE_WORDS = [
    "pallet truck", "pallet jack", "palletstacker", "stacker", "forklift", "fork lift",
    "lift table", "scissor lift", "lifting table", "dolly", "trolley", "cart",
    "hand truck", "hand pallet", "walkie", "rider", "tugger", "tow tractor",
    "crane", "hoist", "drum", "workbench", "shelf", "shelving", "racking", "container ramp",
    "lift", "muletto", "transpallet", "trans pallet", "carreta", "carretilla",
    "stapler",  # 西语堆高机? 待核
]
# 整机词命中后仍需回捞为配件的强部件信号（如 "Handle for Pallet Truck"）
PART_OVERRIDE = ["handle", "wheel", "bearing", "motor", "charger", "controller", "board",
                 "pump", "seal", "fork ", "forks", "assy", "assembly", "parts", "spare",
                 "replacement", "caster", "display", "switch", "battery", "tyre", "tire"]

parts, whole, review = [], [], []
for it in items:
    t = it["title"]
    n = norm(t)
    part_hit = [w for w in PART_WORDS if w in n]
    whole_hit = [w for w in WHOLE_WORDS if w in n]
    # 标题末尾/短语中的 "for xxx truck/forklift" 表示适用车型而非整机在售
    if part_hit and (not whole_hit or any(w in n for w in PART_OVERRIDE)):
        # 有部件词：若同时命中整机词，检查部件词是否更主导（含 parts/assy/for 结构）
        if whole_hit:
            if any(w in n for w in ["parts", "spare", "replacement", "assy", "assembly", " for "]):
                parts.append(it)
            else:
                review.append((it, "部件+整机词并存", part_hit, whole_hit))
        else:
            parts.append(it)
    elif whole_hit:
        whole.append(it)
    elif part_hit:
        parts.append(it)
    else:
        review.append((it, "均未命中", part_hit, whole_hit))

print(f"total={total}  parts={len(parts)}  whole={len(whole)}  review={len(review)}")
print("\n===== 待复核明细 =====")
for it, why, ph, wh in review:
    print(f"{it['productId']} | {why} | part={ph} whole={wh} | {it['title']}")

out = {
    "total": total,
    "parts_ids": [it["productId"] for it in parts],
    "whole_ids": [it["productId"] for it in whole],
    "review_ids": [it["productId"] for it, *_ in review],
    "items": {it["productId"]: it["title"] for it in items},
}
with io.open(r"D:\MyData\projects\02_独立站\classify_result.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("\nsaved classify_result.json")
