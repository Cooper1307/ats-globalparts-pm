#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""生成《第二轮问题清单》docx（发给建站方，逐条回复用）。

与第一份《建站需求与效果确认单》分开的原因：第一份问的是"做成什么样"，
这一份只列"还需要贵司确认或配合的具体事项"，条目更短、更好回复。

用法
----
    python -X utf8 tools/make_vendor_round2_docx.py

设计约定（与第一份一致）
-----------------------
- 文案唯一真源在下面的 SECTIONS，改字只改这里再重跑；
- 生成后回读断言：条目齐全、关键句在位、无费用类字样；
- 元数据、页眉保密标记、编辑保护统一交给 tools/docx_harden.py；
- 人工编号，不用 Word 自动编号（WPS 打开会重排）。
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor

sys.path.insert(0, str(Path(__file__).resolve().parent))
from docx_harden import protect_docx, resolve_password, set_metadata, sha256_of  # noqa: E402

FONT = "微软雅黑"
CONFIDENTIAL = "内部文件 · 含商业信息 · 未经书面同意不得外传"
COMPANY = "武汉艾特斯进出口贸易有限公司 · ATS INTERNATIONAL TRADING"
OUT_DEFAULT = "20261102_独立站第二轮问题清单_给建站方.docx"

# 编辑限制的「范围」：整篇只读会让对方连「回复：」空行都写不进去（只能加批注），
# 所以只把需要对方作答的第三、四节圈成例外区，第一、二、五节保持不可编辑。
EDITABLE_AFTER = "三、功能逐项确认"
EDITABLE_BEFORE = "五、时间"

# 只有这两节需要对方填。一、二、五节既然不可编辑，就不该留「回复：」空行——
# 否则对方点进去发现打不了字，会以为文件坏了（2026-11-02 用户指出）。
ANSWER_SECTIONS = ("三、", "四、")

SECTIONS = [
    ("一、分类结构（**我方自行按教程建立**，本节作为我方口径备案）", [
        "第一层 车种：手动托盘车 / 电动托盘车 / 电动堆高车 / 前移式叉车 / 平衡重叉车",
        "第二层 部位（大类）：Body 车身 / Wheel 轮系 / Handle 手柄",
        "第三层 配件",
        "品牌、型号、适配机型（Toyota 8FBE、合力 CPCD30 这类）放产品属性，用于筛选。",
        "为什么这样分：买家是按车找配件的，首页第一层放车种，"
        "他不用先知道配件叫什么名字。站内搜索我们也会用，但那是兜底，导航才是主路。",
        "说明：分类与属性的具体配置由我方按贵司提供的教程自行操作，"
        "本节仅用于说明我方的结构口径，**不需要贵司代为建立**；"
        "需要贵司确认的只是这些功能在交付站点上可用（见第三节）。",
    ]),
    ("二、DNS 与安装顺序", [
        "1. 解析已由我方在阿里云完成（11-02 16:00 回读确认）：atsglobalparts.com 与 www 均指向 "
        "35.215.119.253，线路为默认，TTL 600；NS 保持阿里云不变。",
        "2. **请直接安装在 atsglobalparts.com 这个域名上，不要装到临时域名**——"
        "域名已可正常解析，证书可正常签发。",
        "3. 站点装好后，www 到主域的 301 跳转请保留（目前该服务器上已具备）。",
    ]),
    ("三、功能逐项确认（贵司说清单上的功能都包含，请按「装不装 / 怎么装 / 谁提供」回复）", [
        "1. 多语言——贵司发来的语言切换截图是另一个客户站的。我们这个站是否同样装一套？"
        "插件由贵司提供还是我方自备？",
        "2. 站内搜索——确认包含。900 多个配件的搜索，是主题自带还是需要另配？",
        "3. 订单跟踪——确认包含。准备对接哪几家物流（给主流几家即可）？",
        "4. 在线询盘（RFQ）——确认包含。是插件还是主题自带？在产品页怎么触发？"
        "我们要做到：整机与大件不显示价格、只留表单；小件正常在线购买。",
        "5. 属性筛选——贵司说是自带的。确认可以直接按「适配机型」属性在产品页筛选。",
        "以上五项请明确「交付时是否已装好、还是需要我方按教程配置」；"
        "凡需要我方自行配置的，请把对应教程或操作路径一并发来，我方照做。",
    ]),
    ("四、交付当天请一并给我的四项", [
        "1. 后台管理员账号与密码（登录邮箱 maxtan@atstrading.cn）。",
        "2. 站点源码包（zip）。",
        "3. 已安装插件清单，含每个插件的授权方与到期时间。",
        "4. SSL 证书信息，以及 SiteGround 账号归属的书面说明"
        "（贵司名下、一年后到期可迁移，这一点请写在交付文件里）。",
    ]),
    ("五、时间", [
        "第三节五项与第四节四项，请于 11 月 3 日 12:00 前回复即可；"
        "第一、二节我方同步执行，无需等待。",
    ]),
]

