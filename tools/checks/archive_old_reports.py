"""把 进度汇报/ 里日期够老的日记按月归进 进度汇报/归档_YYYYMM/。

用法（工作区根目录跑）：
    python -X utf8 tools/checks/archive_old_reports.py            # 默认归档 14 天前的
    python -X utf8 tools/checks/archive_old_reports.py --days 7  # 自定阈值
    python -X utf8 tools/checks/archive_old_reports.py --dry     # 只看会动哪些，不动手

规则：
- 只动 进度汇报/ 根下、文件名以 8 位日期（YYYYMMDD）开头的文件；
- 索引（00_ 开头）和无日期文件不动；
- 目标子目录 = 归档_YYYYMM（按文件自己的年月）；已存在同名文件则跳过并报告，不覆盖。
- 本脚本只移动，不删除、不改名（红线 12）。

为什么：进度汇报 按天堆积，11-09/11-10 一天十来份。归档后根目录只剩最近两周，
索引只需覆盖最近范围；老日记进 归档_YYYYMM/ 永久留存（历史报告之间的互引是行文，不重写）。
"""
import argparse
import re
import shutil
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DIR = ROOT / "进度汇报"
NAME_RE = re.compile(r"^(20\d{6})_")

# 这些虽是老日期文件，但属长期口径/被 AGENTS.md 与硬约束点名引用，永不随日记归档：
KEEP = {
    "20261104_项目全景与验收标准.md",      # 阅读索引：最该先读
    "20261110_前后端进度汇总.md",          # AGENTS 开工先读：现状一页
    "20261110_收款方式风险与决策建议.md",  # AGENTS 开工先读 + 收款正式口径（11-11 拍板在顶部）
    "20261110_全量导入完成记录.md",        # 硬约束 8 引用（禁重跑导入的依据）
    "20261116_九项测试预跑数据.json",      # verify_prelaunch_suite.py 固定输出路径（OUT），归档会让九项测试跑完找不到家（2026-12-01 补）
    "20261116_九项测试本机预跑报告.md",    # AGENTS.md:15 + 壳经验 prelaunch-suite-gotchas.md 点名引用（2026-12-01 补）
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=14, help="早于今天 N 天的归档（默认 14）")
    ap.add_argument("--dry", action="store_true", help="只打印计划，不动手")
    args = ap.parse_args()

    if not DIR.is_dir():
        print(f"找不到目录：{DIR}")
        return 1

    cutoff = date.today() - timedelta(days=args.days)
    moved, skipped = [], []
    for f in sorted(DIR.iterdir()):
        if not f.is_file():
            continue
        if f.name in KEEP:
            continue
        m = NAME_RE.match(f.name)
        if not m:
            continue
        d = date(int(m.group(1)[:4]), int(m.group(1)[4:6]), int(m.group(1)[6:8]))
        if d >= cutoff:
            continue
        target_dir = DIR / f"归档_{m.group(1)[:6]}"
        target = target_dir / f.name
        if target.exists():
            skipped.append(f"{f.name}（目标已存在，不覆盖）")
            continue
        if args.dry:
            moved.append(f"{f.name} -> {target_dir.name}/")
            continue
        target_dir.mkdir(exist_ok=True)
        shutil.move(str(f), str(target))
        moved.append(f"{f.name} -> {target_dir.name}/")

    label = "（dry-run，未动手）" if args.dry else ""
    print(f"归档 {len(moved)} 份{label}，跳过 {len(skipped)} 份：")
    for line in moved:
        print("  " + line)
    for line in skipped:
        print("  跳过 " + line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
