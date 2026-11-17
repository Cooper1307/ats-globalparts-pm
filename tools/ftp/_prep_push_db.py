# -*- coding: utf-8 -*-
"""
本地预处理：把本机库做成「可直接推到线上」的形态。

流程（全部在本地临时库 ats_push 上做，不碰正式库）：
  1. 从 wp-config 读连接参数（只进内存，不打印）
  2. 建临时库 ats_push（存在就先删）
  3. 导入本机 dump
  4. 调 php_replace_urls.php：把 http://127.0.0.1:8080 换成 https://atsglobalparts.com（序列化安全）
  5. 复核：残留计数、商品数、关键选项
  6. mysqldump 导出 + gzip → 待上传包
  7. 清空临时库

用法：
  python -I -X utf8 tools/ftp/_prep_push_db.py
"""
import os
import re
import sys
import gzip
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
WP_CONFIG = Path(r'D:\ats-site\public_html') / 'wp-config.php'
MYSQL = r'D:\atslocal\mariadb-11.4.8-winx64\bin\mysql.exe'
MYSQLDUMP = r'D:\atslocal\mariadb-11.4.8-winx64\bin\mysqldump.exe'
PHP = r'D:\atslocal\php\php.exe'
LOCAL_DUMP = Path(os.environ.get('TEMP', r'C:\Users\Lenovo\AppData\Local\Temp')) / 'ats_local_dump.sql'
TMP_DB = 'ats_push'
OUT_SQL = Path(os.environ.get('TEMP', r'C:\Users\Lenovo\AppData\Local\Temp')) / 'ats_push_dump.sql'
OUT_GZ = Path(os.environ.get('TEMP', r'C:\Users\Lenovo\AppData\Local\Temp')) / 'ats_push_dump.sql.gz'

OLD = 'http://127.0.0.1:8080'
NEW = 'https://atsglobalparts.com'


def read_creds():
    """从 wp-config 读连接信息（只进内存）。"""
    t = WP_CONFIG.read_text(encoding='utf-8', errors='replace')

    def pick(k):
        m = re.search(r"define\s*\(\s*'%s'\s*,\s*'([^']*)'\s*\)" % k, t)
        return m.group(1) if m else None

    name = pick('DB_NAME'); user = pick('DB_USER'); pwd = pick('DB_PASSWORD')
    host = pick('DB_HOST') or '127.0.0.1'
    if ':' in host:
        host, port = host.split(':', 1)
    else:
        port = '3306'
    if not (name and user is not None and pwd is not None):
        raise RuntimeError('wp-config 里 DB 参数没读全')
    return dict(name=name, user=user, pwd=pwd, host=host, port=port)


def mysql_env(creds):
    env = dict(os.environ)
    env['MYSQL_PWD'] = creds['pwd']
    return env


