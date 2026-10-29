"""核查站点真实主题/插件：抓 HTML 前端产物，提取 themes/plugins slug，再读 style.css 头部。

说明：服务端 PHP 源码拿不到，能拿到的是 HTML / CSS / JS 这些前端产物。
主题与插件身份在前端产物里几乎无法隐藏（资源路径 + style.css 头注释）。
"""

from __future__ import annotations

import re
import ssl
import sys
import urllib.error
import urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"

TARGETS = [
    "https://abc16734.sg-host.com/",
    "https://www.chenkenauto.com/",
]

RE_THEME = re.compile(r"wp-content/themes/([A-Za-z0-9_\-]+)")
RE_PLUGIN = re.compile(r"wp-content/plugins/([A-Za-z0-9_\-]+)")
RE_GENERATOR = re.compile(r'<meta[^>]+name=["\']generator["\'][^>]+content=["\']([^"\']+)', re.I)
RE_STYLE = re.compile(r'<link[^>]+stylesheet[^>]+href=["\']([^"\']+\.css[^"\']*)', re.I)


def fetch(url: str, timeout: int = 45) -> tuple[int, str]:
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    req = urllib.request.Request(
        url, headers={"User-Agent": UA, "Accept": "text/html,*/*", "Accept-Language": "en,zh-CN"}
    )
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        raw = r.read()
        charset = "utf-8"
        m = re.search(r"charset=([\w\-]+)", r.headers.get("Content-Type", ""), re.I)
        if m:
            charset = m.group(1)
        return r.status, raw.decode(charset, errors="replace")


def theme_header(host: str, slug: str) -> dict:
    """读 style.css 头注释，拿权威的 Theme Name / Author / Version。"""
    url = f"{host}/wp-content/themes/{slug}/style.css"
    try:
        _, css = fetch(url, timeout=30)
    except Exception as e:  # noqa: BLE001
        return {"_error": str(e)}
    head = css[:4000]
    out = {}
    for key in ("Theme Name", "Theme URI", "Author", "Author URI", "Version", "License"):
        m = re.search(rf"{key}\s*:\s*(.+)", head)
        if m:
            out[key] = m.group(1).strip()
    return out


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass

    for url in TARGETS:
        print("=" * 78)
        print(f"TARGET  {url}")
        print("=" * 78)
        try:
            status, html = fetch(url)
        except Exception as e:  # noqa: BLE001
            print(f"  [!] 抓取失败: {e}")
            continue

        print(f"  HTTP {status}   HTML {len(html):,} 字符")

        themes = sorted(set(RE_THEME.findall(html)))
        plugins = sorted(set(RE_PLUGIN.findall(html)))
        gens = RE_GENERATOR.findall(html)

        print(f"\n  [主题] {themes if themes else '(HTML 中未出现 themes 路径)'}")
        for g in set(gens):
            print(f"  [generator] {g}")

        print(f"\n  [插件] 共 {len(plugins)} 个")
        for p in plugins:
            print(f"    - {p}")

        # 补充：从 link stylesheet 里再捞一次主题名（有些主题把 css 放在 uploads）
        styles = RE_STYLE.findall(html)
        theme_like = [s for s in styles if "theme" in s.lower()]
        if theme_like:
            print(f"\n  [主题相关 CSS] {len(theme_like)} 条，示例：")
            for s in theme_like[:5]:
                print(f"    - {s}")

        for slug in themes:
            info = theme_header(url.rstrip("/"), slug)
            print(f"\n  [style.css 头注释] theme={slug}")
            if not info:
                print("    (未解析到字段)")
            for k, v in info.items():
                print(f"    {k}: {v}")

        print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
