# -*- coding: utf-8 -*-
# 九项测试本机预跑（只读）：连通/搜索/筛选/图片/速度/死链。
# 支付、表单、真机三项要人办，不在本脚本。
# 用法: python tools/verify_prelaunch_suite.py [--quick]
# 单线程本地站每页约8秒：全程串行。结果实时写 json，中断可续跑。
import os
import re
import sys
import json
import time
import urllib.request
import urllib.error
from urllib.parse import urljoin, urlparse, quote

BASE = "http://127.0.0.1:8080"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "进度汇报", "20261116_九项测试预跑数据.json")
QUICK = "--quick" in sys.argv

KEY_PAGES = ["/", "/shop/", "/contact-us/",
             "/product-category/body/", "/product-category/wheel/", "/product-category/handle/"]
SEARCH_WORDS = ["forklift", "filter", "battery", "seal kit", "AC15", "hose"]
LOC_RE = re.compile(r"<loc>(.*?)</loc>", re.IGNORECASE)
IMG_RE = re.compile(r"<img[^>]+src=[\"']([^\"']+)[\"']", re.IGNORECASE)
HREF_RE = re.compile(r"href=[\"']([^\"'#]+)[\"']", re.IGNORECASE)
PROD_URL_RE = re.compile(r'href=["\']([^"\']*/product/[^"\']*)["\']', re.IGNORECASE)
NOISE = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg", ".css", ".js",
         ".ico", ".woff", ".woff2", ".ttf", ".xml", ".json", ".txt")


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def fetch(url, timeout=45):
    # GET 一次：返回 (status, body, 耗时秒, 错误文本)。status=0 连接层失败。
    # 中文文件名要先百分号编码，否则 urllib 直接抛错（本地站图片有中文名）。
    parts = urlparse(url)
    safe_path = quote(parts.path, safe="/%:@&=+~,!$&'()*;")
    safe_url = "%s://%s%s%s%s" % (parts.scheme, parts.netloc, safe_path,
                                  ("?" + parts.query) if parts.query else "",
                                  ("#" + parts.fragment) if parts.fragment else "")
    start = time.time()
    req = urllib.request.Request(safe_url, headers={"User-Agent": "ATS-verify/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", "replace")
            return resp.status, body, round(time.time() - start, 2), ""
    except urllib.error.HTTPError as e:
        return e.code, "", round(time.time() - start, 2), str(e)
    except Exception as e:
        return 0, "", round(time.time() - start, 2), repr(e)


def load_results():
    if os.path.exists(OUT):
        with open(OUT, "r", encoding="utf-8") as fh:
            return json.load(fh)
    return {"started": now(), "checks": {}}


def save_results(data):
    tmp = OUT + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, OUT)


def is_tested(data, section, url):
    # 连接层失败(status=0，本地站偶尔僵死导致)不算已测，重跑时自动重试；
    # 真实响应(含404)算已测，避免反复撞同一个死链。
    e = data["checks"].get(section, {}).get(url)
    return e is not None and e["status"] != 0


def record(data, section, url, status, secs, err, extra=None):
    entry = {"status": status, "secs": secs, "at": now()}
    if err:
        entry["err"] = err[:200]
    if extra:
        entry.update(extra)
    data["checks"].setdefault(section, {})[url] = entry
    save_results(data)


def same_site(url):
    # mailto:/tel: 这类 netloc 也是空串，必须先按协议排除
    if not url.startswith(("http://127.0.0.1:8080", "http://localhost:8080", "/")):
        return False
    return urlparse(url).netloc in ("", "127.0.0.1:8080", "localhost:8080")


def check_page(data, section, url, want_products=False):
    # 访问一页并记录；已测过直接回放缓存。返回 (status, body, secs, 商品数)。
    if is_tested(data, section, url):
        e = data["checks"][section][url]
        return e["status"], "", e["secs"], e.get("products", 0)
    status, body, secs, err = fetch(url)
    count = len(set(PROD_URL_RE.findall(body))) if (body and want_products) else 0
    extra = {"products": count} if want_products else None
    record(data, section, url, status, secs, err, extra)
    print("%-4s %5.1fs %-70s %s" % (status, secs, url[:70], ("n=%d" % count) if want_products else ""), flush=True)
    return status, body, secs, count


