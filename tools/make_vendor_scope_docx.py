#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""生成《建站需求与效果确认单》docx（供广州维谱噻特 CICI / Jerry 逐条作答后回传）。

用法
----
    python -X utf8 tools/make_vendor_scope_docx.py
    python -X utf8 tools/make_vendor_scope_docx.py --out some_name.docx

设计约定
--------
1. **docx 不手改**：文案全部在下面的 SECTIONS 里，改字只改这里再重跑脚本。
   手改 docx 会产生第二套口径，且二进制无法 diff。
2. **只谈「做成什么样」与「怎么配合」，一个字不提钱**（2026-10-30 录音定调）：
   建站费一次性封顶且已付清，对方从未提过加价；主动问"这个要多少钱"反而等于
   提醒他可以收费。断言里用 MONEY_WORDS 硬拦费用类字样。
3. **人工编号**：序号 1.～8. 直接写进正文，不用 Word 自动编号 ——
   自动编号在 WPS 打开常被重排，对方回传后编号错位，等于毁掉「逐条回复」的对齐。
4. **中文字体走 eastAsia**：python-docx 只设 `font.name` 对中文无效，
   必须同时写 rPr/rFonts 的 ascii / hAnsi / eastAsia，否则 Word 与 WPS 各自回退成不同字体。
5. **不写邮箱地址**：`@atsglobalparts.com` 邮件服务尚未开通，写上去等于发出一封收不到的信。
6. **生成后回读断言**：编号齐全不重复、三部分标题存在、无费用类字样、无个人手机号/
   身份证/银行账号、无未开通邮箱地址、无装饰性零尾。断言失败非零退出，不产出半成品。

依赖：python-docx（本机 1.2.0 实测可用）
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

# ── 版式常量（要调版式改这里）─────────────────────────────────────────────
FONT = "微软雅黑"
BODY_PT = 10.5          # 正文字号
H1_PT = 15              # 主标题
H2_PT = 11.5            # 部分小标题
SMALL_PT = 9            # 抬头信息块 / 回复提示
LINE_SPACING = 1.35
MARGIN_CM = 2.2
GRAY = RGBColor(0x80, 0x80, 0x80)
LIGHT = RGBColor(0x99, 0x99, 0x99)

# ── 文案（唯一真源；改问题只改这里）──────────────────────────────────────
TITLE = "独立站 atsglobalparts.com"
SUBTITLE = "建站需求与效果确认单"

META = [
    ("致", "广州维谱噻特科技有限公司　CICI、程序猿 Jerry"),
    ("发件", "武汉艾特斯进出口贸易有限公司（ATS INTERNATIONAL TRADING）"),
    ("日期", "2026-10-30"),
    ("回复期限", "2026-11-02（周一）12:00 前"),
    ("回复方式", "在本文件每条「回复：」后直接作答，回传即可"),
]

INTRO = (
    "这份确认单只对齐两件事：网站做成什么样、我们怎么配合。"
    "逐条回复即可，不用另做方案。哪条暂时答不了，请注明「待确认」并给出能给答案的时间。"
)

