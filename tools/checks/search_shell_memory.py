#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""壳经验库检索（只读，不联网，零第三方依赖）。

扫描 .codebuddy/memory/*.md（排除 _索引.md），按关键词找条目：
所有关键词都出现在条目正文里才算命中（多个词=取交集）。

用法：
    python tools/search_shell_memory.py 对外 文案     # 多关键词交集
    python tools/search_shell_memory.py --list       # 列出全部条目
"""
import argparse
import os
import sys

WORKSPACE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MEMORY_DIR = os.path.join(WORKSPACE, ".codebuddy", "memory")
INDEX_FILE = "_索引.md"

SECTIONS = ("问题场景", "用过的壳", "效果证据", "复用条件")


def read_text(path):
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def parse_entry(path):
    """从条目里取标题、id、tags 与正文行列表。"""
    lines = read_text(path).splitlines()
    title = ""
    eid = ""
    tags = []
    for line in lines[:10]:
        if line.startswith("# ") and not title:
            title = line[2:].strip()
        elif line.strip().startswith("- id:"):
            eid = line.split(":", 1)[1].strip()
        elif line.strip().startswith("- tags:"):
            tags = [t.strip() for t in line.split(":", 1)[1].split(",") if t.strip()]
    return {"title": title, "id": eid, "tags": tags, "lines": lines}


def section_positions(lines):
    """找四要素各小节所在行号，输出成一行摘要。"""
    found = []
    for i, line in enumerate(lines, start=1):
        for sec in SECTIONS:
            if line.strip().startswith("## ") and sec in line:
                found.append("%s:L%d" % (sec, i))
                break
    return " ".join(found)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser(description="壳经验库关键词检索（只读）")
    ap.add_argument("keywords", nargs="*", help="关键词；多个词同时命中才算")
    ap.add_argument("--list", action="store_true", help="列出全部条目")
    args = ap.parse_args()

    if not os.path.isdir(MEMORY_DIR):
        print("经验库目录不存在：%s" % MEMORY_DIR)
        sys.exit(1)

    names = sorted(n for n in os.listdir(MEMORY_DIR)
                   if n.endswith(".md") and n != INDEX_FILE)
    if not names:
        print("经验库为空（没有条目文件）")
        sys.exit(0)

    entries = [parse_entry(os.path.join(MEMORY_DIR, n)) for n in names]
    entries = [e for e in entries if e["id"]]  # 缺 id 的文件不算正式条目

    if args.list:
        print("共 %d 条条目：" % len(entries))
        for e in entries:
            print("- %s  [%s]  %s" % (e["id"], ",".join(e["tags"]), e["title"]))
        sys.exit(0)

    if not args.keywords:
        print("没给关键词。示例：python tools/search_shell_memory.py 对外 文案（或 --list）")
        sys.exit(2)

    hits = []
    for e in entries:
        matched_lines = {}  # 关键词 -> [行号]
        ok = True
        for kw in args.keywords:
            rows = [i for i, line in enumerate(e["lines"], start=1) if kw.lower() in line.lower()]
            if not rows:
                ok = False
                break
            matched_lines[kw] = rows
        if ok:
            hits.append((e, matched_lines))

    if not hits:
        print("没有同时命中 %s 的条目。换个词试试，或 --list 看全部。" % "、".join(args.keywords))
        sys.exit(0)

    print("命中 %d 条（关键词：%s）" % (len(hits), "、".join(args.keywords)))
    for e, matched in hits:
        path = os.path.join(MEMORY_DIR, e["id"] + ".md")
        print("\n[%s] %s" % (e["id"], e["title"]))
        print("  文件: %s" % path)
        print("  标签: %s" % ",".join(e["tags"]))
        print("  四要素位置: %s" % section_positions(e["lines"]))
        for kw, rows in matched.items():
            show = rows[:5]
            more = "" if len(rows) <= 5 else " …共%d行" % len(rows)
            print("  命中「%s」: L%s%s" % (kw, ",".join(str(r) for r in show), more))


if __name__ == "__main__":
    main()