def collect_sitemap(data):
    # 从 wp-sitemap.xml 汇总全部商品/页面 URL（缓存进 data，只收一次）
    if "sitemap_urls" in data:
        return data["sitemap_urls"]
    urls = []
    s0, body, secs, err = fetch(BASE + "/wp-sitemap.xml")
    record(data, "站点地图索引", BASE + "/wp-sitemap.xml", s0, secs, err)
    print("%-4s %5.1fs %s" % (s0, secs, BASE + "/wp-sitemap.xml"), flush=True)
    if s0 == 200:
        subs = [u for u in LOC_RE.findall(body) if "product" in u or "page-sitemap" in u]
        for sm in subs:
            s2, b2, secs2, err2 = fetch(sm)
            record(data, "站点地图索引", sm, s2, secs2, err2)
            print("%-4s %5.1fs %s" % (s2, secs2, sm), flush=True)
            if s2 == 200:
                urls.extend(LOC_RE.findall(b2))
    urls = sorted(set(urls))
    data["sitemap_urls"] = urls
    save_results(data)
    print("sitemap urls:", len(urls), flush=True)
    return urls


def main():
    data = load_results()
    print("mode:", "quick" if QUICK else "full", flush=True)

    print("\n== 1 关键页连通 ==", flush=True)
    for path in KEY_PAGES:
        check_page(data, "关键页", BASE + path, want_products=True)

    print("\n== 3 搜索 ==", flush=True)
    for word in SEARCH_WORDS:
        check_page(data, "搜索", BASE + "/?s=" + quote(word) + "&post_type=product", want_products=True)

    print("\n== 4 筛选 ==", flush=True)
    _, home_html, _, _ = check_page(data, "关键页", BASE + "/", want_products=True)
    # 首页 body 只在首次访问时有；续跑时从缓存拿不到 body，就重新取一次（8 秒可接受）
    if not home_html:
        _, home_html, _, _ = fetch(BASE + "/")
    links = set()
    for m in HREF_RE.finditer(home_html or ""):
        u = urljoin(BASE + "/", m.group(1)).split("#")[0]
        if same_site(u) and ("/product-category/" in u or "?pa_" in u or "&pa_" in u):
            links.add(u)
    for u in sorted(links):
        check_page(data, "筛选", u, want_products=True)

    print("\n== 7 站内链接走查 ==", flush=True)
    seeds = [BASE + p for p in ("/", "/shop/", "/contact-us/")]
    hrefs = set()
    imgsrc = set()
    for seed in seeds:
        s, body, secs, err = fetch(seed)
        if s != 200 or not body:
            continue
        for m in HREF_RE.finditer(body):
            u = urljoin(seed, m.group(1)).split("#")[0]
            if same_site(u) and not u.lower().endswith(NOISE):
                hrefs.add(u)
        for m in IMG_RE.finditer(body):
            src = m.group(1)
            if not src.startswith("data:"):
                imgsrc.add(urljoin(seed, src))

    link_list = sorted(hrefs)
    if QUICK:
        link_list = link_list[:50]
    for u in link_list:
        check_page(data, "站内链接", u)

    if not QUICK:
        print("\n== 站点地图全量 ==", flush=True)
        for u in collect_sitemap(data):
            check_page(data, "站点地图", u)

    print("\n== 5 图片可达性 ==", flush=True)
    imgs = sorted(imgsrc)
    if QUICK:
        imgs = imgs[:30]
    for u in imgs:
        if not is_tested(data, "图片", u):
            s, _, secs, err = fetch(u, timeout=30)
            record(data, "图片", u, s, secs, err)
            print("%-4s %5.1fs %s" % (s, secs, u[:90]), flush=True)

    print("\n== 汇总 ==", flush=True)
    for section in sorted(data["checks"]):
        entries = data["checks"][section]
        bad = {u: e for u, e in entries.items() if e["status"] not in (200, 301, 302, 304)}
        print("%-12s 总数%4d 非200:%3d" % (section, len(entries), len(bad)), flush=True)
        for u, e in list(bad.items())[:20]:
            print("   %s %s %s" % (e["status"], u[:95], e.get("err", "")[:50]), flush=True)

    secs_all = [e["secs"] for sec in data["checks"].values() for e in sec.values()]
    if secs_all:
        ordered = sorted(secs_all)
        mid = ordered[len(ordered) // 2]
        p90 = ordered[min(int(len(ordered) * 0.9), len(ordered) - 1)]
        print("速度 样本%d 中位%.1fs P90 %.1fs 最慢%.1fs" % (len(ordered), mid, p90, ordered[-1]), flush=True)
        slow = sorted(((e["secs"], u) for sec in data["checks"].values() for u, e in sec.items()), reverse=True)[:10]
        print("最慢10条:", flush=True)
        for secs, u in slow:
            print("   %6.1fs %s" % (secs, u[:100]), flush=True)

    data["finished"] = now()
    save_results(data)
    print("\nsaved:", OUT, flush=True)


if __name__ == "__main__":
    main()




