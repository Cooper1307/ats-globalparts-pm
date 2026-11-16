# -*- coding: utf-8 -*-
"""
本地恢复演练：把数据库备份导进一个一次性验证库，数对得上就算还原成功。

用法（PowerShell）：
  python tools\\local_restore.py                 # 用最新一份备份做演练
  python tools\\local_restore.py --file db_x.sql # 指定某一份
  python tools\\local_restore.py --keep          # 演练后不删验证库（默认演练完就删）

安全说明：
- 只新建/使用一次性验证库 ats_restore_check，正式开发库 ats_cmp_maria 一动不动。
- 数据库口令只从 wp-config 读进内存，不打印、不写任何文件。
- 演练完默认删掉验证库，不留垃圾。
"""
import os
import re
import sys
import json
import glob
import argparse
import subprocess

PHP = r'D:\atslocal\php\php.exe'
WP = r'D:\atslocal\bin\wp-cli.phar'
SITE = r'D:\ats-site\public_html'
DB_DIR = r'D:\ats-site\env\backup'
TEST_DB = 'ats_restore_check'
MYSQL = r'D:\atslocal\mariadb-11.4.8-winx64\bin\mysql.exe'
WP_CONFIG = os.path.join(SITE, 'wp-config.php')


def read_creds():
    """从 wp-config 读连接信息（只进内存）。"""
    t = open(WP_CONFIG, encoding='utf-8', errors='replace').read()
    def pick(k):
        m = re.search(r"define\s*\(\s*'%s'\s*,\s*'([^']*)'\s*\)" % k, t)
        return m.group(1) if m else None
    name = pick('DB_NAME')
    user = pick('DB_USER')
    pwd = pick('DB_PASSWORD')
    host = pick('DB_HOST') or '127.0.0.1'
    if not (name and user is not None and pwd is not None):
        raise RuntimeError('wp-config 里 DB_NAME/DB_USER/DB_PASSWORD 没读全')
    if ':' in host:
        host, port = host.split(':', 1)
    else:
        port = '3306'
    return {'name': name, 'user': user, 'pwd': pwd, 'host': host, 'port': port}


def mysql_env(creds):
    """口令经 MYSQL_PWD 环境变量传给客户端，不进命令行不进文件。"""
    env = dict(os.environ)
    env['MYSQL_PWD'] = creds['pwd']
    env['PATH'] = r'D:\atslocal\mariadb-11.4.8-winx64\bin;' + env.get('PATH', '')
    return env


def run_sql(creds, dbname, sql):
    env = mysql_env(creds)
    r = subprocess.run([MYSQL, '-h', creds['host'], '-P', creds['port'],
                        '-u', creds['user'], '--skip-column-names', dbname],
                       input=sql, capture_output=True, timeout=300,
                       env=env, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        raise RuntimeError('SQL 失败: ' + r.stderr.strip()[:200])
    return r.stdout.strip()


def counts(creds, dbname, prefix):
    """某个库的行数对照（正式库与验证库都用它）。"""
    q = ("SELECT 'products', COUNT(*) FROM {p}posts WHERE post_type='product' "
         "UNION ALL SELECT 'posts_total', COUNT(*) FROM {p}posts "
         "UNION ALL SELECT 'options', COUNT(*) FROM {p}options "
         "UNION ALL SELECT 'users', COUNT(*) FROM {p}users").format(p=prefix)
    out = {}
    for line in run_sql(creds, dbname, q).splitlines():
        parts = line.split('\t')
        if len(parts) == 2:
            out[parts[0]] = int(parts[1])
    return out


def table_prefix():
    """表前缀从 wp-config 的 $table_prefix 读（权威），不从表名猜。"""
    t = open(WP_CONFIG, encoding='utf-8', errors='replace').read()
    m = re.search(r"\$table_prefix\s*=\s*'([^']+)'", t)
    return m.group(1) if m else 'wjp_'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--file')
    ap.add_argument('--keep', action='store_true')
    args = ap.parse_args()
    creds = read_creds()
    print('正式库 = %s（口令不显示）' % creds['name'])

    if args.file:
        dump = args.file if os.path.isabs(args.file) else os.path.join(DB_DIR, args.file)
    else:
        dumps = sorted(glob.glob(os.path.join(DB_DIR, 'db_*.sql')))
        if not dumps:
            print('没有可用的备份，先跑 tools\\local_backup.py')
            return
        dump = dumps[-1]
    print('演练用备份 = %s (%.1f MB)' % (os.path.basename(dump),
                                         os.path.getsize(dump) / 1024**2))
    mfile = dump.replace('.sql', '_指纹.json')
    if os.path.isfile(mfile):
        man = json.load(open(mfile, encoding='utf-8'))
        import hashlib
        h = hashlib.sha256(open(dump, 'rb').read()).hexdigest()
        print('指纹一致 = %s' % (h == man.get('sha256')))

    prefix = table_prefix()
    print('表前缀 = %s' % prefix)

    # 准备一次性验证库
    run_sql(creds, '', 'DROP DATABASE IF EXISTS %s' % TEST_DB)
    run_sql(creds, '', 'CREATE DATABASE %s CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci' % TEST_DB)
    print('验证库 %s 已就绪，开始导入（几十秒）' % TEST_DB)
    env = mysql_env(creds)
    with open(dump, 'rb') as fh:
        r = subprocess.run([MYSQL, '-h', creds['host'], '-P', creds['port'],
                            '-u', creds['user'], '--max-allowed-packet=64M', TEST_DB],
                           stdin=fh, capture_output=True, timeout=900,
                           env=env, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        print('导入失败: ' + r.stderr.strip()[:300])
        return

    # 行数对照
    src = counts(creds, creds['name'], prefix)
    dst = counts(creds, TEST_DB, prefix)

    print()
    print('=== 行数对照（正式库 vs 验证库） ===')
    # options 会被 WordPress 自己增删（_transient_* 临时缓存、cron 等），
    # 备份做完到演练这几秒里就可能差几行，拿它判「备份坏没坏」是误判。
    # 业务数据（商品/文章/用户）必须严格相等；options 只提示差值，不参与判定。
    STRICT = ('products', 'posts_total', 'users')
    ok = True
    for k in src:
        match = src[k] == dst.get(k)
        if k in STRICT:
            ok = ok and match
        tag = '同' if match else ('不同(仅提示)' if k not in STRICT else '不同')
        print('  %-12s 正式=%-8d 验证=%-8s %s' % (k, src[k], dst.get(k), tag))
    print()
    if ok:
        print('RESTORE_PASS：业务数据行数全对得上，备份能还原。')
        diff = abs(src.get('options', 0) - int(dst.get('options') or 0))
        if diff:
            print('提示：options 差 %d 行，属 WordPress 自动增删的临时选项，不影响还原。' % diff)
    else:
        print('RESTORE_FAIL：业务数据有对不上的行，备份可能不完整，别用它上线。')

    if args.keep:
        print('验证库 %s 保留（你指定了 --keep）' % TEST_DB)
    else:
        run_sql(creds, '', 'DROP DATABASE %s' % TEST_DB)
        print('验证库已删，正式库全程没动。')


if __name__ == '__main__':
    main()
