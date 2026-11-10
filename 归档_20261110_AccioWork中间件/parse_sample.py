# -*- coding=utf-8 -*-
import json, io, re, sys

SRC = r"C:\Users\Lenovo\.accio\accounts\1789756650\agents\MID-13756650U1789119-D6A076-6967-501B52\agent-core\tool-results\CID-03756650U1794207-D6A076-7304-187294\bash_call_a365d447f1cc4af9bfacc846.json"
with io.open(SRC, "r", encoding="utf-8") as f:
    resp = json.load(f)

assert resp.get("success") is True and resp.get("errorCode") is None, "query failed"
data = resp["data"]
if isinstance(data, str):
    data = json.loads(data)

print("top keys:", list(data.keys()))

def show(obj, depth=0, maxlist=3):
    pass

# 逐块打印结构（截断长值）
def dump(o, prefix=""):
    if isinstance(o, dict):
        for k, v in o.items():
            p = f"{prefix}.{k}" if prefix else k
            if isinstance(v, (dict, list)):
                dump(v, p)
            else:
                s = str(v)
                print(f"{p} = {s[:160]}")
    elif isinstance(o, list):
        for i, v in enumerate(o[:20]):
            dump(v, f"{prefix}[{i}]")
        if len(o) > 20:
            print(f"{prefix} ... total {len(o)} items")

for key in data:
    print(f"\n===== {key} =====")
    dump(data[key], key)