def run_mysql(creds, sql, db=None):
    cmd = [MYSQL, '-h', creds['host'], '-P', creds['port'], '-u', creds['user'],
           '--default-character-set=utf8mb4', '-N', '-B', '-e', sql]
    if db:
        cmd.insert(-3, db)
    r = subprocess.run(cmd, env=mysql_env(creds), capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    if r.returncode != 0:
        raise RuntimeError('mysql 失败: ' + (r.stderr or '')[:300])
    return r.stdout.strip()


def ported_rows(creds):
    """临时库里还带 127.0.0.1:8080（带端口）的行数——替换前应是 175，替换后须为 0。"""
    tables = run_mysql(creds, "SHOW TABLES", TMP_DB).splitlines()
    total = 0
    for t in tables:
        t = t.strip()
        if not t:
            continue
        cols = run_mysql(creds, "SHOW COLUMNS FROM `%s`" % t, TMP_DB).splitlines()
        text_cols = []
        for line in cols:
            parts = line.split('\t')
            if len(parts) >= 2 and re.search(r'(char|text|blob)', parts[1], re.I):
                text_cols.append(parts[0])
        if not text_cols:
            continue
        cond = ' OR '.join("`%s` LIKE '%%127.0.0.1:8080%%'" % c for c in text_cols)
        n = run_mysql(creds, "SELECT COUNT(*) FROM `%s` WHERE %s" % (t, cond), TMP_DB)
        if n and int(n) > 0:
            total += int(n)
            print('   含带端口网址 %-38s %s 行' % (t, n))
    return total


def main():
    creds = read_creds()
    print('连接参数已读取（不显示）')

    if not LOCAL_DUMP.exists():
        print('本地 dump 不存在，先导出：', LOCAL_DUMP)
        return 2

    print('1) 重建临时库 %s' % TMP_DB)
    run_mysql(creds, 'DROP DATABASE IF EXISTS `%s`; CREATE DATABASE `%s` DEFAULT CHARACTER SET utf8mb4;'
              % (TMP_DB, TMP_DB))

    print('2) 导入本地 dump（%d MB）' % (LOCAL_DUMP.stat().st_size // 1048576))
    env = mysql_env(creds)
    with open(LOCAL_DUMP, 'rb') as fh:
        r = subprocess.run([MYSQL, '-h', creds['host'], '-P', creds['port'], '-u', creds['user'],
                            '--default-character-set=utf8mb4', TMP_DB],
                           stdin=fh, env=env, capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
    if r.returncode != 0:
        print('导入失败:', (r.stderr or '')[:500])
        return 3
    print('   导入完成')

    print('3) 替换前底数（带端口 127.0.0.1:8080 的行数，基线应为 175）')
    before = ported_rows(creds)
    print('   合计', before, '行')
    if before == 0:
        print('异常：导入后一个都没找到，dump 或库不对，停。')
        return 4

    print('4) 网址替换 %s -> %s（序列化安全）' % (OLD, NEW))
    env2 = dict(env)
    env2['ATS_DB_HOST'] = creds['host']
    env2['ATS_DB_PORT'] = creds['port']
    env2['ATS_DB_USER'] = creds['user']
    env2['ATS_DB_NAME'] = TMP_DB
    env2['ATS_OLD_URL'] = OLD
    env2['ATS_NEW_URL'] = NEW
    r = subprocess.run([PHP, '-d', 'display_errors=1',
                        str(Path(__file__).parent / 'php_replace_urls.php')],
                       env=env2, capture_output=True, text=True,
                       encoding='utf-8', errors='replace')
    out = (r.stdout or '') + (r.stderr or '')
    print(out.strip()[:3000])
    if r.returncode != 0:
        print('替换脚本失败')
        return 5

    print('6) 复核')
    left = ported_rows(creds)
    print('   带端口残留（须为 0）=', left)
    if left != 0:
        print('没清干净，停在临时库不导出，查完再跑。')
        return 6
    # 裸 IP（不带端口）：本机 usermeta 里的登录记录一类，线上无人引用，只报数不改，避免误伤
    bare = []
    for t in run_mysql(creds, "SHOW TABLES", TMP_DB).splitlines():
        t = t.strip()
        if not t:
            continue
        cols = run_mysql(creds, "SHOW COLUMNS FROM `%s`" % t, TMP_DB).splitlines()
        text_cols = [p.split('\t')[0] for p in cols
                     if len(p.split('\t')) >= 2 and re.search(r'(char|text|blob)', p.split('\t')[1], re.I)]
        if not text_cols:
            continue
        cond = ' OR '.join("(`%s` LIKE '%%127.0.0.1%%' AND `%s` NOT LIKE '%%127.0.0.1:8080%%')" % (c, c) for c in text_cols)
        n = run_mysql(creds, "SELECT COUNT(*) FROM `%s` WHERE %s" % (t, cond), TMP_DB)
        if n and int(n) > 0:
            bare.append('%s=%s' % (t, n))
    if bare:
        print('   仅裸 IP 无端口（不管，只报数）:', ', '.join(bare))

    prod = run_mysql(creds, "SELECT COUNT(*) FROM wjp_posts WHERE post_type='product' AND post_status='publish'", TMP_DB)
    home = run_mysql(creds, "SELECT option_value FROM wjp_options WHERE option_name='home'", TMP_DB)
    site = run_mysql(creds, "SELECT option_value FROM wjp_options WHERE option_name='siteurl'", TMP_DB)
    print('   商品数 =', prod, ' home =', home, ' siteurl =', site)
    if str(prod).strip() != '465':
        print('商品数不是 465，停。')
        return 7
    if home.strip() != NEW or site.strip() != NEW:
        print('home/siteurl 不对，停。')
        return 8

    print('7) 导出 + 压缩')
    with open(OUT_SQL, 'wb') as fh:
        r = subprocess.run([MYSQLDUMP, '-h', creds['host'], '-P', creds['port'], '-u', creds['user'],
                            '--default-character-set=utf8mb4', '--single-transaction',
                            '--routines', '--triggers', TMP_DB],
                           stdout=fh, env=env, stderr=subprocess.PIPE)
    if r.returncode != 0:
        print('导出失败:', (r.stderr or b'')[:300])
        return 9
    raw_mb = OUT_SQL.stat().st_size / 1048576
    with open(OUT_SQL, 'rb') as fi, gzip.open(OUT_GZ, 'wb', compresslevel=9) as fo:
        shutil.copyfileobj(fi, fo)
    gz_mb = OUT_GZ.stat().st_size / 1048576
    print('   导出 %.1f MB → 压缩 %.1f MB' % (raw_mb, gz_mb))
    print('   待上传包:', OUT_GZ)

    print('8) 清理临时库')
    run_mysql(creds, 'DROP DATABASE IF EXISTS `%s`' % TMP_DB)
    print('PREP_DONE')


if __name__ == '__main__':
    raise SystemExit(main())