# 需要对方填的空位总数 = 三、四节的条目数
ANSWER_SLOTS = sum(len(v) for k, v in SECTIONS if k.startswith(ANSWER_SECTIONS))

KEY_PHRASES = ["车种", "部位", "35.215.119.253", "多语言", "站内搜索", "在线询盘",
               "源码包", "管理员账号", "11 月 3 日 12:00 前"]


def _add_rich(p, text: str, size=10, color=None):
    """把文案里的 **强调** 转成 Word 粗体，符号本身不落盘。

    Markdown 的 ** 在 docx 里不会被解析，直接写进去 Word 就原样显示星号——
    2026-11-02 已在第二轮清单 v1 上踩过一次，此处统一收口。
    """
    for i, seg in enumerate(text.split("**")):
        if not seg:
            continue
        _font(p.add_run(seg), size=size, bold=(i % 2 == 1), color=color)


def _font(run, size=10.5, bold=False, color=None):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = FONT
    if color is not None:
        run.font.color.rgb = color
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    rpr = run._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia"):
        rf.set(qn(a), FONT)


def build(out: Path) -> Path:
    doc = Document()
    for s in doc.sections:
        s.top_margin = s.bottom_margin = Pt(56)
        s.left_margin = s.right_margin = Pt(62)

    hp = doc.sections[0].header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _font(hp.add_run(CONFIDENTIAL), size=8.5, color=RGBColor(0x99, 0x99, 0x99))

    t = doc.add_paragraph()
    _font(t.add_run("独立站 atsglobalparts.com · 第二轮问题清单"), size=15, bold=True)
    t.paragraph_format.space_after = Pt(2)
    st = doc.add_paragraph()
    _font(st.add_run("独立站 atsglobalparts.com"), size=9, color=RGBColor(0x88, 0x88, 0x88))
    st.paragraph_format.space_after = Pt(10)

    for label, value in [
        ("致", "广州维谱噻特科技有限公司 ｜ CICI、Jerry、Cherry"),
        ("发件", "武汉艾特斯进出口贸易有限公司（ATS INTERNATIONAL TRADING）"),
        ("日期", "2026-11-02"),
        ("回复期限", "2026-11-03（周二）12:00 前，第三节与第四节即可"),
        ("回复方式", "在第三、四节各条下方的空白行处直接填写，回传即可"),
    ]:
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(1)
        _font(p.add_run(f"{label}："), size=9.5, bold=True)
        _font(p.add_run(value), size=9.5)

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(8)
    _font(p.add_run("本清单只列还需要贵司确认或配合的具体事项，逐条回复即可；"
                    "不需要另做方案。"), size=10)

    for title, lines in SECTIONS:
        h = doc.add_paragraph()
        h.paragraph_format.space_before = Pt(12)
        h.paragraph_format.space_after = Pt(4)
        # 标题整行已是粗体，里面的 ** 直接去掉即可
        _font(h.add_run(title.replace("**", "")), size=11.5, bold=True)
        need_answer = title.startswith(ANSWER_SECTIONS)
        for ln in lines:
            b = doc.add_paragraph()
            b.paragraph_format.space_after = Pt(3)
            b.paragraph_format.line_spacing = 1.3
            b.paragraph_format.left_indent = Pt(10)
            _add_rich(b, ln, size=10)
            if not need_answer:
                continue
            r = doc.add_paragraph()
            r.paragraph_format.space_after = Pt(6)
            r.paragraph_format.left_indent = Pt(10)
            _font(r.add_run("回复："), size=9, color=RGBColor(0x99, 0x99, 0x99))

    c = doc.add_paragraph()
    c.paragraph_format.space_before = Pt(12)
    _font(c.add_run("武汉艾特斯进出口贸易有限公司 · ATS INTERNATIONAL TRADING ｜ "
                    "项目负责人：陈露（Cooper） ｜ 官方 WhatsApp：+86 152 8265 1307"),
          size=9, color=RGBColor(0x80, 0x80, 0x80))

    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out))
    return out


