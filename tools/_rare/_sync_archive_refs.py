"""一次性：把指向已归档日记的路径引用同步到 进度汇报/归档_YYYYMM/。

背景：2026-11-16 用 tools/archive_old_reports.py 把 11-10 及更早的日记归进
`进度汇报/归档_202610|202611/`。本脚本按归档后的实际位置重写引用：
- `进度汇报/00_阅读索引_从哪开始看.md`：表格里是裸文件名，加 `归档_YYYYMM/` 前缀
- 其余活跃文件：只重写 `进度汇报/<文件名>` 这种带目录的写法
- `.codebuddy/plans/` 与各日记正文互引属历史行文，不重写

用法：`python -X utf8 tools/_sync_archive_refs.py --dry` 先看，去掉 --dry 执行。
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "进度汇报"

ACTIVE_DIRS = [ROOT / "操作指南", ROOT / ".agents" / "rules", ROOT / ".codebuddy" / "rules",
               ROOT / ".codebuddy" / "memory", ROOT / ".codebuddy" / "skills",
               ROOT / "配件查询助手原型"]
ACTIVE_FILES = [ROOT / "AGENTS.md", ROOT / "README.md", ROOT / "implementation.md",
                ROOT / "工程线.md", ROOT / "工作流.md", ROOT / ".codebuddy" / "CODEBUDDY.md",
                ROOT / "tools" / "README.md"]
INDEX = REPORTS / "00_阅读索引_从哪开始看.md"


def archived_map():
    """归档子目录里的 文件名 -> 子目录名。"""
    m = {}
    for sub in REPORTS.glob("归档_20*"):
        for f in sub.iterdir():
            if f.is_file():
                m[f.name] = sub.name
    return m


def targets():
    for p in ACTIVE_FILES:
        if p.is_file():
            yield p
    for d in ACTIVE_DIRS:
        if d.is_dir():
            for f in sorted(d.rglob("*.md")):
                if "node_modules" not in f.parts and f != INDEX:
                    yield f
    if INDEX.is_file():
        yield INDEX


def rewrite(text, arcm, is_index):
    hits = 0
    for name, sub in sorted(arcm.items(), key=lambda kv: -len(kv[0])):
        if is_index:
            pat = re.compile(rf"(?<![\w/]){re.escape(name)}")
            repl = f"{sub}/{name}"
        else:
            pat = re.compile(rf"进度汇报/{re.escape(name)}")
            repl = f"进度汇报/{sub}/{name}"
        text, n = pat.subn(repl, text)
        hits += n
    return text, hits


def main():
    dry = "--dry" in sys.argv
    arcm = archived_map()
    if not arcm:
        print("没找到 归档_YYYYMM/ 目录，先跑 tools/archive_old_reports.py")
        return 1
    print(f"已归档 {len(arcm)} 份，扫描活跃文件引用……")
    touched = 0
    for f in targets():
        text = f.read_text(encoding="utf-8")
        new, n = rewrite(text, arcm, f == INDEX)
        if n:
            touched += 1
            print(f"  {f.relative_to(ROOT)}: {n} 处")
            if not dry:
                f.write_text(new, encoding="utf-8")
    print(("dry-run，未写文件；" if dry else "已写入；") + f"共 {touched} 个文件")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
