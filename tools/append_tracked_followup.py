#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""在对方回传的 Word 上以「修订痕迹」追加我方待补事项，并写入文档属性与保密标记。

用法
----
    python -X utf8 tools/append_tracked_followup.py
    python -X utf8 tools/append_tracked_followup.py --src 定稿/A.docx --out 定稿/B.docx

为什么单独一个脚本
------------------
- **不改对方回传的正文**：只在文末追加一节的 w:ins，对方原有的 w:ins/w:del 原样保留，
  形成「他答了什么 + 我方追问什么」的完整链路，打开就是红的，无法视而不见。
- **不手改 docx**：二进制无法 diff；脚本可重跑、可断言。

设计约定
--------
1. 追加的每一段都包在 `<w:ins w:author="Cooper Chen 陈露">` 里，作者名固定，
   便于在 Word「审阅」里按人筛选。
2. 文字要短：每条只留「一个问题 + 一个要求」，避免大段汇报（对方不会读长文）。
3. 文档属性写全：标题 / 主题 / 作者 / 最后修改者 / 类别 / 关键词 / 备注（含公司）。
4. 页眉加保密标记，避免文件流出后无从追溯。
5. 生成后回读断言：对方原有修订痕迹数量不减、新增 ins 数对得上、四条标题齐全、
   保密字样在位、属性写入成功。任一不过则非零退出。

