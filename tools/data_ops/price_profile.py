# -*- coding: utf-8 -*-
"""统计两批商品的批发价分布与阶梯档数，为零售定价系数提供依据。"""
import csv
import os
import re
import statistics
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

with open(os.path.join(ROOT, "配件导出_全量_221条.csv"), encoding="utf-8-sig") as f:
    a = list(csv.DictReader(f))
pa = [float(r["Regular price"]) for r in a if r["Regular price"]]

with open(os.path.join(ROOT, "整机导出_全部店铺_20261109.csv"), encoding="utf-8-sig") as f:
    b = list(csv.DictReader(f))

pb = []
ladder = Counter()
for r in b:
    s = r["价格"] or ""
    vals = [float(x.replace(",", "")) for x in re.findall(r"\$([\d,.]+)", s)]
    ladder[len(vals)] += 1
    if vals:
        pb.append(vals[0])


def desc(name, x):
    x = sorted(x)
    n = len(x)
    print(f"{name}: 有价 {n} 条")
    print(f"  min={x[0]}  p25={x[n//4]}  中位={statistics.median(x)}  p75={x[3*n//4]}  max={x[-1]}")
    print(f"  <10: {sum(1 for v in x if v<10)}   <50: {sum(1 for v in x if v<50)}"
          f"   50-500: {sum(1 for v in x if 50<=v<500)}"
          f"   500-2000: {sum(1 for v in x if 500<=v<2000)}"
          f"   >=2000: {sum(1 for v in x if v>=2000)}")


desc("配件批次", pa)
print(f"  缺价 {len(a)-len(pa)} 条")
print()
desc("整机批次（取第一档）", pb)
print(f"  缺价 {len(b)-len(pb)} 条")
print("  阶梯档数分布:", dict(sorted(ladder.items())))
print()
print("合计有价:", len(pa) + len(pb), " 合计缺价:", (len(a)-len(pa)) + (len(b)-len(pb)))
