# -*- coding=utf-8 -*-
"""指令C步骤2：从公开商详页抠 Model Number。用法：
  python fetch_detail_model.py test <pid> [pid...]     测试模式，打印结果不落盘
  python fetch_detail_model.py batch <ids.json> <out.json>  批量模式，断点续跑
"""
import re, sys, json, io, os, time, urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"

def fetch(pid):
    url = "https://www.alibaba.com/product-detail/x_%s.html" % pid
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml",
    })
    with urllib.request.urlopen(req, timeout=45) as r:
        return url, getattr(r, "status", 200), r.read().decode("utf-8", "ignore")

def extract_model(html):
    m = re.findall(r'"attrName"\s*:\s*"Model\s*Number"\s*,\s*"attrValue"\s*:\s*"([^"]{1,80})"', html)
    vals = [v for v in m if v and v not in ("None", "N/A", "null")]
    if vals:
        return vals[0], "json_attr"
    m2 = re.findall(r'Model\s*Number[^{}"]{0,120}?"(?:attrValue|value)"\s*:\s*"([^"]{1,80})"', html)
    vals2 = [v.strip() for v in m2 if v.strip() and v.strip() != "None"]
    if vals2:
        return vals2[0], "json_attr2"
    m3 = re.findall(r"Model Number\s*</[^>]+>\s*<[^>]+>\s*([^<>]{1,80})<", html)
    vals3 = [v.strip() for v in m3 if v.strip() and v.strip() != "None"]
    if vals3:
        return vals3[0], "html_block"
    if re.search(r"captcha|punish|Slide to verify|access denied", html, re.I):
        return None, "blocked"
    return None, "no_model_field"

def run_one(pid, tries=3):
    last = None
    for t in range(1, tries + 1):
        try:
            url, status, html = fetch(pid)
            v, how = extract_model(html)
            return {"pid": pid, "ok": True, "http": status, "len": len(html),
                    "model": v, "via": how, "url": url}
        except Exception as e:
            last = repr(e)[:200]
            time.sleep(3 * t)
    return {"pid": pid, "ok": False, "err": last}

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "test":
        for pid in sys.argv[2:]:
            r = run_one(pid)
            print(json.dumps(r, ensure_ascii=False)[:220])
    else:
        ids_file, out_file = sys.argv[2], sys.argv[3]
        ids = json.loads(io.open(ids_file, encoding="utf-8").read())
        done = {}
        if os.path.exists(out_file):
            try:
                done = {r["pid"]: r for r in json.loads(io.open(out_file, encoding="utf-8").read())}
            except Exception:
                done = {}
        results = list(done.values())
        for i, pid in enumerate(ids):
            if pid in done:
                continue
            r = run_one(pid)
            results.append(r)
            if (i + 1) % 10 == 0 or not r["ok"]:
                json.dump(results, io.open(out_file, "w", encoding="utf-8"), ensure_ascii=False)
                print("%d/%d pid=%s ok=%s model=%r via=%s" % (
                    i + 1, len(ids), pid, r["ok"], r.get("model"), r.get("via") or r.get("err")), flush=True)
            time.sleep(0.6)
        json.dump(results, io.open(out_file, "w", encoding="utf-8"), ensure_ascii=False if False else False)
        print("DONE total=", len(results))
