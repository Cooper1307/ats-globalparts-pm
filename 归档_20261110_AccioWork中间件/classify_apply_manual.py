# -*- coding=utf-8 -*-
"""应用 67 件待复核商品的人工判定，生成第一步最终口径统计。"""
import json, io

BASE = r"D:\MyData\projects\02_独立站"
with io.open(BASE + r"\classify_result.json", "r", encoding="utf-8") as f:
    cr = json.load(f)

# 人工判定（逐条来自标题复核）
parts_manual = [
    "1601840806591",  # 负载轮 80x60 6204轴承
    "1601910437131",  # 同上重复品
    "1601887600756",  # 电机控制器 YOUHENG 1212P
    "1601873550749",  # 转向控制器 ZAPI EPS-DC0
    "1601779690965",  # 轮子4件套装
    "1601947766842",  # 12V105Ah 电池（替换件口径待定）
    "1601947511668",  # 12V150Ah 电池（待定）
    "1601801067442",  # 24V20Ah 锂电池 CBD15J-LI-S（待定）
    "1601800408270",  # 24V40Ah 锂电池 CBD15J-LI-S（待定）
    "1601912544756",  # 24V8A 充电器 Accessories
    "1601821807489",  # 高温脚轮
    "1601913638647",  # 关节轴承 GE70ES
    "1601914511073",  # 关节轴承 GE90ES
    "11000037065204",  # GB882 销轴（待定，销类标准件）
]
whole_manual = [
    "1601741192114","1601925268145","1601925586212","1601922967709","1601920567282",
    "1601833376279","1601923305070","1601920814865","1601925055965","1601926790324",
    "1601925571782","1601926785723","1601926296514","1601741465007","1601739948389",
    "1601923045501","1601739950285","1601779807406","1601824071267","1601816539047",
    "1601801030550","1601821723866","1601808900180","1601807231366","1601822578563",
    "1601779743800","1601741487053","1601744897664","10000041425286","1601761467817",
    "1601706405794","1601744330231","1601771645568","12000002160974","1601728600308",
    "1601737130161",
]
other_equipment = [  # 非叉车/托盘车整机的设备与器具
    "1601761554438","1601722880201","1601723222549","1601744950082","1601821877527",
    "1601982282343","1601821858679","12000002258204","12000002280296","1601744862477",
    "1601869388685","1601866688017","1601811924605","1601771591940",
]
other_misc = [  # 电子/其他
    "1601962547070","1601915832691","1601781321962",
]

review_ids = set(cr["review_ids"])
manual_all = parts_manual + whole_manual + other_equipment + other_misc
assert len(manual_all) == len(set(manual_all)) == len(review_ids), \
    f"人工判定{len(set(manual_all))} != 待复核{len(review_ids)}"
assert set(manual_all) == review_ids, "人工判定ID集合与待复核不一致"

parts = cr["parts_ids"] + parts_manual
whole = cr["whole_ids"] + whole_manual
items = cr["items"]
assert len(parts) == len(set(parts)) and len(whole) == len(set(whole))
assert len(parts) + len(whole) + len(other_equipment) + len(other_misc) == cr["total"]

out = {
    "total": cr["total"],
    "parts_count": len(parts), "parts_ids": parts,
    "whole_count": len(whole), "whole_ids": whole,
    "other_equipment_count": len(other_equipment), "other_equipment_ids": other_equipment,
    "other_misc_count": len(other_misc), "other_misc_ids": other_misc,
    "uncertain_for_user": {
        "battery_charger_as_parts": ["1601947766842","1601947511668","1601801067442","1601800408270","1601912544756"],
        "pin_standard_part": ["11000037065204"],
        "conversion_forklift": ["1601779807406","1601801030550"],
        "stainless_pallet": ["12000002280296"],
    },
    "titles": {pid: items[pid] for pid in parts + whole + other_equipment + other_misc},
}
with io.open(BASE + r"\classify_final.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print(f"total={out['total']} parts={out['parts_count']} whole={out['whole_count']} "
      f"other_equipment={out['other_equipment_count']} other_misc={out['other_misc_count']}")
print("saved classify_final.json")
