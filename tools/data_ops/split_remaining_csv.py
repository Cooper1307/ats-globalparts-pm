# -*- coding: utf-8 -*-
"""从统一清单里剔除已入库货号，剩下的按批切成小 CSV。

用法：
    python tools/split_remaining_csv.py --src 全店商品_统一导入_464条_20261109.csv \
        --done tools/已导入SKU.txt --batch 10 --prefix 全量导入

理由：一次导太多会因抓图慢被系统掐断，分批可断点续跑。
每批成功后把新货号追加进 --done 清单，重跑本脚本会自动跳过，
不会产生重复商品或重复导图。
"""
import argparse
import csv
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOG_DIR = os.path.join(ROOT, "全量导入_批次记录")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default="全店商品_统一导入_464条_20261109.csv")
    ap.add_argument("--done", default="tools/已导入SKU.txt")
    ap.add_argument("--batch", type=int, default=10)
    ap.add_argument("--prefix", default="批次")
    args = ap.parse_args()

    src = os.path.join(ROOT, args.src)
    done_path = os.path.join(ROOT, args.done)
    done = set()
    if os.path.exists(done_path):
        # utf-8-sig：Set-Content -Encoding UTF8 会写 BOM，用 utf-8 读会让第一行 SKU 带 BOM 而匹配不上
        with open(done_path, encoding="utf-8-sig") as f:
            done = set(line.strip() for line in f if line.strip())

    with open(src, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f)
        cols = rd.fieldnames
        rows = [r for r in rd if r["SKU"] not in done]

    os.makedirs(LOG_DIR, exist_ok=True)
    print(f"清单总数 {len(done) + len(rows)}，已入库 {len(done)}，剩余 {len(rows)}")
    n = 0
    for i in range(0, len(rows), args.batch):
        chunk = rows[i:i + args.batch]
        n += 1
        out = os.path.join(LOG_DIR, f"{args.prefix}{n:02d}.csv")
        with open(out, "w", encoding="utf-8-sig", newline="") as f:
            # 表头裸写，避免首列被引号包住导致映射失效
            f.write(",".join(cols) + "\n")
            w = csv.DictWriter(f, fieldnames=cols, quoting=csv.QUOTE_MINIMAL)
            for r in chunk:
                w.writerow(r)
        print(f"  {os.path.basename(out)}: {len(chunk)} 条")
    print(f"共 {n} 批，每批 {args.batch} 条")


if __name__ == "__main__":
    main()
