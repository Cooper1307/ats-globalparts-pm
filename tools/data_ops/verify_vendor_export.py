# -*- coding: utf-8 -*-
"""
把建站方 11-13 发来的线上库导出文件，导进一个一次性验证库做还原核对与订单客户盘点。

用途：确认这份导出是不是一份完整能打开的线上库，以及线上到底有没有订单、客户、留言。
**只导验证库，不碰正式开发库 ats_restore，不碰线上库，不起站。验完删验证库。**

三条硬规矩：
1. 口令零接触：只从 wp-config.php 读进内存，经 MYSQL_PWD 环境变量传给客户端，
   不打印、不写文件、不进命令行参数、不进 git。
2. 验证库名独立（ats_vendor_check），导入前先确认不存在，验完 DROP DATABASE。
3. 盘点只输出行数与有没有数据，不输出客户姓名、邮箱、订单内容。

用法（PowerShell）：
  $env:ATS_PROBE_MODE = 'dry'    # 只打印将做什么，不连库不导入
  python tools\\verify_vendor_export.py
  $env:ATS_PROBE_MODE = 'real'   # 真导验证库、盘点、删库
  python tools\\verify_vendor_export.py

结果写 进度汇报/20261113_线上导出库验还原与盘点记录.md 用到的清单文件：
  C:/Users/Lenovo/AppData/Local/Temp/ats_vendor_verify.txt

注意：本机代理把域名解析到 198.18.x.x 保留网段，这里只连本机 127.0.0.1:3307，不受影响。
"""
import os
import re
import sys
import json
import subprocess

EXPORT = r'D:\MyData\projects\02_独立站\建站方交付内容\20261113\dbx46w9ucc9tmw.sql'
WP_CONFIG = r'D:\ats-site\public_html\wp-config.php'
MYSQL = r'D:\atslocal\mariadb-11.4.8-winx64\bin\mysql.exe'
CHECK_DB = 'ats_vendor_check'
OUT_TXT = r'C:\Users\Lenovo\AppData\Local\Temp\ats_vendor_verify.txt'
MODE = os.environ.get('ATS_PROBE_MODE', 'dry')

# 要逐表盘点的表（前缀 wjp_），只数行数
PANEL = [
    'posts', 'postmeta', 'users', 'usermeta', 'comments', 'commentmeta', 'options',
    'woocommerce_sessions', 'woocommerce_api_keys', 'woocommerce_attribute_taxonomies',
    'woocommerce_downloadable_product_permissions', 'woocommerce_order_items',
    'woocommerce_order_itemmeta', 'woocommerce_tax_rates', 'woocommerce_shipping_zones',
    'wc_orders', 'wc_orders_meta', 'wc_order_addresses', 'wc_order_operational_data',
    'wc_order_product_lookup', 'wc_order_coupon_lookup', 'wc_order_stats',
    'wc_customer_lookup', 'wc_product_meta_lookup', 'wc_product_attributes_lookup',
    'wc_rate_limits', 'wc_reserved_stock', 'wc_webhooks',
]

_lines = []


def say(s=''):
    _lines.append(str(s))
    print(s)


def read_creds():
    t = open(WP_CONFIG, encoding='utf-8', errors='replace').read()
    def pick(k):
        m = re.search(r"define\s*\(\s*'%s'\s*,\s*'([^']*)'\s*\)" % k, t)
        return m.group(1) if m else None
    user = pick('DB_USER')
    pwd = pick('DB_PASSWORD')
    host = pick('DB_HOST') or '127.0.0.1'
    port = host.split(':')[1] if ':' in host else '3306'
    if not (user and pwd is not None):
        raise RuntimeError('wp-config 里 DB_USER / DB_PASSWORD 没读全')
    return {'user': user, 'pwd': pwd, 'port': port}


def sql_env(creds):
    env = dict(os.environ)
    env['MYSQL_PWD'] = creds['pwd']
    env['PATH'] = r'D:\atslocal\mariadb-11.4.8-winx64\bin;' + env.get('PATH', '')
    return env


