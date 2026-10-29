"""解析浏览器另存的三个站点 HTML，提取主题、插件、页面结构、筛选器实现等硬证据。

只做只读分析，不修改任何文件。
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

BASE = Path(r"d:\MyData\projects\02_独立站")

TARGETS = {
    "A. chenkenauto.com（汽配成品站）": BASE / "BMW, Audi, VW, Porsche & Mercedes Auto Parts _ Chenken Auto.html",
    "B. Woodmart Tools 产品页": BASE / "Circular SAW M-350 - WoodMart.html",
    "C. Druco demo（abc16734）": BASE / "Home - My WordPress.html",
}

RE_THEME = re.compile(r"wp-content/themes/([A-Za-z0-9_\-]+)")
RE_PLUGIN = re.compile(r"wp-content/plugins/([A-Za-z0-9_\-]+)")
RE_BODY = re.compile(r"<body[^>]*?class=\"([^\"]*)\"", re.I | re.S)
RE_HTML = re.compile(r"<html[^>]*?class=\"([^\"]*)\"", re.I)
RE_SECTION = re.compile(r"<section[^>]*?class=\"([^\"]*)\"", re.I)
RE_H2 = re.compile(r"<h2[^>]*>(.*?)</h2>", re.I | re.S)
RE_H3 = re.compile(r"<h3[^>]*>(.*?)</h3>", re.I | re.S)
RE_IMG = re.compile(r"<img[^>]+src=\"([^\"]+?\.(?:webp|jpg|jpeg|png))", re.I)
RE_TS = re.compile(r"\bts-[a-z0-9\-]{2,40}\b")
RE_STYLE_BLOCK = re.compile(r"<style[^>]*>(.*?)</style>", re.I | re.S)
RE_TAG = re.compile(r"<[^>]+>")

MARKERS = [
    "elementor", "js_composer", "wpbakery", "et_pb_", "fusion-builder",
    "woocommerce-tabs", "additional_information", "specification",
    "yith-woocommerce-wishlist", "yith-woocommerce-compare", "woof_", "facetwp",
    "wpml", "polylang", "sitepress", "gtranslate", "trp-language-switcher",
    "wp-rocket", "litespeed", "autoptimize", "woocommerce-currency-switcher",
    "product-filter", "filter-by-attribute", "search-by-vehicle", "ymm",
    "wpcf7", "contact-form-7", "chaty", "wordfence",
]


def strip_tags(s: str) -> str:
    return re.sub(r"\s+", " ", RE_TAG.sub(" ", s)).strip()


def analyze(label: str, path: Path) -> None:
    print("=" * 80)
    print(label)
    print("=" * 80)

    if not path.exists():
        print(f"  [!] 文件不存在: {path.name}")
        return

    raw = path.read_bytes()
    html = raw.decode("utf-8", errors="replace")
    print(f"  HTML: {len(raw):,} 字节")

    themes = sorted(set(RE_THEME.findall(html)))
    plugins = sorted(set(RE_PLUGIN.findall(html)))
    print(f"\n  [主题] {themes}")

    body = RE_BODY.search(html)
    if body:
        bclasses = body.group(1).split()
        print(f"  [body class 数] {len(bclasses)}")
        sig = [c for c in bclasses if any(k in c for k in ("theme", "elementor", "woocommerce", "page-template", "home", "single", "archive", "rtl", "druco", "woodmart"))]
        print(f"  [body 关键 class] {sig[:18]}")

    htmlc = RE_HTML.search(html)
    if htmlc and "rtl" in htmlc.group(1).lower():
        print("  [RTL] html class 含 rtl")

    print(f"\n  [插件] {len(plugins)} 个")
    for p in plugins:
        print(f"    - {p}")

    # 构建器判断
    builders = []
    if "elementor" in html.lower():
        builders.append("Elementor")
    if "js_composer" in html or "wpbakery" in html.lower():
        builders.append("WPBakery")
    if "et_pb_" in html:
        builders.append("Divi")
    print(f"\n  [页面构建器] {builders or ['未检出']}")

    # 关键标记命中
    low = html.lower()
    hits = [m for m in MARKERS if m in low]
    print(f"\n  [关键标记命中] {len(hits)} 项")
    for h in hits:
        print(f"    - {h}")

    # 首页模块顺序（section class）
    secs = RE_SECTION.findall(html)
    print(f"\n  [section 数] {len(secs)}")
    for i, s in enumerate(secs[:14], 1):
        first = " ".join(s.split()[:4])
        print(f"    {i:>2}. {first}")

    # 标题结构
    h2s = [strip_tags(x) for x in RE_H2.findall(html)]
    h2s = [x for x in h2s if x][:14]
    print(f"\n  [H2 序列] 共 {len(h2s)} 条（截取前 14）")
    for i, t in enumerate(h2s, 1):
        print(f"    {i:>2}. {t[:90]}")

    # 图片格式
    imgs = RE_IMG.findall(html)
    ext = Counter(p.rsplit(".", 1)[-1].lower() for p in imgs)
    print(f"\n  [img 标签] {len(imgs)} 个，格式分布 {dict(ext)}")

    # 内联样式体积
    inline = sum(len(m) for m in RE_STYLE_BLOCK.findall(html))
    print(f"  [内联 <style> 总字节] {inline:,}")

    # ts- 组件（Theme Sky 自研）
    ts = Counter(RE_TS.findall(html))
    if ts:
        print(f"\n  [ts- 自研组件类] 共 {len(ts)} 种，Top15：")
        for k, v in ts.most_common(15):
            print(f"    - {k}  ×{v}")

    # 规格表专项
    for kw in ("additional_information", "woocommerce-tabs", "specification", "attribute"):
        n = low.count(kw)
        if n:
            print(f"\n  [规格关键词] {kw} 出现 {n} 次")
    print()


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass
    for label, path in TARGETS.items():
        analyze(label, path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
