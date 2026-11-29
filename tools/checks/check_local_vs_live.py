# -*- coding: utf-8 -*-
"""本机库 vs 线上一致性快查（只读）。

用途：避免拿本机旧库的数据下结论。本机库是 11-04 还原的快照，
线上后来独立演进过（曾发现同件商品本机 1400、线上 288）。
本工具经 REST API 读线上关键字段，与本机 wpdb 对比，输出差异。

用法：
  python tools/checks/check_local_vs_live.py            # 全量对比（465 件，约 5 页）
  python tools/checks/check_local_vs_live.py --quick    # 只对比总数 + 抽样 20 件

凭证零接触：线上走公开 REST，本机从 wp-config 读取 DB 口令但不打印。
"""
import os
import re
import sys
import json
import urllib.request
import subprocess
from pathlib import Path

QUICK = '--quick' in sys.argv
SITE = Path('D:/ats-site/public_html')
CFG = SITE / 'wp-config.php'
MY = Path(r'D:\atslocal\mariadb-11.4.8-winx64\bin\mysql.exe')
LIVE = 'https://atsglobalparts.com'
UA = {'User-Agent': 'ATS-consistency-check/1.0'}
PROXY = urllib.request.ProxyHandler({
    'http': 'http://127.0.0.1:7897', 'https': 'http://127.0.0.1:7897'})


def local_db():
    cfg = CFG.read_text(encoding='utf-8', errors='replace')

    def pick(k):
        m = re.search(r"define\(\s*'" + k + r"'\s*,\s*'([^']*)'\s*\)", cfg)
        return m.group(1) if m else None

    host, port = (pick('DB_HOST') or '127.0.0.1:3307').split(':', 1)
    env = dict(os.environ)
    env['MYSQL_PWD'] = pick('DB_PASSWORD') or ''
    return host, port, pick('DB_USER'), pick('DB_NAME'), env


def local_query(sql, host, port, user, db, env):
    r = subprocess.run([str(MY), '-h', host, '-P', port, '-u', user,
                        '--default-character-set=utf8mb4', '-N', '-B', db, '-e', sql],
                       env=env, capture_output=True)
    return r.stdout.decode('utf-8', 'replace')


def live_get(path):
    """直连优先，代理兜底：本机 Clash 时开时关，写死任一方式都会偶发失败。"""
    url = LIVE + path
    req = urllib.request.Request(url, headers=UA)
    errors = []
    for opener in (urllib.request.build_opener(urllib.request.ProxyHandler({})),
                   urllib.request.build_opener(PROXY)):
        try:
            r = opener.open(req, timeout=60)
            return json.loads(r.read().decode('utf-8', 'replace'))
        except Exception as e:
            errors.append(f'{type(e).__name__}: {str(e)[:90]}')
    raise RuntimeError('线上读取失败（直连/代理均不通）: ' + ' | '.join(errors))


def main():
    host, port, user, db, env = local_db()
    print('== 本机库 ==')
    counts = local_query(
        "SELECT post_status, COUNT(*) FROM wjp_posts WHERE post_type='product' GROUP BY post_status",
        host, port, user, db, env)
    print(counts.strip() or '(空)')

    print('\n== 线上 REST ==')
    # 取全部商品（每页 100，最多 10 页）
    live = []
    for page in range(1, 11):
        try:
            batch = live_get('/wp-json/wp/v2/product?per_page=100&page=%d&_fields=id,date,modified,title,status' % page)
        except urllib.error.HTTPError as e:
            if e.code == 400:
                break
            raise
        if not isinstance(batch, list) or not batch:
            break
        live += batch
        if len(batch) < 100:
            break
    print('线上商品总数:', len(live))
    from collections import Counter
    print('线上状态分布:', dict(Counter(p.get('status', '?') for p in live)))

    # 价格从 Store API 取（与前台一致）
    print('\n== 价格对比（抽样） ==')
    store = []
    for page in range(1, 6):
        try:
            batch = live_get('/wp-json/wc/store/v1/products?per_page=100&page=%d' % page)
        except urllib.error.HTTPError:
            break
        if not isinstance(batch, list) or not batch:
            break
        store += batch
    live_price = {p['id']: p.get('prices', {}).get('price') for p in store if isinstance(p, dict) and 'id' in p}
    sample = [p['id'] for p in (live[:20] if QUICK else live)]

    diff = 0
    for pid in sample:
        lp = live_price.get(pid, '?')
        # Store API 的 price 单位是分（2400 = 24.00），换回元再比
        try:
            lp = '%.2f' % (float(lp) / 100)
        except (ValueError, TypeError):
            pass
        localp = local_query(
            "SELECT meta_value FROM wjp_postmeta WHERE post_id=%d AND meta_key='_price'" % pid,
            host, port, user, db, env).strip()
        try:
            same = abs(float(lp) - float(localp)) < 0.01
        except (ValueError, TypeError):
            same = (str(lp) == str(localp))
        if not same:
            diff += 1
            if diff <= 15:
                print('  ID %s 本机=%s 线上=%s' % (pid, localp, lp))
    print('抽样 %d 件，价格不一致 %d 件' % (len(sample), diff))
    if diff == 0:
        print('[OK] 本机与线上价格一致')
    else:
        print('[WARN] 本机库与线上不同步；对外结论一律以线上为准')


if __name__ == '__main__':
    main()