def run_sql(creds, dbname, sql, timeout=120):
    r = subprocess.run([MYSQL, '-h', '127.0.0.1', '-P', creds['port'],
                        '-u', creds['user'], '--skip-column-names', dbname],
                       input=sql, capture_output=True, env=sql_env(creds),
                       encoding='utf-8', errors='replace', timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError('SQL 失败: ' + r.stderr.strip()[:250])
    return r.stdout.strip()


def main():
    if MODE not in ('dry', 'real'):
        say('ATS_PROBE_MODE 只能是 dry 或 real，收到: ' + MODE)
        return 2
    say('MODE=' + MODE)
    say('导出文件 = ' + EXPORT)
    if not os.path.isfile(EXPORT):
        say('导出文件不存在，停止')
        return 3
    say('大小 = %.2f MB' % (os.path.getsize(EXPORT) / 1024**2))

    t = open(EXPORT, encoding='utf-8', errors='replace').read()
    tabs = re.findall(r'CREATE TABLE `([^`]+)`', t)
    say('表数 = %d' % len(tabs))
    say('INSERT 语句数 = %d' % len(re.findall(r'INSERT INTO', t, re.I)))
    for bad in (r'^\s*CREATE\s+DATABASE', r'^\s*USE\s', r'^\s*DROP\s+DATABASE'):
        say('库级语句 %s = %d' % (bad, len(re.findall(bad, t, re.I | re.M))))
    for k in ('siteurl', 'home'):
        m = re.search(r"'" + k + r"'\s*,\s*'([^']*)'", t)
        say('%s = %s' % (k, m.group(1) if m else '未匹配'))
    for c in sorted(set(re.findall(r'utf8mb[34]_[a-z0-9_]+', t))):
        say('排序规则 %-30s %d 次' % (c, len(re.findall(re.escape(c), t))))

    creds = read_creds()
    say('正式开发库口令已读入内存（不显示），端口 = ' + creds['port'])
    say('验证库 = ' + CHECK_DB)

    if MODE == 'dry':
        say('DRY：只核对导出文件，不连库、不导入、不删除')
        say('DRY_DONE')
        flush()
        return 0

    # 确认验证库不存在，避免踩到别人的库
    exists = run_sql(creds, '', "SHOW DATABASES LIKE '%s'" % CHECK_DB).strip()
    if exists:
        say('验证库已存在，停止（不覆盖任何已有库）')
        flush()
        return 4

    say()
    say('=== 导入验证库（只做数据核对，不起站）===')
    run_sql(creds, '', 'CREATE DATABASE %s CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_520_ci' % CHECK_DB)
    try:
        with open(EXPORT, 'rb') as fh:
            r = subprocess.run([MYSQL, '-h', '127.0.0.1', '-P', creds['port'],
                                '-u', creds['user'], '--max-allowed-packet=64M', CHECK_DB],
                               stdin=fh, capture_output=True, env=sql_env(creds),
                               encoding='utf-8', errors='replace', timeout=900)
        if r.returncode != 0:
            say('导入报错: ' + r.stderr.strip()[:400])
            say('如实记为导入失败，不假装通过')
            run_sql(creds, '', 'DROP DATABASE IF EXISTS %s' % CHECK_DB)
            say('失败后验证库已删，正式开发库全程未动')
            flush()
            return 5
        say('导入完成，无报错')
    except Exception as e:
        say('导入异常: %s %s' % (type(e).__name__, str(e)[:150]))
        try:
            run_sql(creds, '', 'DROP DATABASE IF EXISTS %s' % CHECK_DB)
            say('失败后验证库已删，正式开发库全程未动')
        except Exception as e2:
            say('验证库清理失败，需人工删除 %s：%s' % (CHECK_DB, type(e2).__name__))
        flush()
        return 5

    try:
        n = run_sql(creds, '', "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='%s'" % CHECK_DB)
        say('验证库实际表数 = ' + (n.strip().splitlines()[-1] if n.strip() else '0'))

        say()
        say('=== 关键表行数（只数行，不输出内容）===')
        found = []
        for short in PANEL:
            tb = 'wjp_' + short
            if tb not in tabs:
                continue
            try:
                v = run_sql(creds, CHECK_DB, 'SELECT COUNT(*) FROM `%s`' % tb)
                rows = int(v.strip().splitlines()[-1])
            except Exception:
                rows = -1
            found.append((tb, rows))
            say('  %-42s %s' % (tb, rows if rows >= 0 else '查询失败'))

        say()
        say('=== 订单 / 客户 / 留言结论 ===')
        def rows_of(short):
            for tb, n2 in found:
                if tb == 'wjp_' + short:
                    return n2
            return None
        for label, keys in (
            ('订单', ('posts_shop_order', 'wc_orders', 'woocommerce_order_items', 'wc_order_stats')),
            ('客户', ('wc_customer_lookup',)),
            ('留言', ('comments',)),
            ('注册用户', ('users',)),
        ):
            if label == '订单':
                shop = None
                try:
                    v = run_sql(creds, CHECK_DB,
                                "SELECT COUNT(*) FROM `wjp_posts` WHERE post_type='shop_order'")
                    shop = int(v.strip().splitlines()[-1])
                except Exception:
                    pass
                parts = ['shop_order 帖子=%s' % (shop if shop is not None else '查询失败')]
                for k in ('wc_orders', 'woocommerce_order_items', 'wc_order_stats'):
                    parts.append('%s=%s' % (k, rows_of(k)))
                say('  %-10s %s' % (label, ' , '.join(parts)))
            else:
                say('  %-10s %s' % (label,
                    ' , '.join('%s=%s' % (k, rows_of(k)) for k in keys)))

        say()
        say('=== 站点地址（导出库里）===')
        for k in ('siteurl', 'home'):
            try:
                v = run_sql(creds, CHECK_DB,
                            "SELECT option_value FROM `wjp_options` WHERE option_name='%s'" % k)
                say('  %-10s %s' % (k, v.strip() or '(空)'))
            except Exception as e:
                say('  %-10s 查询失败 %s' % (k, type(e).__name__))
    finally:
        say()
        run_sql(creds, '', 'DROP DATABASE IF EXISTS %s' % CHECK_DB)
        left = run_sql(creds, '', "SHOW DATABASES LIKE '%s'" % CHECK_DB).strip()
        say('验证库已删除 = %s' % ('是' if not left else '否，需人工处理'))
        say('正式开发库全程未动')
        say('VERIFY_DONE')
        flush()
    return 0


def flush():
    try:
        with open(OUT_TXT, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(_lines) + '\n')
    except Exception:
        pass


if __name__ == '__main__':
    sys.exit(main() or 0)
