# -*- coding: utf-8 -*-
"""
推数据库前的本地彩排：用乙方交付的线上原库 dump 建仿真库，
把「备份 → 导入 → 验证 → 退回 → 再验证」整条链在本地真跑一遍。

仿真库里放的是线上那 12 件 Woodmart 演示商品，导入后要变成本机 465 件；
退回后要变回 12 件。两头的数字对得上，才有线上执行的把握。

跑之前会先重建临时库 ats_sim_live / ats_push_sim，都不碰正式库 ats_restore。

用法：python -I -X utf8 tools/ftp/_rehearse_import.py
"""
import os
import re
import gzip
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
WP_DIR = Path(r'D:\ats-site\public_html')
MYSQL = r'D:\atslocal\mariadb-11.4.8-winx64\bin\mysql.exe'
PHP = r'D:\atslocal\php\php.exe'
LIVE_DUMP = ROOT / '建站方交付内容' / 'dbx46w9ucc9tmw.sql'
PUSH_GZ = Path(os.environ.get('TEMP', '')) / 'ats_push_dump.sql.gz'
SIM_DB = 'ats_sim_live'
TPL = ROOT / 'tools' / 'ftp' / 'wp-import-tpl.php'
ID = 'rehears1'

def read_creds():
    t = (WP_DIR / 'wp-config.php').read_text(encoding='utf-8', errors='replace')
    def pick(k):
        m = re.search(r"define\s*\(\s*'%s'\s*,\s*'([^']*)'\s*\)" % k, t)
        return m.group(1) if m else None
    host = pick('DB_HOST') or '127.0.0.1'
    port = '3306'
    if ':' in host:
        host, port = host.split(':', 1)
    return dict(name=pick('DB_NAME'), user=pick('DB_USER'), pwd=pick('DB_PASSWORD'),
                host=host, port=port)

def mysql(creds, sql, db=None, allow_fail=False):
    cmd = [MYSQL, '-h', creds['host'], '-P', creds['port'], '-u', creds['user'],
           '--default-character-set=utf8mb4', '-N', '-B', '-e', sql]
    if db:
        cmd.insert(-3, db)
    env = dict(os.environ); env['MYSQL_PWD'] = creds['pwd']
    r = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0 and not allow_fail:
        raise RuntimeError('mysql 失败: ' + (r.stderr or '')[:300])
    return (r.stdout or '').strip()