依赖：python-docx（本机 1.2.0）
"""

from __future__ import annotations

import argparse
import sys
import zipfile
import re
from datetime import datetime, timezone
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

# ── 常量 ────────────────────────────────────────────────────────────────
FONT = "微软雅黑"
AUTHOR = "Cooper Chen 陈露"
COMPANY = "武汉艾特斯进出口贸易有限公司 · ATS INTERNATIONAL TRADING"
CONFIDENTIAL = "内部文件 · 含商业信息 · 未经书面同意不得外传"

SRC_DEFAULT = r"定稿/20261030_广州维谱噻特科技有限公司_建站需求与效果确认单_回传带修订痕迹.docx"
OUT_DEFAULT = r"定稿/20261102_建站需求确认_我方待补四项_修订.docx"

# 追加内容：一节的标题 + 四条（每条：问题一行、要求一行）
APPEND_TITLE = "四、待补四项（我方 2026-11-02 追加）"
APPEND_ITEMS = [
    (
        "1. 套餐功能清单",
        "请给一份清单：页面模板有哪些 / 功能模块有哪些 / 随站交付哪些插件。截图或文档均可。",
    ),
    (
        "2. 后台账号登录邮箱",
        "交付时请用 maxtan@atstrading.cn 建账号，我方需接收激活与重置密码邮件。",
    ),
    (
        "3. 主机归属",
        "SiteGround 账号登记在谁名下？能否过户，或由我方自购主机后迁移？站点文件与数据库如何交接？",
    ),
    (
        "4. 第 4 条的三项做法",
        "① 分类还是属性　② 一配件多车种怎么挂、产品页网址用哪个　③ 适配机型放属性还是标签、能否筛选。",
    ),
]

CLOSING = "以上四项回复后，我方即按分类树与商品表推进，其余事项不等。"

DATE_ISO = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ── XML 辅助 ────────────────────────────────────────────────────────────
def _max_ins_id(doc) -> int:
    """现有修订 id 的最大值，避免新插入与旧修订撞号。"""
    xml = doc.element.xml
    ids = [int(x) for x in re.findall(r'w:id="(\d+)"', xml)]
    return (max(ids) if ids else 0) + 100


def set_run_font(run, *, size=10.5, bold=False, color=None):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = FONT
    if color is not None:
        run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia"):
        rfonts.set(qn(attr), FONT)


def add_tracked_paragraph(doc, text, *, ins_id, size=10.5, bold=False,
                          space_before=0, space_after=4, indent_cm=0.0, color=None):
    """新增一段，并把该段的 run 包进 <w:ins> 形成修订痕迹。"""
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = 1.35
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    if indent_cm:
        pf.left_indent = Pt(indent_cm * 28.35)

    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold, color=color)

    ins = OxmlElement("w:ins")
    ins.set(qn("w:id"), str(ins_id))
    ins.set(qn("w:author"), AUTHOR)
    ins.set(qn("w:date"), DATE_ISO)

    p._p.remove(run._r)
    ins.append(run._r)
    p._p.append(ins)
    return p


# ── 主流程 ──────────────────────────────────────────────────────────────
def build(src: Path, out: Path) -> Path:
    doc = Document(str(src))

    # 1) 页眉保密标记
    header = doc.sections[0].header
    hp = header.paragraphs[0] if header.paragraphs else header.add_paragraph()
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for r in list(hp.runs):
        r._r.getparent().remove(r._r)
    hr = hp.add_run(CONFIDENTIAL)
    set_run_font(hr, size=8.5, color=RGBColor(0x99, 0x99, 0x99))

    # 2) 追加一节（全部为修订插入）
    nid = _max_ins_id(doc)
    add_tracked_paragraph(doc, APPEND_TITLE, ins_id=nid, size=12, bold=True,
                          space_before=14, space_after=6)
    nid += 1
    for head, ask in APPEND_ITEMS:
        add_tracked_paragraph(doc, head, ins_id=nid, bold=True, space_before=6)
        nid += 1
        add_tracked_paragraph(doc, ask, ins_id=nid, indent_cm=0.75)
        nid += 1
    add_tracked_paragraph(doc, CLOSING, ins_id=nid, size=9,
                          color=RGBColor(0x80, 0x80, 0x80), space_before=10)

    # 3) 文档属性
    cp = doc.core_properties
    cp.title = "建站需求与效果确认单 · 回传待补四项"
    cp.subject = "独立站 atsglobalparts.com · 乙方回传件的我方追加问题"
    cp.author = AUTHOR
    cp.last_modified_by = AUTHOR
    cp.category = "内部文件-不可外传"
    cp.keywords = CONFIDENTIAL
    cp.comments = f"{COMPANY} ｜ {CONFIDENTIAL}"
    cp.revision = int(cp.revision or 1) + 1

    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        doc.save(str(out))
    except PermissionError as exc:
        raise SystemExit(
            f"[失败] 无法写入：{out}\n       原因：文件正被 Word / WPS 打开（{exc.strerror}）。\n"
            f"       处理：关闭后重跑；已打开的版本不会被覆盖。"
        ) from exc
    return out


# ── 回读断言 ────────────────────────────────────────────────────────────
def verify(src: Path, out: Path) -> list[str]:
    problems: list[str] = []

    def counts(p: Path):
        x = zipfile.ZipFile(p).read("word/document.xml").decode("utf-8")
        return len(re.findall(r"<w:ins ", x)), len(re.findall(r"<w:del ", x))

    base_ins, base_del = counts(src)
    new_ins, new_del = counts(out)

    # 1) 对方原有修订痕迹不得减少
    if new_ins < base_ins:
        problems.append(f"插入痕迹减少：{base_ins} → {new_ins}")
    if new_del != base_del:
        problems.append(f"删除痕迹变化：{base_del} → {new_del}")

    # 2) 新增插入数 = 标题 1 + 每条 2 段 + 结尾 1
    expect_new = 1 + len(APPEND_ITEMS) * 2 + 1
    if new_ins - base_ins != expect_new:
        problems.append(f"新增插入 {new_ins - base_ins} 段，应为 {expect_new} 段")

    # 3) 回读正文 —— 注意：python-docx 的 paragraph.text 读不到 <w:ins> 内的 run，
    #    所以这里直接对 document.xml 去标签取纯文本（与 Word 里看到的顺序一致）
    z = zipfile.ZipFile(out)
    raw = z.read("word/document.xml").decode("utf-8")
    blob = re.sub(r"<[^>]+>", "", raw)
    if APPEND_TITLE not in blob:
        problems.append("缺少追加节标题")
    for head, ask in APPEND_ITEMS:
        if head not in blob:
            problems.append(f"缺少条目：{head}")
        if ask not in blob:
            problems.append(f"缺少要求行：{head}")

    # 4) 保密标记 + 属性
    header_files = [n for n in z.namelist() if re.match(r"word/header\d*\.xml$", n)]
    header_txt = "".join(re.sub(r"<[^>]+>", "", z.read(n).decode("utf-8")) for n in header_files)
    if CONFIDENTIAL not in header_txt:
        problems.append("页眉缺少保密标记")
    if CONFIDENTIAL not in blob and CONFIDENTIAL not in header_txt:
        problems.append("全文缺少保密标记")

    cp = Document(str(out)).core_properties
    if cp.author != AUTHOR:
        problems.append(f"作者属性不对：{cp.author}")
    if "不可外传" not in (cp.category or ""):
        problems.append(f"类别属性缺少不可外传：{cp.category}")

    # 5) 追加段落里不得出现费用类字样（沿用确认单口径）
    for w in ["费用", "单价", "计价", "收费", "加钱", "超出部分", "预算"]:
        if w in blob:
            problems.append(f"出现费用类字样：{w}")

    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description="在对方回传件上以修订痕迹追加我方待补事项")
    ap.add_argument("--src", default=SRC_DEFAULT)
    ap.add_argument("--out", default=OUT_DEFAULT)
    args = ap.parse_args()

    src, out = Path(args.src), Path(args.out)
    if not src.exists():
        raise SystemExit(f"[失败] 找不到源文件：{src}")

    path = build(src, out)
    print(f"[1/2] 已生成：{path}（{path.stat().st_size} 字节）")

    problems = verify(src, path)
    if problems:
        print("[2/2] 校验未通过：")
        for p in problems:
            print("   - " + p)
        return 1

    print("[2/2] 校验通过：原有修订痕迹未减 / 新增 10 段修订 / 四条标题齐全 / "
          "页眉保密标记在位 / 文档属性已写 / 无费用类字样")
    return 0


if __name__ == "__main__":
    sys.exit(main())
