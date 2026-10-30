#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""生成《致乙方 · 独立站服务范围与接入确认清单》docx（供 CICI / Jerry 逐条作答后回传）。

用法
----
    python -X utf8 tools/make_vendor_scope_docx.py
    python -X utf8 tools/make_vendor_scope_docx.py --out 20261030_致乙方_服务范围与接入确认清单.docx

设计约定
--------
1. **docx 不手改**：文案全部在下面的 SECTIONS 里，改字只改这里再重跑脚本。
   手改 docx 会产生第二套口径，且二进制无法 diff。
2. **人工编号**：序号 1.～9. 直接写进正文，不用 Word 自动编号 ——
   自动编号在 WPS 打开常被重排，对方回传后编号错位，等于毁掉「逐条回复」的对齐。
3. **中文字体走 eastAsia**：python-docx 只设 `font.name` 对中文无效，
   必须同时写 rPr/rFonts 的 ascii / hAnsi / eastAsia，否则 Word 与 WPS 各自回退成不同字体。
4. **不写邮箱地址**：`@atsglobalparts.com` 邮件服务尚未开通，写上去等于发出一封收不到的信。
   正式邮箱启用后，改 SECTIONS 里第 9 条与文末说明，重跑本脚本。
5. **生成后回读断言**：编号齐全不重复、六部分标题存在、无个人手机号/身份证/银行账号、
   无未开通邮箱地址、无装饰性零尾。断言失败非零退出，不产出半成品。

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
SUBTITLE = "服务范围与接入确认清单"

META = [
    ("致", "广州维谱噻特科技有限公司　CICI、程序猿 Jerry"),
    ("发件", "武汉艾特斯进出口贸易有限公司（ATS INTERNATIONAL TRADING）"),
    ("日期", "2026-10-30"),
    ("回复期限", "2026-11-02（周一）12:00 前"),
    ("回复方式", "在本文件每条「回复：」后直接作答，回传即可"),
]

INTRO = (
    "为免开工后反复对齐，需要贵司书面确认的事项一次列在这里，共 9 条。"
    "逐条回复即可，不用另做文件。哪条暂时答不了，请注明「待确认」并给出能给答案的时间。"
)

# 每条问题：no = 序号；lines = [(文本, 缩进层级)]
SECTIONS = [
    (
        "一、交付范围",
        [
            {
                "no": 1,
                "lines": [
                    ("建站费包含的交付物有哪些？", 0),
                    ("一共做几个页面 —— 首页 / 分类页 / 产品详情页 / 关于我们 / 联系我们 / 政策页，各算几个；", 1),
                    ("页面超出部分怎么计费；", 1),
                    ("商品录入包含多少个 SKU（单个商品条目），超出部分单价多少；", 1),
                    ("是否包含多语言、SEO 基础、社媒 Pixel 挂载、上线后维护及维护期限。", 1),
                ],
            },
            {
                "no": 2,
                "lines": [
                    ("请明确「不含、需另计费」的项目和单价，至少包括：", 0),
                    ("首页按「车种 → 部位」重排；产品页规格参数表；询价/报价按钮（RFQ）；", 1),
                    ("车型筛选插件（如 ymm-search）；模板与插件的授权及年费。", 1),
                ],
            },
            {
                "no": 3,
                "lines": [
                    ("账号归属：主机、CDN、支付网关、Google Analytics、Facebook Business、"
                     "TikTok 后台、主题与插件授权 —— 是否全部以我方主体注册、我方持有所有权、"
                     "贵司仅有操作权限？目前有挂在贵司名下的，请列出并给出过户时间点。", 0),
                    ("补充说明：域名 atsglobalparts.com 已由我方在阿里云注册（公司主体），"
                     "域名及其首年费用、后续续费均由我方自行承担，不在贵司建站费内，DNS 也在我方账号，"
                     "不需贵司代办 —— 请在服务清单里把域名与域名费用明确列为「不含」项。", 1),
                ],
            },
        ],
    ),
    (
        "二、主机与接入",
        [
            {
                "no": 4,
                "lines": [
                    ("主机情况：是哪家、后台登录地址、主机 IP 是多少、账号登记在谁名下、"
                     "我方什么时候能拿到后台？", 0),
                    ("补充说明：后续我方会把 DNS 切到自己的 Cloudflare，切换前需要你确认"
                     "邮件相关记录（MX / SPF / DKIM 三项域名解析记录）不受影响。", 1),
                ],
            },
        ],
    ),
    (
        "三、商品数据",
        [
            {
                "no": 5,
                "lines": [
                    ("信息架构我方已定：第一层车种（手动托盘车 / 电动托盘车 / 电动堆高车 / "
                     "前移式叉车 / 平衡重叉车），第二层部位（Body 车身 / Wheel 轮系 / Handle 手柄），"
                     "第三层配件。请确认三件事：", 0),
                    ("① 车种和部位，用产品分类还是产品属性；", 1),
                    ("② 一个配件同时适配多个车种时，挂多个分类还是只挂主分类，详情页 URL 用哪个；", 1),
                    ("③ 「适配机型」（如 Toyota 8FBE、合力 CPCD30）放属性还是标签，能不能做筛选。", 1),
                ],
            },
            {
                "no": 6,
                "lines": [
                    ("商品数据我方可提供阿里国际站后台导出的标准 Excel + 已处理好的图片。", 0),
                    ("请按「基于我方标准表导入」报价，不是按每条手工录入报价；", 1),
                    ("并说明一个 SKU 的定义：含几张图、含不含详情文案改写。", 1),
                ],
            },
        ],
    ),
    (
        "四、样品页",
        [
            {
                "no": 7,
                "lines": [
                    ("能否先出一页 demo：3 个车种 × 3 个部位，挂 10 个商品。", 0),
                    ("我方按一条标准验收：从首页点三下，能到一个具体配件页。", 1),
                ],
            },
        ],
    ),
    (
        "五、模板",
        [
            {
                "no": 8,
                "lines": [
                    ("Max 已定 Woodmart。参考站 chenkenauto 的「选车型」是靠 ymm-search 插件实现的，"
                     "Woodmart 上要做出同样效果，你们计划用哪个插件、是否兼容、费用谁承担？", 0),
                    ("如果做不到，请现在说明，我们调整预期。", 1),
                ],
            },
        ],
    ),
    (
        "六、书面往来",
        [
            {
                "no": 9,
                "lines": [
                    ("请提供贵司接收正式文件与报价的邮箱、日常收件人、以及休假时的备份收件人。", 0),
                    ("今后范围变更、增项报价、验收结论，以该邮箱往来为准。", 1),
                    ("我方过渡期收件地址：maxtan@atstrading.cn；新域名邮箱开通后统一切换，"
                     "届时另行通知。", 1),
                ],
            },
        ],
    ),
]