# 每条问题：no = 序号；lines = [(文本, 缩进层级)]
SECTIONS = [
    (
        "一、网站做成什么样",
        [
            {
                "no": 1,
                "lines": [
                    ("首页第一层放车种，不是品牌。我方已定的三级结构如下：", 0),
                    ("第一层 车种：手动托盘车 / 电动托盘车 / 电动堆高车 / 前移式叉车 / 平衡重叉车", 1),
                    ("第二层 部位：Body 车身 / Wheel 轮系 / Handle 手柄", 1),
                    ("第三层 配件", 1),
                    ("验收判据：从首页点三下，能到一个具体配件页。", 1),
                ],
            },
            {
                "no": 2,
                "lines": [
                    ("上面这个三级结构要落到商品上，请确认三件事：", 0),
                    ("① 车种和部位，用产品分类还是产品属性；", 1),
                    ("② 一个配件同时适配多个车种时，挂多个分类还是只挂主分类，产品页网址用哪个；", 1),
                    ("③ 「适配机型」（如 Toyota 8FBE、合力 CPCD30）放属性还是标签，能不能做筛选。", 1),
                    ("这条最影响最终效果：定错了，900 多个配件录完要重挂一遍。", 1),
                ],
            },
            {
                "no": 3,
                "lines": [
                    ("产品详情页上要有哪些内容？我方要的是这几项：", 0),
                    ("主图多张、点击能放大；", 1),
                    ("规格参数表：载重 / 轮径 / 材质 / 适配车型；", 1),
                    ("价格与购买按钮（见第 4 条）；有图纸或规格书的放下载；", 1),
                    ("页面下方给「同车种其他配件」的推荐位。", 1),
                    ("验收判据：随便打开一个产品页，上面几项都在，手机上看不破版。", 1),
                ],
            },
            {
                "no": 4,
                "lines": [
                    ("商品有两种买法，要求并存：", 0),
                    ("小件配件（几十到两百美金）：直接加购、在线付款；", 1),
                    ("整机与大件：走「询价」（Request a Quote）——填表留联系方式，我方人工跟进。", 1),
                    ("验收判据：同一个商品只出现一个正确的按钮，不会两个都冒出来。", 1),
                ],
            },
            {
                "no": 5,
                "lines": [
                    ("五个必备页面：隐私政策 / 服务条款 / 退换货政策 / 物流与时效 / 联系我们。", 0),
                    ("页脚联系方式：官方邮箱 + WhatsApp，不放个人手机号。", 1),
                    ("语言：英文为主；是否要加第二语言，请给建议。", 1),
                    ("手机端：iPhone 与安卓真机各走一遍核心路径，不能破版。", 1),
                ],
            },
        ],
    ),
    (
        "二、怎么配合",
        [
            {
                "no": 6,
                "lines": [
                    ("我方理解的分工是这样，请确认对不对：", 0),
                    ("我方提需求 → 你们直接做第一版 → 我方看实物提修改 → 你们改 → 定稿上线。", 1),
                    ("请补充：每一轮大概几天、总工期多久、修改有没有轮次限制、多久同步一次进度。", 1),
                    ("我方建议第一版先给一页样品：3 个车种 × 3 个部位、挂 10 个商品，", 1),
                    ("按「首页点三下到配件页」这条验，通过了再铺开录数据。", 1),
                    ("另外请给我方一个接收正式文件的邮箱与日常收件人，以后的变动与验收结论走邮件，"
                     "不靠聊天记录。", 1),
                ],
            },
            {
                "no": 7,
                "lines": [
                    ("我方可以提供：车种与部位清单（见第 1 条）、商品数据用阿里国际站后台导出的"
                     "标准 Excel、产品图片、英文文案。", 0),
                    ("请告诉我方需要什么：Excel 要哪些列、图片什么尺寸、第一批要多少个 SKU、"
                     "按什么节奏给。", 1),
                ],
            },
        ],
    ),
    (
        "三、上线前后",
        [
            {
                "no": 8,
                "lines": [
                    ("主机：是哪家、后台登录地址、我方什么时候能拿到管理员账号"
                     "（我方要能自己改文案和图片）。", 0),
                    ("域名 atsglobalparts.com 已由我方在阿里云注册，解析也在我方账号，这项不用贵司处理。", 1),
                    ("上线前解析怎么指到主机，请给具体记录；后续我方会切到自己的 Cloudflare，"
                     "切换前需要你确认邮件记录（MX / SPF / DKIM）不受影响。", 1),
                ],
            },
        ],
    ),
]

CLOSING = (
    "以上回复到位后，我方按这个推进。有做不到或做不了的项，请直接说明，我们一起调整预期。"
)

OUT_DEFAULT = "20261030_广州维谱噻特科技有限公司_建站需求与效果确认单.docx"

# ── 断言用清单 ─────────────────────────────────────────────────────────
FORBIDDEN_SNIPPETS = [
    "@atsglobalparts.com",      # 未开通的邮箱域名（文档里只允许出现裸域名）
    "85.00",                    # 装饰性零尾
    "380.00",
    "465.00",
]

# 本单只谈「做成什么样」和「怎么配合」，不谈钱 ——
# 建站费一次性封顶且已付清，主动问价等于提醒对方可以加价（2026-10-30 录音定调）
MONEY_WORDS = ["费用", "单价", "计价", "另计", "收费", "加钱", "多少钱",
               "超出部分", "预算", "商务条款", "增项"]

# 隐私串用「规则」匹配，不把真实号码写进脚本 —— 脚本本身也是受控文件
SENSITIVE_PATTERNS = [
    (re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)"), "疑似个人手机号"),
    (re.compile(r"(?<!\d)\d{17}[\dXx](?!\d)"), "疑似身份证号"),
    (re.compile(r"(?<!\d)\d{13,19}(?!\d)"), "疑似银行卡号"),
]


# ── 排版辅助 ───────────────────────────────────────────────────────────
def set_run_font(run, *, size=BODY_PT, bold=False, color=None):
    """中英文字体一起设，避免 Word / WPS 各自回退。"""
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
    rfonts.set(qn("w:ascii"), FONT)
    rfonts.set(qn("w:hAnsi"), FONT)
    rfonts.set(qn("w:eastAsia"), FONT)


def add_bottom_border(paragraph, color="BFBFBF", size=6):
    """给段落加一条下边框 —— 当「回复」书写线用，比表格线更耐手机预览。"""
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), color)
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


def para(doc, text="", *, size=BODY_PT, bold=False, color=None,
         indent_cm=0.0, space_before=0, space_after=6, align=None, border=False):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing = LINE_SPACING
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    if indent_cm:
        pf.left_indent = Cm(indent_cm)
    if align is not None:
        p.alignment = align
    if text:
        set_run_font(p.add_run(text), size=size, bold=bold, color=color)
    if border:
        add_bottom_border(p)
    return p


