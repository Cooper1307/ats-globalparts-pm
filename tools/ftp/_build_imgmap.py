# -*- coding: utf-8 -*-
"""
第2步预处理：从 464 条 CSV 生成「文件名,URL」映射清单，供线上图片下载脚本用。

逻辑：附件在库里的文件名 = CSV 里图片 URL 的最后一段（alicdn 哈希名，11-16 已核对
与本机 uploads 里实际文件名 100% 一致）。所以线上只要拿附件文件名来这张表里查，
查到就 curl 下载，查不到就是自制图（logo 等），走 FTP 补传。

输出：临时目录 ats_imgmap.csv（文件名,url 两列）
用法：python -I -X utf8 tools/ftp/_build_imgmap.py
"""
import csv
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
CSV = ROOT / '全店商品_统一导入_464条_20261109.csv'
OUT = Path(os.environ.get('TEMP', '.')) / 'ats_imgmap.csv'


def main():
    rows = list(csv.DictReader(CSV.open(encoding='utf-8-sig')))
    pairs = {}
    for r in rows:
        for u in (r.get('Images') or '').split(','):
            u = u.strip()
            if not u.startswith('http'):
                continue
            fn = u.rsplit('/', 1)[-1]
            pairs[fn] = u
    with OUT.open('w', encoding='utf-8', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['filename', 'url'])
        for fn, u in pairs.items():
            w.writerow([fn, u])
    print('商品行数', len(rows))
    print('唯一图片文件名', len(pairs), '个')
    print('输出:', OUT)
    print('IMGMAP_DONE')


if __name__ == '__main__':
    raise SystemExit(main())