CLOSING = (
    "以上 9 条回复到位后，我方即按此范围开工；未书面确认的部分，我方不视为已包含在现有费用内。"
)

OUT_DEFAULT = "20261030_广州维谱噻特科技有限公司_服务范围与接入确认清单.docx"

# ── 断言用清单 ─────────────────────────────────────────────────────────
FORBIDDEN_SNIPPETS = [
    "@atsglobalparts.com",      # 未开通的邮箱域名（文档里只允许出现裸域名）
    "85.00",                    # 装饰性零尾
    "380.00",
    "465.00",
]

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

    # 1) 编号 1..9 齐全，且每个编号只出现一次（作为条目开头）
    for n in range(1, 10):
        hits = [t for t in texts if t.startswith(f"{n}. ")]
        if len(hits) != 1:
            problems.append(f"编号 {n}. 出现 {len(hits)} 次（应为 1 次）")

    # 2) 六部分小标题齐全
    for sec_title, _ in SECTIONS:
        if sec_title not in texts:
            problems.append(f"缺少部分标题：{sec_title}")

    # 3) 回复空位数量 = 问题数量
    reply_count = sum(1 for t in texts if t.strip() == "回复：")
    expect = sum(len(items) for _, items in SECTIONS)
    if reply_count != expect:
        problems.append(f"回复空位 {reply_count} 个，应为 {expect} 个")

    # 4) 域名「不含项」边界句必须在
    if "「不含」项" not in blob:
        problems.append("缺少域名费用「不含项」边界句")

    # 5) 敏感串与未开通邮箱不得出现
    for bad in FORBIDDEN_SNIPPETS:
        if bad in blob:
            problems.append(f"出现禁止内容：{bad}")
    for pattern, label in SENSITIVE_PATTERNS:
        hit = pattern.search(blob)
        if hit:
            problems.append(f"出现{label}（{len(hit.group())} 位数字串）")

    # 6) 抬头五项齐全
    for label, _ in META:
        if f"{label}：" not in blob:
            problems.append(f"抬头缺少：{label}")

    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description="生成《致乙方·服务范围与接入确认清单》docx")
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

    print("[2/2] 校验通过：9 条编号齐全不重复 / 六部分标题齐全 / "
          "回复空位 9 个 / 域名不含项句在位 / 无敏感串 / 无未开通邮箱 / 无装饰性零尾")
    return 0


if __name__ == "__main__":
    sys.exit(main())
