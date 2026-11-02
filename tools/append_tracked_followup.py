#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""在对方回传的 Word 上以「修订痕迹」追加我方待补事项，并写入文档属性、保密标记与编辑保护。

用法
----
    python -X utf8 tools/append_tracked_followup.py
    python -X utf8 tools/append_tracked_followup.py --src 定稿/A.docx --out 定稿/B.docx
    python -X utf8 tools/append_tracked_followup.py --unprotect 定稿/B.docx   # 遇阻时解保护

口令从哪来
----------
**不写在脚本里、不入版本库。** 优先级：
    1) --password 参数
    2) 环境变量 DOCX_PROTECT_PWD
    3) 本地 `公司资料/文档口令.md`（该目录已被 .gitignore 排除，绝不入 git）
不给口令则跳过加密（仍生成文档），并在输出里明确提示「本次未加密」。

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
3. 文档属性写全：标题 / 主题 / 作者 / 最后修改者 / 类别 / 关键词 / 备注（含公司），
   docProps/app.xml 里的 Company 一并写入。
4. 页眉加保密标记，避免文件流出后无从追溯。
5. **编辑保护**：`w:documentProtection w:edit="trackedChanges"` + 口令。
   效果 = 对方打开后只能以「修订」方式写字，关不掉修订、也接受/拒绝不了我方痕迹；
   要解除必须输入口令。这是「只能编辑文字、不能抹掉我方编辑痕迹」的实现方式。
6. 生成后回读断言：对方原有修订痕迹数量不减、新增 ins 数对得上、四条标题齐全、
   保密字样在位、属性写入成功、保护已生效。任一不过则非零退出。

依赖：python-docx（本机 1.2.0）
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import os
import re
import struct
import sys
import zipfile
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
# 文件名沿用对方的同一前缀，让人一眼看出"就是同一份文件往下走"，
# 而不是我方另起一份新文档（换前缀会让对方怀疑来源不同）
OUT_DEFAULT = r"定稿/20261030_广州维谱噻特科技有限公司_建站需求与效果确认单_回传带修订痕迹_我方待补.docx"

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
        "① 分类还是属性；② 一配件多车种怎么挂、产品页网址用哪个；③ 适配机型放属性还是标签、能否筛选。",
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

    # 段落标记也标为插入：整段都属于"新增"，对方删这段时整段一起进删除修订
    p_pr = p._p.get_or_add_pPr()
    rpr = p_pr.find(qn("w:rPr"))
    if rpr is None:
        rpr = OxmlElement("w:rPr")
        p_pr.append(rpr)          # rPr 在 CT_PPr 里排在最后，追加即合规
    mark = OxmlElement("w:ins")
    mark.set(qn("w:id"), str(900000 + ins_id))
    mark.set(qn("w:author"), AUTHOR)
    mark.set(qn("w:date"), DATE_ISO)
    rpr.append(mark)
    return p


# ── 口令与编辑保护 ──────────────────────────────────────────────────────
SPIN = 100000
PWD_FILE = Path(r"d:\MyData\projects\02_独立站\公司资料\文档口令.md")


def resolve_password(cli_pwd: str | None) -> str | None:
    """优先级：命令行 > 环境变量 > 本地口令文件（公司资料/，不入 git）。"""
    if cli_pwd and cli_pwd.strip():
        return cli_pwd.strip()
    env = os.environ.get("DOCX_PROTECT_PWD")
    if env and env.strip():
        return env.strip()
    if PWD_FILE.exists():
        # 口令文件里可能写成 `- **口令**：xxx` 或 `口令：xxx`，中间允许隔少量修饰符
        m = re.search(r"口令[^：:\n]{0,8}[：:]\s*`?([A-Za-z0-9_@#\-\.]{6,})`?",
                      PWD_FILE.read_text(encoding="utf-8"))
        if m:
            return m.group(1)
    return None


def _hash_password(password: str, salt: bytes, spin: int = SPIN) -> bytes:
    """ECMA-376 / Word 文档保护口令校验值：SHA1(salt+pwd) 迭代 spin 次。"""
    h = hashlib.sha1(salt + password.encode("utf-16-le")).digest()
    for i in range(spin):
        h = hashlib.sha1(h + struct.pack("<I", i)).digest()
    return h


def _protection_element(password: str, spin: int = SPIN, mode: str = "tracked") -> str:
    """生成 settings 里的保护三件套。

    mode="tracked"  → 仅允许修订（Word 完整支持；**WPS 多数版本不认这一类型**）
    mode="readonly" → 只读 + 允许批注（WPS 与 Word 都认，对方只能在批注里写）
    """
    salt = os.urandom(16)
    digest = _hash_password(password, salt, spin)
    head = '<w:revisionView w:insDel="1" w:formatting="1" w:inkAnnotations="1" w:markup="1"/>'
    if mode == "readonly":
        head += ""  # 只读模式下不强制开修订
        edit = "readOnly"
    else:
        head += "<w:trackChanges/>"
        edit = "trackedChanges"
    return (
        head
        + f'<w:documentProtection w:edit="{edit}" w:enforcement="1" '
        'w:cryptProviderType="rsaFull" w:cryptAlgorithmClass="hash" '
        'w:cryptAlgorithmType="typeAny" w:cryptAlgorithmSid="4" '
        f'w:cryptSpinCount="{spin}" '
        f'w:hash="{base64.b64encode(digest).decode()}" '
        f'w:salt="{base64.b64encode(salt).decode()}"/>'
    )


def _rewrite_zip(path: Path, transform) -> None:
    """就地重写 zip 的指定条目，其余条目原样搬运。"""
    tmp = path.with_suffix(".tmp.docx")
    with zipfile.ZipFile(path) as zin, \
            zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            zout.writestr(item, transform(item.filename, zin.read(item.filename)))
    tmp.replace(path)


