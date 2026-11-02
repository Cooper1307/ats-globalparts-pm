#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""核验「对方回传件」有没有抹掉我方的修订痕迹。

用法
----
    python -X utf8 tools/verify_returned_docx.py --mine 定稿/我方待补.docx --returned 收到/回传.docx

为什么需要它
------------
Word 的「文档保护」是**编辑器自觉遵守的约定**：Word 认 `w:edit="trackedChanges"`，
WPS 多数版本不认这一类型，打开后可以随意编辑。也就是说——**软锁挡不住所有编辑器**。

真正可靠的是**事后核验**：对方回传后，自动比对
    ① 我方的四条标题还在不在
    ② 我方作者名下的修订（w:ins）数量有没有变少
    ③ 有没有人把我方文字"删除"掉（w:delText 里出现我方关键词）

三项任一异常即报警并非零退出。

判据口径
--------
- `w:ins` 数量**只增不减**：对方在自己那边新增修订是正常的，少了就是被"接受/拒绝"掉了
- 作者名以 `--author` 指定（默认 Cooper Chen 陈露）
- 文本比对用去标签后的纯文本，避免被格式差异干扰
"""

from __future__ import annotations

import argparse
import re
import sys
import zipfile
from pathlib import Path

DEFAULT_AUTHOR = "Cooper Chen 陈露"
# 我方追加节的关键词：任意一条消失都说明被删
KEY_TEXTS = ["待补四项", "套餐功能清单", "后台账号登录邮箱", "主机归属", "第 4 条的三项做法"]


def _doc_xml(path: Path) -> str:
    with zipfile.ZipFile(path) as z:
        return z.read("word/document.xml").decode("utf-8")


def _plain(xml: str) -> str:
    return re.sub(r"<[^>]+>", "", xml)


def _count_ins_by_author(xml: str, author: str) -> int:
    n = 0
    for m in re.finditer(r"<w:ins [^>]*w:author=\"([^\"]+)\"[^>]*>(.*?)</w:ins>", xml, re.S):
        if m.group(1) == author:
            n += 1
    return n


def _deleted_text(xml: str) -> str:
    return "".join(re.findall(r"<w:delText[^>]*>(.*?)</w:delText>", xml, re.S))


def check(mine: Path, returned: Path, author: str) -> list[str]:
    mx, rx = _doc_xml(mine), _doc_xml(returned)
    m_plain, r_plain = _plain(mx), _plain(rx)
    problems: list[str] = []

    # ① 关键文本是否还在
    for kw in KEY_TEXTS:
        if kw in m_plain and kw not in r_plain:
            problems.append(f"我方文字消失：{kw}")

    # ② 我方修订数量是否被削减
    m_ins = _count_ins_by_author(mx, author)
    r_ins = _count_ins_by_author(rx, author)
    if r_ins < m_ins:
        problems.append(f"我方修订被削减：{m_ins} → {r_ins}（有人接受/拒绝了修订）")

    # ③ 是否有删除覆盖我方文字
    dels = _deleted_text(rx)
    for kw in KEY_TEXTS:
        if kw and kw in dels:
            problems.append(f"我方文字被标记删除：{kw}")

    print(f"  我方修订（{author}）：{m_ins} → 回传件 {r_ins}")
    print(f"  回传件删除内容长度：{len(dels)} 字符")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description="核验对方回传件是否保留我方修订痕迹")
    ap.add_argument("--mine", required=True, help="我方发出的修订件")
    ap.add_argument("--returned", required=True, help="对方回传的文件")
    ap.add_argument("--author", default=DEFAULT_AUTHOR)
    args = ap.parse_args()

    mine, returned = Path(args.mine), Path(args.returned)
    for p in (mine, returned):
        if not p.exists():
            raise SystemExit(f"[失败] 找不到文件：{p}")

    print(f"[核验] {returned.name}")
    problems = check(mine, returned, args.author)
    if problems:
        print("[结果] ❌ 有异常：")
        for p in problems:
            print("   - " + p)
        return 1

    print("[结果] ✅ 我方四条待补与我方修订痕迹均完整，未被删除或接受")
    return 0


if __name__ == "__main__":
    sys.exit(main())
