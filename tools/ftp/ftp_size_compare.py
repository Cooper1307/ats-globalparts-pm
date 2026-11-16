# -*- coding: utf-8 -*-
"""
只读：核对线上关键文件 SIZE 与本地交付原版，判断线上是否仍是交付时的状态。

三条硬规矩与 ftp_readonly_probe.py 一致：
1. 凭据零接触：只从环境变量 ATS_FTP_USER / ATS_FTP_PASS 读取或交互输入，不写文件不打印。
2. 只发读命令：PWD / CWD / MLSD / SIZE。不上传、下载、删除、改名、建目录。
3. 只比对文件大小，不读取任何文件内容（wp-config.php 只看大小，不碰里面的口令）。

用法（PowerShell）：
  $env:ATS_FTP_USER = '...'
  $env:ATS_FTP_PASS = '...'
  python tools\ftp_size_compare.py

结果写 进度汇报/20261112_线上文件大小核对.txt。
"""
import os
import socket
import getpass
from ftplib import FTP_TLS, error_perm, error_temp

HOST = 'gcam1322.siteground.biz'
PORT = 21
TIMEOUT = 20
LOCAL_ROOT = r'D:\ats-site\public_html'
LOCAL_ZIP = r'D:\MyData\projects\02_独立站\建站方交付内容\atsglobalparts.com.zip'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..',
                   '进度汇报', '20261112_线上文件大小核对.txt')

_lines = []


def say(s=''):
    _lines.append(s)
    print(s)


def creds():
    user = os.environ.get('ATS_FTP_USER') or ''
    pwd = os.environ.get('ATS_FTP_PASS') or ''
    if not user:
        user = input('FTP 账号: ').strip()
    if not pwd:
        pwd = getpass.getpass('FTP 口令（不回显）: ')
    return user, pwd


def local_size(path):
    try:
        return os.path.getsize(path)
    except OSError:
        return None


def remote_size(f, path):
    try:
        n = f.size(path)
        return None if n is None else int(n)
    except (error_perm, error_temp):
        return None
    except Exception:
        return None


def compare(f, remote_dir, pairs):
    """进入远端目录，对 pairs（远端相对路径, 本地绝对路径）逐一 SIZE 对照。"""
    f.cwd(remote_dir)
    say('  --- %s ---' % remote_dir)
    for rel, local in pairs:
        r = remote_size(f, rel)
        l = local_size(local)
        if r is None:
            say('  %-24s 线上取不到 SIZE' % rel)
            continue
        if l is None:
            say('  %-24s 线上=%-10d 本地缺失' % (rel, r))
            continue
        mark = '同' if r == l else ('线上大' if r > l else '线上小')
        say('  %-24s 线上=%-10d 本地=%-10d %s' % (rel, r, l, mark))


def main():
    say('线上文件 SIZE 核对（2026-11-12，只读，未读取任何文件内容）')
    say('')
    say('=== 0. 本地交付包 ===')
    z = local_size(LOCAL_ZIP)
    say('  本地 交付包 atsglobalparts.com.zip = %d 字节' % z if z else '  本地交付包缺失')
    say('')
    user, pwd = creds()
    if not user or not pwd:
        say('  未拿到账号或口令，停止。凭据不写进任何文件。')
        return
    f = FTP_TLS(timeout=TIMEOUT)
    try:
        f.connect(HOST, PORT)
        f.login(user, pwd)
        f.set_pasv(True)
        say('=== 1. 连接 ===')
        say('  21 + AUTH TLS 登录成功（口令不显示）')
        say('')
        say('=== 2. 站点根 /atsglobalparts.com ===')
        compare(f, '/atsglobalparts.com',
                [('atsglobalparts.com.zip', LOCAL_ZIP)])
        say('')
        say('=== 3. 网页目录 /atsglobalparts.com/public_html ===')
        compare(f, '/atsglobalparts.com/public_html',
                [(rel, os.path.join(LOCAL_ROOT, rel.replace('/', os.sep)))
                 for rel in ['wp-config.php', 'index.php', 'wp-settings.php', 'wp-load.php',
                             'wp-login.php', 'wp-cron.php', 'readme.html', 'xmlrpc.php',
                             'wp-config-sample.php', 'license.txt']])
        say('')
        say('=== 4. wp-content 顶层（只列一层，不递归） ===')
        try:
            f.cwd('/atsglobalparts.com/public_html/wp-content')
            sub = []
            try:
                f.retrlines('MLSD', sub.append)
            except (error_perm, error_temp):
                sub = f.nlst()
            names = [row.split(';')[-1].strip() if ';' in row else row.strip()
                     for row in sub[:30]]
            say('  条目数 = %d' % len(sub))
            for n in names:
                say('   ' + n[:70])
        except Exception as e:
            say('  列目录失败: %s' % type(e).__name__)
        say('')
        say('=== 5. 本次只做了列目录与取大小，未上传、未下载、未删除、未改名 ===')
        say('SIZE_DONE')
    except Exception as e:
        say('  连接或登录失败: %s %s' % (type(e).__name__, str(e).strip()[:120]))
        say('  服务器不认这组凭据时不重试，避免触发锁定。')
        return
    finally:
        try:
            f.quit()
        except Exception:
            try:
                f.close()
            except Exception:
                pass
    try:
        with open(OUT, 'w', encoding='utf-8') as fh:
            fh.write('线上文件 SIZE 核对（本机运行生成）\n')
            fh.write('只取大小不读内容，凭据不入库，站点零写入。\n\n')
            fh.write('\n'.join(_lines) + '\n')
        print('RESULT_FILE=' + OUT)
    except Exception as e:
        print('结果写入失败（不影响核对）: %s' % type(e).__name__)


if __name__ == '__main__':
    main()