def verify(out: Path) -> list[str]:
    doc = Document(str(out))
    blob = "\n".join(p.text for p in doc.paragraphs)
    problems = []
    for kw in KEY_PHRASES:
        if kw not in blob:
            problems.append(f"缺少关键内容：{kw}")
    for w in ["费用", "单价", "计价", "收费", "加钱", "超出部分"]:
        if w in blob:
            problems.append(f"出现费用类字样：{w}")
    if "\u3000" in blob:
        problems.append("出现全角空格 U+3000（Word 会显示成方框）")
    if "**" in blob:
        problems.append("正文里残留 Markdown 粗体符号 **（应转成 Word 粗体，不能显示星号）")
    n = blob.count("回复：")
    if n != ANSWER_SLOTS:
        problems.append(f"回复空位 {n} 个，应正好 {ANSWER_SLOTS} 个（三、四节各条一个）")

    # 编辑限制的范围：只读 + 只放开第三、四节
    import zipfile
    with zipfile.ZipFile(out) as z:
        body = z.read("word/document.xml").decode("utf-8")
        st = z.read("word/settings.xml").decode("utf-8")
    if '<w:documentProtection' not in st or 'w:edit="readOnly"' not in st:
        problems.append("未加只读保护（w:edit=readOnly）")
    elif "<w:trackChanges/>" not in st:
        problems.append("只读保护未同时开启默认修订（w:trackChanges），例外区改动不会留痕")
    if "<w:permStart" not in body or "<w:permEnd" not in body:
        problems.append("缺少可编辑例外区（对方将无法在「回复：」处作答，只能加批注）")
    else:
        a = body.find("<w:permStart")
        b = body.find("<w:permEnd")
        t3 = body.find(EDITABLE_AFTER)
        t5 = body.find(EDITABLE_BEFORE)
        if not (0 <= t3 < a < b < t5):
            problems.append("可编辑区没有正好覆盖第三、四节（起止锚点位置不对）")
        inside = body[a:b].count("回复：")
        outside = body[:a].count("回复：") + body[b:].count("回复：")
        if inside != ANSWER_SLOTS:
            problems.append(f"可编辑区里「回复：」只有 {inside} 个，应 {ANSWER_SLOTS} 个")
        if outside:
            problems.append(f"不可编辑区残留 {outside} 个「回复：」空行"
                            "（对方点进去打不了字，会以为文件坏了）")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description="生成《第二轮问题清单》docx")
    ap.add_argument("--out", default=OUT_DEFAULT)
    ap.add_argument("--password", default=None)
    args = ap.parse_args()

    out = Path(args.out)
    path = build(out)
    set_metadata(path,
                 title="独立站 atsglobalparts.com · 第二轮问题清单",
                 subject="DNS、分类结构、功能缺口与交付清单",
                 comments=f"{COMPANY} ｜ {CONFIDENTIAL}")
    pwd = resolve_password(args.password)
    if pwd:
        protect_docx(path, pwd, mode="readonly",
                     editable=(EDITABLE_AFTER, EDITABLE_BEFORE))
        print(f"[保护] 已加：只读，例外区＝{EDITABLE_AFTER} 之后 → {EDITABLE_BEFORE} 之前")
    print(f"[生成] {path}（{path.stat().st_size} 字节）")
    print(f"[指纹] SHA256 {sha256_of(path)}")

    problems = verify(path)
    if problems:
        print("[校验] 未通过：")
        for p in problems:
            print("   - " + p)
        return 1
    print("[校验] 通过：五个部分齐全 / 关键句在位 / 回复空位只在三、四节 "
          f"({ANSWER_SLOTS} 个) / 只读+例外区 / 无费用类字样")
    return 0


if __name__ == "__main__":
    sys.exit(main())
