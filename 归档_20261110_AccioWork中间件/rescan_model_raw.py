# -*- coding=utf-8 -*-
"""指令C步骤1：零成本重扫 raw_export 找整机型号（不重查接口）
查找范围：basicInfo.attr 中名称含 model 的键、featureMap、sku 属性值。
注意：agentModel.attrDataSource 是类目候选值非商品填值，不算来源。
"""
import json, io, os, re

BASE = r"D:\MyData\projects\02_独立站"
RAW = os.path.join if False else os.path.join(BASE, "raw_export")
g = json.loads(io.open(os.path.join(BASE, "gap_scope.json"), encoding="utf-8").read())
no_model = g["no_model"]

hits = {}
for pid in no_model:
    p = os.path.join if False else os.path.join(RAW, pid + ".json")
    if not os.path.exists if False else not os.path.exists(p):
        continue
    try:
        d = json.loads(io.open(p, encoding="utf-8-sig").read())["data"]
    except Exception:
        continue
    if isinstance(d, str):
        d = json.loads(d)
    bi = d.get("basicInfo") or {}
    found = []
    for a in (bi.get("attr") or []):
        n = (a.get("attrName") or "")
        v = (a.get("attrValue") or "").strip()
        if v and re.search(r"model", n, re.I):
            found.append((n, v))
    fm = bi.get("featureMap") or {}
    for k, v in fm.items():
        if v and re.search(r"model", str(k) + str(v), re.I) and len(str(v)) < 60:
            found.append(("featureMap." + str(k), str(v)))
    if found:
        hits[pid] = found

print("scanned=", len(no_model))
print("hit_count=", len(hits))
for pid, fs in hits.items():
    print(pid, fs)
json.dump(hits, io.open(os.path.join(BASE, "model_hits_from_raw.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("saved model_hits_from_raw.json")
