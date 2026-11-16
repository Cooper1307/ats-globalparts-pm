#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""docx 加固工具：加文档保护 + 写文件元数据 + 出指纹（可复用于任何 docx）。

用法
----
    # 加保护（默认"仅允许修订"，Word 用）+ 写本项目标准元数据
    python -X utf8 tools/docx_harden.py 输入.docx --out 输出.docx

    # 只读版（WPS 更可能识别；整篇只能加批注）
    python -X utf8 tools/docx_harden.py 输入.docx --out 输出.docx --mode readonly

    # 待填件：只读为主，只放开指定章节（问卷 / 确认单用这个）
    python -X utf8 tools/docx_harden.py 输入.docx --out 输出.docx --mode readonly \
        --editable-after "三、功能逐项确认" --editable-before "五、时间"

    # 只写元数据、不加保护
    python -X utf8 tools/docx_harden.py 输入.docx --no-protect

    # 解除保护
    python -X utf8 tools/docx_harden.py 输入.docx --unprotect

    # 只想看现状与指纹
    python -X utf8 tools/docx_harden.py 输入.docx --show

设计要点
--------
1. **只改 zip 里的两个部件，不重写正文**：`word/settings.xml`（保护）与
   `docProps/core.xml`、`docProps/app.xml`（元数据）。其余条目按字节原样搬运，
   所以修订痕迹（w:ins / w:del）不会被动到。
2. **口令不落盘**：取 `--password` → 环境变量 `DOCX_PROTECT_PWD` → `公司资料/文档口令.md`。
   脚本里不写真实口令，本文也是受控文件。
3. **三种保护档位**（这是踩过的坑）：
   - `tracked` = `w:edit="trackedChanges"`：Word 认，**WPS 多数版本不认**；
   - `readonly` = `w:edit="readOnly"`：WPS 与 Word 都认，但整篇不能改正文，只能用批注回；
   - `readonly` + `--editable-after/--editable-before`：只读为主，`w:permStart` / `w:permEnd`
     圈出的章节可以填。**问卷类文件必须用这一档**——整篇只读会把「回复：」空行一起锁死。
   两种模式都同时带 `<w:trackChanges/>`，例外区里打的字会被记成 `w:ins`。
   > 文档保护本质是编辑器自觉遵守的约定，**软锁挡不住所有软件**；真正的兜底是
   > `tools/verify_returned_docx.py`（回传核验）。
4. **例外区只插两个空标记节点，不动任何 run**，所以 `w:ins` / `w:del` 修订痕迹不受影响；
   也不做 XML 解析重排（python-docx 读不到 `w:ins` 里的 run，重排会丢痕迹）。
4. **每次加固都打印 SHA256**：作为"我方发出的那一份"的指纹，将来可比对回传件是否同源。

依赖：标准库即可（无需 python-docx）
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

# ── 本项目默认口径（换项目改这里）────────────────────────────────────────
AUTHOR = "Cooper Chen 陈露"
COMPANY = "武汉艾特斯进出口贸易有限公司 · ATS INTERNATIONAL TRADING"
CONFIDENTIAL = "内部文件 · 含商业信息 · 未经书面同意不得外传"
DEFAULT_TITLE = "建站需求与效果确认单 · 回传待补四项"
DEFAULT_SUBJECT = "独立站 atsglobalparts.com · 乙方回传件的我方追加问题"
DEFAULT_CATEGORY = "内部文件-不可外传"

SPIN = 100000
PWD_FILE = Path(__file__).resolve().parent.parent.parent / "公司资料" / "文档口令.md"


# ── 口令 ────────────────────────────────────────────────────────────────
def resolve_password(cli_pwd: str | None) -> str | None:
    if cli_pwd and cli_pwd.strip():
        return cli_pwd.strip()
    env = os.environ.get("DOCX_PROTECT_PWD")
    if env and env.strip():
        return env.strip()
    if PWD_FILE.exists():
        m = re.search(r"口令[^：:\n]{0,8}[：:]\s*`?([A-Za-z0-9_@#\-\.]{6,})`?",
                      PWD_FILE.read_text(encoding="utf-8"))
        if m:
            return m.group(1)
    return None


def _hash_password(password: str, salt: bytes, spin: int = SPIN) -> bytes:
    """ECMA-376 口令校验值：SHA1(salt+pwd_utf16le) 迭代 spin 次。"""
    h = hashlib.sha1(salt + password.encode("utf-16-le")).digest()
    for i in range(spin):
        h = hashlib.sha1(h + struct.pack("<I", i)).digest()
    return h


