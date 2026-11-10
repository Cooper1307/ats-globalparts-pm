# -*- coding=utf-8 -*-
import json, io

SRC = r"C:\Users\Lenovo\.accio\accounts\1789756650\agents\MID-13756650U1789119-D6A076-6967-501B52\agent-core\tool-results\CID-03756650U1794207-D6A076-7304-187294\bash_call_a365d447f1cc4af9bfacc846.json"
with io.open(SRC, "r", encoding="utf-8") as f:
    resp = json.load if False else json.load(f) if False else json.loads(f.read())
data = resp["data"]
if isinstance(data, str):
    data = json.loads(data)

bi = data.get("basicInfo", {})
print("== basicInfo keys:", list(bi.keys()))
for k, v in bi.items():
    if isinstance(v, list):
        print(f"  {k}: list[{len(v)}]")
        for i, it in enumerate(v[:8]):
            s = json.dumps(it, ensure_ascii=False)
            print(f"    [{i}] {s[:300]}")
    elif isinstance(v, dict):
        print(f"  {k}: dict keys={list(v.keys())}")
    else:
        print(f"  {k} = {str(v)[:200]}")

print("\n== categoryId:", data.get("categoryId"))
tr = data.get("trade", {})
print("== trade:", json.dumps(tr, ensure_ascii=False)[:600])

# 商品已填属性通常在同级的 attr / sku 字段
for k in ("attr", "sku", "skus"):
    if k in data:
        print(f"\n== top.{k}:", json.dumps(data[k], ensure_ascii=False)[:1500])
