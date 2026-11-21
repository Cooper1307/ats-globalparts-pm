# -*- coding: utf-8 -*-
"""
阶段A验收：5车种 × 5配件系统 = 25 条筛选 URL 实测结果数矩阵。
只读（GET /shop/），不改任何数据。判定：组合 <3 件 = 不足（FAIL），>=3 = PASS。
用法：python -I -X utf8 tools/checks/check_3click_matrix.py
输出：进度汇报/20261121_三下找件验收/矩阵报告.md
"""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

VEHICLES = [
    ('manual-pallet-truck', 'Manual Pallet Truck'),
    ('electric-pallet-truck', 'Electric Pallet Truck'),
    ('electric-stacker', 'Electric Stacker'),
    ('reach-truck', 'Reach Truck'),
    ('counterbalance-forklift', 'Counterbalance Forklift'),
]
CATS = [
    ('body', 'Body & Frame'),
    ('wheel', 'Wheels & Castors'),
    ('handle', 'Handles & Controls'),
    ('electrical-batteries', 'Electrical & Batteries'),
    ('complete-machines', 'Complete Machines'),
]
OUT_DIR = Path(r'd:/MyData/projects/02_独立站/进度汇报/20261121_三下找件验收')
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36'


def fetch(url):
    for attempt in range(3):
        r = subprocess.run(
            ['curl.exe', '--noproxy', '*', '-s', '-m', '40', '-A', UA, url],
            capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
        if r.returncode == 0 and r.stdout:
            return r.stdout
        time.sleep(8)
    return ''


def count_products(html):
    # WooCommerce 商品卡 class：product type-product（缩略图卡）或 product-inner
    n1 = len(re.findall(r'class="[^"]*\bproduct type-product\b', html))
    n2 = len(re.findall(r'class="product-inner"', html))
    n3 = len(re.findall(r'<li class="product\b', html))
    return max(n1, n2, n3)


def no_results(html):
    # WooCommerce 无结果提示
    return bool(re.search(r'No products were found matching your selection', html, re.I))


def main():
    rows = []
    total_pass = 0
    for vslug, vname in VEHICLES:
        for cslug, cname in CATS:
            url = f'https://atsglobalparts.com/shop/?filter_vehicle-model={vslug}&product_cat={cslug}'
            html = fetch(url)
            n = count_products(html) if html else -1
            empty = no_results(html)
            status = 'PASS' if n >= 3 else 'FAIL'
            if n == -1:
                status = 'ERR'
            elif empty or n == 0:
                status = 'FAIL'
            if status == 'PASS':
                total_pass += 1
            rows.append((vname, cname, vslug, cslug, n, empty, status))
            print(f'{status:4} {vname:24} x {cname:24} -> {n}')
            time.sleep(2)

    lines = ['# 三下找件验收矩阵（2026-11-21）', '',
             f'- 判定口径：组合结果 >=3 件 = PASS；0 件或 WooCommerce "No products" = FAIL',
             f'- 25 组合：**{total_pass} PASS / {25 - total_pass} FAIL**（{total_pass * 4}% 通过）', '',
             '| 车种 | 配件系统 | 结果数 | 状态 |', '|---|---|---|---|']
    for vname, cname, vslug, cslug, n, empty, status in rows:
        note = 'No products 提示' if empty and n == 0 else ''
        lines.append(f'| {vname} | {cname} | {n} | {status} {note} |')
    lines += ['', '## 结论', '']
    fails = [r for r in rows if r[6] == 'FAIL']
    if fails:
        lines.append('以下组合货量不足（对应阶段D车种回灌候选）:')
        for vname, cname, _, _, n, _, _ in fails:
            lines.append(f'- {vname} × {cname}：{n} 件')
    else:
        lines.append('25 组合全部 >=3 件，三下找件标尺在真数据上成立。')
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / '矩阵报告.md').write_text('\n'.join(lines), encoding='utf-8')
    print(f'-- 报告写入 {OUT_DIR / "矩阵报告.md"}')
    print(f'-- 结果: {total_pass}/25 PASS')


if __name__ == '__main__':
    main()