def _protection_element(password: str, mode: str = "tracked", spin: int = SPIN) -> str:
    salt = os.urandom(16)
    digest = _hash_password(password, salt, spin)
    head = '<w:revisionView w:insDel="1" w:formatting="1" w:inkAnnotations="1" w:markup="1"/>'
    # 两种模式都带上 <w:trackChanges/>：让对方一打开就处于修订状态。
    # readOnly 模式下正文本不可改，只有在 permStart 圈出的例外区里能打字，
    # 而这些例外区里的改动也会因这个开关被记成 w:ins，回传后一眼可见。
    head += "<w:trackChanges/>"
    edit = "readOnly" if mode == "readonly" else "trackedChanges"
    return (
        head
        + f'<w:documentProtection w:edit="{edit}" w:enforcement="1" '
        'w:cryptProviderType="rsaFull" w:cryptAlgorithmClass="hash" '
        'w:cryptAlgorithmType="typeAny" w:cryptAlgorithmSid="4" '
        f'w:cryptSpinCount="{spin}" '
        f'w:hash="{base64.b64encode(digest).decode()}" '
        f'w:salt="{base64.b64encode(salt).decode()}"/>'
    )


# ── zip 就地改写 ────────────────────────────────────────────────────────
def rewrite_zip(path: Path, transform) -> None:
    """就地重写 zip 的指定条目，其余条目按字节原样搬运。"""
    tmp = path.with_suffix(".tmp.docx")
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            zout.writestr(item, transform(item.filename, zin.read(item.filename)))
    tmp.replace(path)


REGION_ID = 100001


def _insert_editable_region(data: bytes, after_text: str, before_text: str,
                            region_id: int = REGION_ID) -> bytes:
    """在 document.xml 里圈出一段可编辑区（w:permStart / w:permEnd）。

    应用场景：整篇 readOnly 会让对方连「回复：」这类空行都写不进去，只能加批注。
    本函数把「需要对方作答」的章节圈成例外区，其余章节保持不可编辑。

    只插入两个空标记节点，**不动任何 run**，所以 w:ins / w:del 修订痕迹不受影响；
    也不做 XML 解析重排，避免 python-docx 把修订内容读丢。

    区域范围 = after_text 所在段落的**结束标签之后** → before_text 所在段落的**起始标签之前**。
    两个锚点必须是文档里唯一的短句（用章节标题最稳）。
    """
    s = data.decode("utf-8")
    s = re.sub(r"<w:permStart[^>]*/?>", "", s)
    s = re.sub(r"<w:permEnd[^>]*/?>", "", s)

    i = s.find(after_text)
    k = s.find(before_text)
    if i < 0:
        raise ValueError(f"可编辑区起点锚点未找到：{after_text!r}")
    if k < 0:
        raise ValueError(f"可编辑区终点锚点未找到：{before_text!r}")

    j = s.find("</w:p>", i)
    if j < 0:
        raise ValueError("起点锚点所在段落没有闭合标签")
    start_at = j + len("</w:p>")

    # 注意 <w:pPr> 也以 "<w:p" 开头，必须用 "<w:p " / "<w:p>" 限定
    starts = [m.start() for m in re.finditer(r"<w:p[ >]", s[:k])]
    if not starts:
        raise ValueError("终点锚点所在段落没有起始标签")
    end_at = starts[-1]

    if start_at > end_at:
        raise ValueError("可编辑区起止顺序颠倒，请检查两个锚点")

    s = s[:end_at] + f'<w:permEnd w:id="{region_id}"/>' + s[end_at:]
    s = s[:start_at] + f'<w:permStart w:id="{region_id}" w:edGrp="everyone"/>' + s[start_at:]
    return s.encode("utf-8")