def main():
    if not LIVE_DUMP.exists():
        print('找不到交付 dump:', LIVE_DUMP); return 2
    if not PUSH_GZ.exists():
        print('找不到待推包，先跑 _prep_push_db.py:', PUSH_GZ); return 2

    creds = read_creds()
    work = Path(os.environ.get('TEMP', '')) / 'ats_rehearsal'
    if work.exists():
        shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)

    print('1) 重建仿真库 %s，导入乙方交付的线上原库（%d MB）'
          % (SIM_DB, LIVE_DUMP.stat().st_size // 1048576))
    mysql(creds, 'DROP DATABASE IF EXISTS `%s`; CREATE DATABASE `%s` DEFAULT CHARACTER SET utf8mb4;'
          % (SIM_DB, SIM_DB))
    env = dict(os.environ); env['MYSQL_PWD'] = creds['pwd']
    with open(LIVE_DUMP, 'rb') as fh:
        r = subprocess.run([MYSQL, '-h', creds['host'], '-P', creds['port'], '-u', creds['user'],
                            '--default-character-set=utf8mb4', SIM_DB],
                           stdin=fh, env=env, capture_output=True, text=True,
                           encoding='utf-8', errors='replace')
    if r.returncode != 0:
        print('仿真库导入失败:', (r.stderr or '')[:400]); return 3
    print('   线上原库表数 =', len([x for x in mysql(creds, 'SHOW TABLES', SIM_DB).splitlines() if x.strip()]))
    print('   线上原库商品 =', mysql(creds, "SELECT COUNT(*) FROM wjp_posts WHERE post_type='product' AND post_status='publish'", SIM_DB),
          ' 站点名 =', mysql(creds, "SELECT option_value FROM wjp_options WHERE option_name='blogname'", SIM_DB))

    # 数据包与脚本就位：模拟线上布局——数据包在站点目录外(上层)，导入器在站点目录(子目录)
    html = work / 'public_html'
    html.mkdir(parents=True, exist_ok=True)
    shutil.copy(PUSH_GZ, work / ('ats-import-%s.sql.gz' % ID))          # 站点外（上层）
    tpl = TPL.read_text(encoding='utf-8').replace('@ID@', ID)
    (html / ('ats-import-%s.php' % ID)).write_text(tpl, encoding='utf-8')

    penv = dict(os.environ)
    penv.update({'ATS_IMPORT_CLI': '1', 'ATS_IMPORT_DIR': str(html), 'ATS_IMPORT_ID': ID,
                 'ATS_SIM_DIR': str(WP_DIR), 'ATS_SIM_DB': SIM_DB,
                 'ATS_FTP_USER': '', 'PYTHONUTF8': '1'})

    def run_act(act):
        penv['ATS_IMPORT_ACT'] = act
        loops = 0
        while True:
            try:
                r = subprocess.run([PHP, str(html / ('ats-import-%s.php' % ID))],
                                   env=penv, capture_output=True, text=True,
                                   encoding='utf-8', errors='replace', timeout=300)
            except subprocess.TimeoutExpired:
                print('   阶段 %s 单轮超 300 秒未返回，判卡死' % act)
                return False, loops
            out = (r.stdout or '') + (r.stderr or '')
            loops += 1
            last = out.strip().splitlines()[-1] if hasattr(out.strip(), 'splitlines') else ''
            lines = [l for l in out.splitlines() if l.strip()]
            if lines:
                print('   [轮%d] %s' % (loops, lines[-1][:110]))
            if r.returncode != 0:
                print('   阶段 %s 退出码 %d' % (act, r.returncode))
                print('   ' + '\n   '.join(lines[-6:]))
                return False, loops
            # 出错/卡住：不算续跑，直接判失败
            if '出错了' in out or '备份失败' in out or '断点定位失败' in out:
                print('   ' + '\n   '.join(lines[-6:]))
                return False, loops
            # 只有「继续：」代表同阶段没跑完（阶段完成提示是「下一步…」，不能当续跑）
            if '继续：' in out:
                if loops > 400:
                    print('   轮次过多，判失败'); return False, loops
                continue
            return True, loops

    print('2) 阶段 A 备份（仿真库里=线上原表）')
    ok, n = run_act('A')
    if not ok: return 4
    print('   备份表数 =', mysql(creds, "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='%s' AND table_name LIKE 'ats_bak_20261117_%%'" % SIM_DB, SIM_DB))

    print('3) 阶段 B 导入待推包（分批，看它能不能自己续到底）')
    ok, n = run_act('B')
    if not ok:
        print('   导入没跑完，检查上面的错误'); return 5

    print('4) 阶段 V 验证')
    run_act('V')
    prod = mysql(creds, "SELECT COUNT(*) FROM wjp_posts WHERE post_type='product' AND post_status='publish'", SIM_DB)
    name = mysql(creds, "SELECT option_value FROM wjp_options WHERE option_name='blogname'", SIM_DB)
    home = mysql(creds, "SELECT option_value FROM wjp_options WHERE option_name='home'", SIM_DB)
    att = mysql(creds, "SELECT COUNT(*) FROM wjp_posts WHERE post_type='attachment'".replace('SELECT COUNT', 'SELECT COUNT'), SIM_DB)
    left = mysql(creds, "SELECT COUNT(*) FROM wjp_options WHERE option_value LIKE '%127.0.0.1:8080%'", SIM_DB)
    print('   导入后商品 =', prod, ' 站点名 =', name, ' 网址 =', home, ' options残留 =', left)

    print('5) 阶段 R 退回，验证退路真的能退')
    ok, n = run_act('R')
    prod2 = mysql(creds, "SELECT COUNT(*) FROM wjp_posts WHERE post_type='product' AND post_status='publish'", SIM_DB)
    name2 = mysql(creds, "SELECT option_value FROM wjp_options WHERE option_name='blogname'", SIM_DB)
    print('   退回后商品 =', prod2, ' 站点名 =', name2)

    print('6) 清理仿真库')
    mysql(creds, 'DROP DATABASE IF EXISTS `%s`' % SIM_DB)
    shutil.rmtree(work, ignore_errors=True)

    good = (prod.strip() == '465' and left.strip() == '0'
            and 'atsglobalparts' in home and prod2.strip() == '12')
    print('\n彩排结果:', 'REHEARSAL_OK' if good else 'REHEARSAL_CHECK')
    print('  导入后商品465 =', prod.strip() == '465', '/ 残留0 =', left.strip() == '0',
          '/ 网址对 =', 'atsglobalparts' in home, '/ 退回后回到12件 =', prod2.strip() == '12')
    return 0 if good else 1


if __name__ == '__main__':
    raise SystemExit(main())