def build(out_path: Path) -> Path:
    doc = Document()

    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    for attr in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
        setattr(section, attr, Cm(MARGIN_CM))

    # 默认样式兜底（未显式设字体的位置也不回退成宋体）
    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(BODY_PT)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)

    # 页脚：公司主体 + 日期
    footer_p = section.footer.paragraphs[0]
    footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(
        footer_p.add_run("武汉艾特斯进出口贸易有限公司（ATS INTERNATIONAL TRADING）　2026-10-30"),
        size=8,
        color=LIGHT,
    )

    # 标题
    para(doc, TITLE, size=H1_PT, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
         space_before=0, space_after=2)
    para(doc, SUBTITLE, size=H1_PT, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
         space_before=0, space_after=10)

    # 抬头信息块
    for label, value in META:
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.line_spacing = LINE_SPACING
        pf.space_before = Pt(0)
        pf.space_after = Pt(2)
        set_run_font(p.add_run(f"{label}："), size=SMALL_PT, bold=True)
        set_run_font(p.add_run(value), size=SMALL_PT)

    para(doc, INTRO, space_before=8, space_after=10, border=False)

    # 各部分 + 问题 + 回复空位
    for sec_title, items in SECTIONS:
        para(doc, sec_title, size=H2_PT, bold=True, space_before=10, space_after=6)
        for item in items:
            for idx, (text, level) in enumerate(item["lines"]):
                body = f"{item['no']}. {text}" if idx == 0 else text
                para(doc, body, indent_cm=0.0 if level == 0 else 0.75,
                     space_before=2 if idx == 0 else 0, space_after=3)
            # 回复空位
            reply = doc.add_paragraph()
            rpf = reply.paragraph_format
            rpf.line_spacing = LINE_SPACING
            rpf.space_before = Pt(0)
            rpf.space_after = Pt(10)
            rpf.left_indent = Cm(0.0)
            set_run_font(reply.add_run("回复："), size=SMALL_PT, color=GRAY)
            add_bottom_border(reply)

    para(doc, CLOSING, size=SMALL_PT, color=GRAY, space_before=8, space_after=0)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        doc.save(str(out_path))
    except PermissionError as exc:
        # 目标文件正被 Word / WPS 打开时会锁住，直接写会抛 PermissionError
        raise SystemExit(
            f"[失败] 无法写入：{out_path}\n"
            f"       原因：文件正被 Word / WPS 打开（{exc.strerror}）。\n"
            f"       处理：关闭该文档后重跑本脚本；已打开的版本不会被覆盖，也不会丢改动。"
        ) from exc
    return out_path


# ── 回读断言 ───────────────────────────────────────────────────────────
def verify(path: Path) -> list[str]:
    doc = Document(str(path))
    texts = [p.text for p in doc.paragraphs]
    blob = "\n".join(texts)
    problems: list[str] = []

    # 1) 编号 1..8 齐全，且每个编号只出现一次（作为条目开头）
    for n in range(1, 9):
        hits = [t for t in texts if t.startswith(f"{n}. ")]
        if len(hits) != 1:
            problems.append(f"编号 {n}. 出现 {len(hits)} 次（应为 1 次）")

    # 2) 三部分小标题齐全
    for sec_title, _ in SECTIONS:
        if sec_title not in texts:
            problems.append(f"缺少部分标题：{sec_title}")

    # 3) 回复空位数量 = 问题数量
    reply_count = sum(1 for t in texts if t.strip() == "回复：")
    expect = sum(len(items) for _, items in SECTIONS)
    if reply_count != expect:
        problems.append(f"回复空位 {reply_count} 个，应为 {expect} 个")

    # 4) 域名归属说明必须在（我方自购、不需代办）
    if "已由我方在阿里云注册" not in blob:
        problems.append("缺少域名由我方注册、不需对方代办的说明")

    # 5) 全文不得出现谈钱的字眼（建站费已封顶，主动问价等于提醒加价）
    for w in MONEY_WORDS:
        if w in blob:
            problems.append(f"出现费用类字样：{w}")

    # 6) 敏感串与未开通邮箱不得出现
    for bad in FORBIDDEN_SNIPPETS:
        if bad in blob:
            problems.append(f"出现禁止内容：{bad}")
    for pattern, label in SENSITIVE_PATTERNS:
        hit = pattern.search(blob)
        if hit:
            problems.append(f"出现{label}（{len(hit.group())} 位数字串）")

    # 7) 抬头五项齐全
    for label, _ in META:
        if f"{label}：" not in blob:
            problems.append(f"抬头缺少：{label}")

    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description="生成《建站需求与效果确认单》docx")
    ap.add_argument("--out", default=OUT_DEFAULT,
                    help=f"输出路径（默认写到项目根目录：{OUT_DEFAULT}）")
    args = ap.parse_args()

    out = Path(args.out)
    path = build(out)
    print(f"[1/2] 已生成：{path}  （{path.stat().st_size} 字节）")

    problems = verify(path)
    if problems:
        print("[2/2] 校验未通过：")
        for p in problems:
            print("   - " + p)
        return 1

    print("[2/2] 校验通过：8 条编号齐全不重复 / 三部分标题齐全 / 回复空位 8 个 / "
          "域名归属说明在位 / 全文无费用类字样 / 无敏感串 / 无未开通邮箱 / 无装饰性零尾")
    return 0


if __name__ == "__main__":
    sys.exit(main())