def protect_docx(path: Path, password: str, mode: str = "tracked", spin: int = SPIN,
                 editable: tuple[str, str] | None = None) -> str:
    elem = _protection_element(password, mode, spin)

    def tf(name: str, data: bytes) -> bytes:
        if editable and name == "word/document.xml":
            return _insert_editable_region(data, *editable)
        if name == "word/settings.xml":
            s = data.decode("utf-8")
            s = re.sub(r"<w:documentProtection[^>]*/>", "", s)
            s = re.sub(r"<w:revisionView[^>]*/>", "", s)
            s = re.sub(r"<w:trackChanges/>", "", s)
            # 必须在 CT_Settings 的规定位置：revisionView/trackChanges/documentProtection
            # 排在 defaultTabStop、compat、rsids 等元素之前。插错位置 Word 可能整段忽略。
            anchors = ["<w:defaultTabStop", "<w:compat", "<w:rsids", "<w:themeFontLang",
                       "<w:clrSchemeMapping", "<w:decimalSymbol", "<w:listSeparator",
                       "<w:docVars", "<w:mathPr", "<w:themeFontLang"]
            hits = [s.find(a) for a in anchors if s.find(a) != -1]
            if hits:
                idx = min(hits)
                s = s[:idx] + elem + s[idx:]
            else:
                s = re.sub(r"(<w:settings[^>]*>)", lambda m: m.group(1) + elem,
                           s, count=1)
            return s.encode("utf-8")
        return data

    rewrite_zip(path, tf)
    return mode


def unprotect_docx(path: Path) -> None:
    def tf(name: str, data: bytes) -> bytes:
        if name == "word/settings.xml":
            s = data.decode("utf-8")
            s = re.sub(r"<w:documentProtection[^>]*/>", "", s)
            s = re.sub(r"<w:trackChanges/>", "", s)
            return s.encode("utf-8")
        return data

    rewrite_zip(path, tf)