def protect_docx(path: Path, password: str, spin: int = SPIN, mode: str = "tracked") -> None:
    """加文档保护：tracked=仅允许修订；readonly=只读（可加批注）。"""
    elem = _protection_element(password, spin, mode)

    def tf(name: str, data: bytes) -> bytes:
        if name == "word/settings.xml":
            s = data.decode("utf-8")
            s = re.sub(r"<w:documentProtection[^>]*/>", "", s)
            return re.sub(r"(<w:settings[^>]*>)", lambda m: m.group(1) + elem,
                          s, count=1).encode("utf-8")
        if name == "docProps/app.xml":
            s = data.decode("utf-8")
            if "<Company>" in s:
                s = re.sub(r"<Company>.*?</Company>",
                           f"<Company>{COMPANY}</Company>", s, flags=re.S)
            return s.encode("utf-8")
        return data

    _rewrite_zip(path, tf)


def unprotect_docx(path: Path) -> None:
    """解除编辑保护（忘记口令或对方卡住时用）。"""
    def tf(name: str, data: bytes) -> bytes:
        if name == "word/settings.xml":
            return re.sub(r"<w:documentProtection[^>]*/>", "",
                          data.decode("utf-8")).encode("utf-8")
        return data

    _rewrite_zip(path, tf)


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

    # 2) 新增插入数：每段 2 个 w:ins（正文 run 一个 + 段落标记一个）
    #    段数 = 标题 1 + 每条 2 段 + 结尾 1
    expect_paras = 1 + len(APPEND_ITEMS) * 2 + 1
    expect_new = expect_paras * 2
    if new_ins - base_ins != expect_new:
        problems.append(f"新增插入标记 {new_ins - base_ins} 个，应为 {expect_new} 个"
                        f"（{expect_paras} 段 × 2）")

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

    # 5b) 我方追加的文字里禁用全角空格 U+3000（Word 可能显示成「□」空框）。
    #     只查我方新增的常量，不去动对方回传的原始正文。
    for s in [APPEND_TITLE, CLOSING] + [x for pair in APPEND_ITEMS for x in pair]:
        if "\u3000" in s:
            problems.append(f"我方文字里出现全角空格：{s[:20]}…")

    # 6) 编辑保护与公司属性
    st = z.read("word/settings.xml").decode("utf-8")
    if 'w:edit="trackedChanges"' not in st and 'w:edit="readOnly"' not in st:
        problems.append("编辑保护未生效：settings.xml 里没有 documentProtection 的已知类型")
    if 'w:enforcement="1"' not in st:
        problems.append("编辑保护未强制：w:enforcement 不为 1")
    if 'w:revisionView' not in st or 'w:markup="1"' not in st:
        problems.append("未设 revisionView markup=1：打开可能不显示修订标记")
    if 'w:edit="trackedChanges"' in st and "<w:trackChanges/>" not in st:
        problems.append("trackedChanges 模式却没开 trackChanges：对方改字不会留痕")
    # 每个追加段落的段落标记都应是插入
    mark_ins = len(re.findall(r"<w:pPr>(?:(?!</w:pPr>).)*?<w:ins [^>]*/>", raw, re.S))
    if mark_ins < len(APPEND_ITEMS) * 2 + 2:
        problems.append(f"段落标记插入标记偏少：{mark_ins} 处")
    app = z.read("docProps/app.xml").decode("utf-8") if "docProps/app.xml" in z.namelist() else ""
    if "武汉艾特斯" not in app:
        problems.append("docProps/app.xml 缺少公司属性")

    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description="在对方回传件上以修订痕迹追加我方待补事项")
    ap.add_argument("--src", default=SRC_DEFAULT)
    ap.add_argument("--out", default=OUT_DEFAULT)
    ap.add_argument("--password", default=None, help="文档保护口令；不传则读环境变量或公司资料/文档口令.md")
    ap.add_argument("--protect-mode", choices=["tracked", "readonly"], default="tracked",
                    help="tracked=仅允许修订（Word 用）；readonly=只读可批注（WPS 兼容，推荐对外发这版）")
    ap.add_argument("--unprotect", default=None, metavar="DOCX", help="解除指定 docx 的编辑保护")
    args = ap.parse_args()

    # 解保护分支
    if args.unprotect:
        target = Path(args.unprotect)
        if not target.exists():
            raise SystemExit(f"[失败] 找不到文件：{target}")
        unprotect_docx(target)
        print(f"[完成] 已解除编辑保护：{target}")
        return 0

    src, out = Path(args.src), Path(args.out)
    if not src.exists():
        raise SystemExit(f"[失败] 找不到源文件：{src}")

    path = build(src, out)
    print(f"[1/2] 已生成：{path}（{path.stat().st_size} 字节）")

    pwd = resolve_password(args.password)
    if pwd:
        protect_docx(path, pwd, mode=args.protect_mode)
        label = "仅允许修订" if args.protect_mode == "tracked" else "只读（可加批注）"
        print(f"       已加编辑保护（{label}，口令长度 {len(pwd)}）")
    else:
        print("       [提示] 未取到口令，本次未加密；口令应存于 公司资料/文档口令.md（不入 git）")

    problems = verify(src, path)
    if problems:
        print("[2/2] 校验未通过：")
        for p in problems:
            print("   - " + p)
        return 1

    print("[2/2] 校验通过：原有修订痕迹未减 / 新增 10 段修订 / 四条标题齐全 / "
          "页眉保密标记在位 / 文档属性与公司属性已写 / 仅允许修订的保护已生效 / 无费用类字样")
    return 0


if __name__ == "__main__":
    sys.exit(main())
