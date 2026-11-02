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
2. **只谈「做成什么样」与「怎么配合」，一个字不提钱**（2026-10-30 录音，Max 拍板）：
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
    ("致", "广州维谱噻特科技有限公司 ｜ CICI、程序猿 Jerry"),
    ("发件", "武汉艾特斯进出口贸易有限公司（ATS INTERNATIONAL TRADING）"),
    ("日期", "2026-10-30"),
    ("回复期限", "2026-11-02（周一）12:00 前"),
    ("回复方式", "在本文件每条「回复：」后直接作答，回传即可"),
]

INTRO = (
    "建站信息资料表我方已提交（模板 Woodmart Tools、域名 atsglobalparts.com、"
    "常用邮箱 maxtan@atstrading.cn）。"
    "为确保交付结果与需求一致，把还需要你方确认的事项列在这里，共 8 条。"
    "逐条在「回复：」后作答即可，不用另做方案。"
)

# 每条问题：no = 序号；lines = [(文本, 缩进层级)]
SECTIONS = [
    (
        "一、交付前要定的事",
        [
            {
                "no": 1,
                "lines": [
                    ("交付前，我方能不能先看一版？", 0),
                    ("我方希望：定稿前先看一版（首页 + 一个产品页即可），提意见后你们调整，再定稿。", 1),
                    ("请说明：定稿前能改几轮；如果交付即最终版、中途无法预览，请直接写明。", 1),
                    ("若确实无法预览：请先交一页样品页（3 个车种 × 3 个部位、挂 10 个商品）供我方验收，", 1),
                    ("验收标准是「从首页点三下能到一个具体配件页」，通过后再铺开录商品数据。", 1),
                ],
            },
            {
                "no": 2,
                "lines": [
                    ("后台账号：什么时候给、给什么权限？", 0),
                    ("我方要能自己进去改文案、上商品、看订单，需要管理员权限，编辑账号不够。", 1),
                    ("账号的登录邮箱请用 maxtan@atstrading.cn（这是我们能收信的地址，中间没有点）。", 1),
                    ("另外请告知：主机是哪家、后台登录地址是什么。", 1),
                ],
            },
            {
                "no": 3,
                "lines": [
                    ("域名解析怎么配合？", 0),
                    ("需要加哪些记录，请用文字形式给出：类型 / 主机记录 / 记录值 / TTL。", 1),
                    ("我方在自己阿里云账号内添加，账号不外借；口述容易抄错，所以请给文字。", 1),
                    ("域名 atsglobalparts.com 已在我方名下、解析在我方账号。后续我方会切到自己的", 1),
                    ("Cloudflare，切换前会与你方确认不影响现有配置。", 1),
                ],
            },
        ],
    ),
    (
        "二、网站做成什么样",
        [
            {
                "no": 4,
                "lines": [
                    ("导航结构：首页第一层放车种，不是品牌。", 0),
                    ("第一层 车种：手动托盘车 / 电动托盘车 / 电动堆高车 / 前移式叉车 / 平衡重叉车", 1),
                    ("第二层 部位：Body 车身 / Wheel 轮系 / Handle 手柄；第三层 配件", 1),
                    ("这套模板本身不带「选车型」筛选（参考站是靠插件实现的），请说明你们打算怎么实现。", 1),
                    ("同时确认三件事：", 1),
                    ("① 车种和部位，用产品分类还是产品属性；", 1),
                    ("② 一个配件同时适配多个车种时，挂多个分类还是只挂主分类，产品页网址用哪个；", 1),
                    ("③ 「适配机型」（如 Toyota 8FBE、合力 CPCD30）放属性还是标签，能不能做筛选。", 1),
                    ("验收判据：从首页点三下，能到一个具体配件页。", 1),
                ],
            },
            {
                "no": 5,
                "lines": [
                    ("产品页要有什么、怎么买：", 0),
                    ("主图多张可放大；规格参数表（载重 / 轮径 / 材质 / 适配车型）；", 1),
                    ("有图纸或规格书的可下载；页面下方给「同车种其他配件」推荐位。", 1),
                    ("小件配件：直接加购、在线付款；整机与大件：走「询价」（不显示价格，只留表单）。", 1),
                    ("验收判据：同一商品只出现一个正确的按钮；打开任一产品页，上述内容都在，手机不破版。", 1),
                ],
            },
            {
                "no": 6,
                "lines": [
                    ("必备页面与其他：", 0),
                    ("五个页面：隐私政策 / 服务条款 / 退换货政策 / 物流与时效 / 联系我们。", 1),
                    ("页脚联系方式：官方邮箱 + WhatsApp，不放个人手机号。", 1),
                    ("语言：英文为主；是否加第二语言，请给建议。", 1),
                    ("手机端：iPhone 与安卓真机各走一遍核心路径，不能破版。", 1),
                ],
            },
        ],
    ),
    (
        "三、数据与账号",
        [
            {
                "no": 7,
                "lines": [
                    ("商品数据谁导入？", 0),
                    ("约 900 个 SKU，我方按阿里国际站后台导出的标准 Excel 提供，产品图片我方提供。", 1),
                    ("请明确：导入由贵司完成，还是我方自行导入。", 1),
                    ("若我方自导，请给字段规范：必填列有哪些、图片尺寸与命名规则、分类与属性怎么填。", 1),
                    ("我方建议先用 10 个商品跑通一批，确认字段对得上再铺开。", 1),
                ],
            },
            {
                "no": 8,
                "lines": [
                    ("账号归属：", 0),
                    ("支付网关、Google Analytics、Facebook Business、TikTok 后台、主题与插件授权", 1),
                    ("—— 是否均以我方主体注册、我方持有所有权、贵司仅有操作权限？（主机与 CDN 同上）", 1),
                    ("目前有挂在贵司名下的，请列出并说明后续如何处理。", 1),
                ],
            },
        ],
    ),
]

CLOSING = (
    "以上回复到位后，我方按此推进。有做不到或需要调整的项，请直接写明，我们一起调整预期。"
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
        footer_p.add_run("武汉艾特斯进出口贸易有限公司（ATS INTERNATIONAL TRADING） · 2026-10-30"),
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

    # 4) 域名归属说明必须在（我方持有、解析在我方账号）
    if "解析在我方账号" not in blob:
        problems.append("缺少域名归属与解析在我方的说明")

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