def _esc(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def set_metadata(path: Path, *, title: str | None = DEFAULT_TITLE,
                 subject: str | None = DEFAULT_SUBJECT,
                 author: str = AUTHOR, category: str | None = DEFAULT_CATEGORY,
                 keywords: str = CONFIDENTIAL, comments: str | None = None,
                 company: str = COMPANY) -> dict:
    """写 core.xml 与 app.xml。created/modified 沿用原值，没有就取当前时间。"""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    seen: dict = {}

    def tf_core(name: str, data: bytes) -> bytes:
        if name != "docProps/core.xml":
            return data
        s = data.decode("utf-8")
        created = re.search(r"<dcterms:created[^>]*>([^<]*)<", s)
        created_v = created.group(1) if created else now
        rev = re.search(r"<cp:revision>(\d+)<", s)
        rev_v = str(int(rev.group(1)) + 1) if rev else "1"
        parts = [
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<cp:coreProperties'
            ' xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"'
            ' xmlns:dc="http://purl.org/dc/elements/1.1/"'
            ' xmlns:dcterms="http://purl.org/dc/terms/"'
            ' xmlns:dcmitype="http://purl.org/dc/dcmitype/"'
            ' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">',
        ]
        if title:
            parts.append(f"<dc:title>{_esc(title)}</dc:title>")
        if subject:
            parts.append(f"<dc:subject>{_esc(subject)}</dc:subject>")
        parts.append(f"<dc:creator>{_esc(author)}</dc:creator>")
        parts.append(f"<cp:keywords>{_esc(keywords)}</cp:keywords>")
        parts.append(f"<dc:description>{_esc(comments or f'{company} ｜ {CONFIDENTIAL}')}</dc:description>")
        parts.append(f"<cp:lastModifiedBy>{_esc(author)}</cp:lastModifiedBy>")
        parts.append(f"<cp:revision>{rev_v}</cp:revision>")
        parts.append(f'<dcterms:created xsi:type="dcterms:W3CDTF">{created_v}</dcterms:created>')
        parts.append(f'<dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified>')
        if category:
            parts.append(f"<cp:category>{_esc(category)}</cp:category>")
        parts.append("</cp:coreProperties>")
        seen["core"] = True
        return "".join(parts).encode("utf-8")

    def tf_app(name: str, data: bytes) -> bytes:
        if name != "docProps/app.xml":
            return data
        s = data.decode("utf-8")
        if "<Company>" in s:
            s = re.sub(r"<Company>.*?</Company>", f"<Company>{_esc(company)}</Company>", s, flags=re.S)
        else:
            s = s.replace("</Properties>", f"<Company>{_esc(company)}</Company></Properties>")
        seen["app"] = True
        return s.encode("utf-8")

    rewrite_zip(path, lambda n, d: tf_app(n, tf_core(n, d)))
    return seen


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def inspect(path: Path) -> str:
    with zipfile.ZipFile(path) as z:
        st = z.read("word/settings.xml").decode("utf-8")
        core = z.read("docProps/core.xml").decode("utf-8") if "docProps/core.xml" in z.namelist() else ""
        app = z.read("docProps/app.xml").decode("utf-8") if "docProps/app.xml" in z.namelist() else ""
        body = z.read("word/document.xml").decode("utf-8") if "word/document.xml" in z.namelist() else ""
    prot = re.search(r'<w:documentProtection [^>]*w:edit="([^"]+)"[^>]*w:enforcement="([^"]*)"', st)
    mode = f'{prot.group(1)}（enforcement={prot.group(2)}）' if prot else "无保护"
    n_start = len(re.findall(r"<w:permStart[^>]*/?>", body))
    n_end = len(re.findall(r"<w:permEnd[^>]*/?>", body))
    if n_start or n_end:
        region = f"例外区 {n_start} 处（起始/结束标记 {n_start}/{n_end}）"
    else:
        region = "无例外区（整篇受限）"
    def pick(xml, tag):
        m = re.search(rf"<{tag}[^>]*>([^<]*)</{tag}>", xml)
        return m.group(1) if m else ""
    return (
        f"保护：{mode}\n"
        f"编辑范围：{region}\n"
        f"标题：{pick(core, 'dc:title')}\n"
        f"作者：{pick(core, 'dc:creator')}\n"
        f"类别：{pick(core, 'cp:category')}\n"
        f"公司：{pick(app, 'Company')}\n"
        f"SHA256：{sha256_of(path)}"
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="docx 加固：保护 + 元数据 + 指纹")
    ap.add_argument("src", help="输入 docx")
    ap.add_argument("--out", default=None, help="输出路径（默认在原文件上就地修改）")
    ap.add_argument("--mode", choices=["tracked", "readonly"], default="tracked")
    ap.add_argument("--password", default=None)
    ap.add_argument("--unprotect", action="store_true", help="解除保护")
    ap.add_argument("--no-protect", action="store_true", help="只写元数据，不加保护")
    ap.add_argument("--no-meta", action="store_true", help="只加保护，不写元数据")
    ap.add_argument("--show", action="store_true", help="只显示现状与指纹")
    ap.add_argument("--title", default=DEFAULT_TITLE)
    ap.add_argument("--subject", default=DEFAULT_SUBJECT)
    ap.add_argument("--author", default=AUTHOR)
    ap.add_argument("--category", default=DEFAULT_CATEGORY)
    ap.add_argument("--keywords", default=CONFIDENTIAL)
    ap.add_argument("--comments", default=None)
    ap.add_argument("--company", default=COMPANY)
    ap.add_argument("--editable-after", default=None,
                    help="可编辑区起点锚点（该段之后可编辑，通常是需对方作答章节的标题）")
    ap.add_argument("--editable-before", default=None,
                    help="可编辑区终点锚点（该段之前可编辑，通常是最后一个不需作答章节的标题）")
    args = ap.parse_args()

    src = Path(args.src)
    if not src.exists():
        raise SystemExit(f"[失败] 找不到文件：{src}")

    if args.show:
        print(inspect(src))
        return 0

    out = Path(args.out) if args.out else src
    if out.resolve() != src.resolve():
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(src.read_bytes())

    before = sha256_of(out)

    if args.unprotect:
        unprotect_docx(out)
        print(f"[保护] 已解除   SHA256 {before[:16]}… → {sha256_of(out)[:16]}…")
        return 0

    if not args.no_meta:
        set_metadata(out, title=args.title, subject=args.subject, author=args.author,
                     category=args.category, keywords=args.keywords,
                     comments=args.comments, company=args.company)
        print("[元数据] 标题 / 主题 / 作者 / 类别 / 关键词 / 备注 / 公司 已写入")

    if not args.no_protect:
        pwd = resolve_password(args.password)
        if not pwd:
            print("[保护] 未取到口令，跳过加密（口令应存于 公司资料/文档口令.md，不入 git）")
        else:
            editable = None
            if args.editable_after and args.editable_before:
                editable = (args.editable_after, args.editable_before)
            elif args.editable_after or args.editable_before:
                raise SystemExit("[失败] --editable-after 与 --editable-before 必须成对给出")
            protect_docx(out, pwd, mode=args.mode, editable=editable)
            label = "仅允许修订（Word 用）" if args.mode == "tracked" else "只读（WPS 兼容）"
            if editable:
                label += f"，例外区：{editable[0]} 之后 → {editable[1]} 之前"
            print(f"[保护] 已加：{label}")

    after = sha256_of(out)
    print(f"[指纹] SHA256 {after}")
    if before != after:
        print(f"       原文件 {before}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
