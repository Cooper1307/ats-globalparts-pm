# -*- coding: utf-8 -*-
"""
推数据库前的底数核对（只读）：本机库里「127.0.0.1:8080」到底有几种写法、各多少处。

为什么要单独查：mysqldump 导出的文本会把存储的反斜杠再转义一次，
在 dump 文件里数反斜杠分不清「存了一层转义」还是「存了两层转义」，
而替换脚本必须按存储的真实形态逐个覆盖，漏一种线上就留死链。

用法：python -I -X utf8 tools/checks/count_local_url_variants.py
"""
import os
import re
import sys
import subprocess
from pathlib import Path

WP_CONFIG = Path(r'D:\ats-site\public_html') / 'wp-config.php'
MYSQL = r'D:\atslocal\mariadb-11.4.8-winx64\bin\mysql.exe'

# 要分别统计的写法（顺序即替换优先级：长的、更具体的在前）
FORMS = [
    ('A 明文',            'http://127.0.0.1:8080'),
    ('B 一层转义',        'http:\\/\\/127.0.0.1:8080'),
    ('C 两层转义',        'http:\\\\\\/127.0.0.1:8080'),
    ('D 只带端口',        '127.0.0.1:8080'),
    ('E 省协议',          '//127.0.0.1:8080'),
    ('F localhost写法',   'http://localhost:8080'),
    ('G 裸IP无端口',      '127.0.0.1'),
]


def read_creds():
    t = WP_CONFIG.read_text(encoding='utf-8', errors='replace')

    def pick(k):
        m = re.search(r"define\s*\(\s*'%s'\s*,\s*'([^']*)'\s*\)" % k, t)
        return m.group(1) if m else None

    name = pick('DB_NAME'); user = pick('DB_USER'); pwd = pick('DB_PASSWORD')
    host = pick('DB_HOST') or '127.0.0.1'
    port = '3306'
    if ':' in host:
        host, port = host.split(':', 1)
    if not (name and user is not None and pwd is not None):
        raise RuntimeError('wp-config 里 DB 参数没读全')
    return dict(name=name, user=user, pwd=pwd, host=host, port=port)


def q(creds, sql, db):
    # 关掉反斜杠转义，让 LIKE/LOCATE 里的模式按字面匹配
    full = "SET SESSION sql_mode='NO_BACKSLASH_ESCAPES'; " + sql
    cmd = [MYSQL, '-h', creds['host'], '-P', creds['port'], '-u', creds['user'],
           '--default-character-set=utf8mb4', '-N', '-B', db, '-e', full]
    env = dict(os.environ); env['MYSQL_PWD'] = creds['pwd']
    r = subprocess.run(cmd, env=env, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    if r.returncode != 0:
        raise RuntimeError('mysql 失败: ' + (r.stderr or '')[:300])
    return r.stdout.strip()


def main():
    creds = read_creds()
    print('库:', creds['name'], '（连接参数不显示）')

    tables = [t.strip() for t in q(creds, 'SHOW TABLES', creds['name']).splitlines() if t.strip()]
    print('表数:', len(tables))

    totals = {name: 0 for name, _ in FORMS}
    rows_with = 0
    hit_tables = []

    for t in tables:
        cols = []
        out = q(creds, "SHOW COLUMNS FROM `%s`" % t, creds['name'])
        for line in out.splitlines():
            p = line.split('\t')
            if len(p) >= 2 and re.search(r'(char|text)$', p[1], re.I):
                cols.append(p[0])
        if not cols:
            continue

        line_out = []
        table_any = False
        for fname, pat in FORMS:
            lit = pat.replace("'", "''")
            exprs = ["(LENGTH(`%s`)-LENGTH(REPLACE(`%s`,'%s','')))/LENGTH('%s')" % (c, c, lit, lit)
                     for c in cols]
            sql = 'SELECT COALESCE(SUM(%s),0) FROM `%s`' % (' + '.join(exprs), t)
            n = int(float(q(creds, sql, creds['name']) or 0))
            if n:
                totals[fname] += n
                line_out.append('%s=%d' % (fname, n))
                table_any = True
        if table_any:
            # 受影响行数
            cond = ' OR '.join("LOCATE('127.0.0.1',`%s`)>0 OR LOCATE('localhost:8080',`%s`)>0" % (c, c)
                               for c in cols)
            nr = int(q(creds, 'SELECT COUNT(*) FROM `%s` WHERE %s' % (t, cond), creds['name']))
            rows_with += nr
            hit_tables.append((t, nr, '; '.join(line_out)))

    print('\n含目标网址的表（%d 张）:' % len(hit_tables))
    for t, nr, detail in hit_tables:
        print('  %-38s %5d 行  %s' % (t, nr, detail))

    print('\n各写法总处数:')
    for fname, _ in FORMS:
        print('  %-18s %d' % (fname, totals[fname]))
    print('\n受影响行数合计:', rows_with)
    print('VAR_DONE')


if __name__ == '__main__':
    raise SystemExit(main())
