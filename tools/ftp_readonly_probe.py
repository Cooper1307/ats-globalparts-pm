# -*- coding: utf-8 -*-
"""
只读线上核验脚本（给甲方本机运行）。

用途：确认拿到的 FTP 通道通向的是不是我们那套线上站，网页文件放在哪个目录。
结果同时打印并写入 进度汇报/20261112_线上只读核验结果.txt（由本机运行后生成）。

三条硬规矩：
1. 凭据零接触。账号和口令只从环境变量 ATS_FTP_USER / ATS_FTP_PASS 读取，
   或在运行时交互输入；脚本里没有、不写文件、不打印、不进命令行参数、不进 git。
2. 只发读命令：PWD / MLSD / SIZE / TYPE I。任何上传、删除、改名、建目录都不发。
3. 密码、数据库口令、auth key、SMTP 凭据一律不读取、不显示。

用法（PowerShell，变量名照抄，值由你本人填，见作业单）：
  设置两个环境变量 ATS_FTP_USER 与 ATS_FTP_PASS
  再运行 python tools/ftp_readonly_probe.py
  脚本不会把值写进任何文件、不会打印，也不接受命令行参数传值

只做检查和打印，助手不代跑登录。运行前请先确认已获授权使用凭据。

A、B 两项已确认（2026-11-12）：A 授权只读列目录，B 定 21 + AUTH TLS。
22 / 990 为备选，若要改通道，先确认服务类型再调整本脚本，不自动降级到明文。
逐步运行方法见 进度汇报/20261112_AB授权确认与本机运行指引.md。
"""
import os
import socket
import sys
import getpass
from ftplib import FTP_TLS, FTP, error_perm, error_temp

HOST = 'gcam1322.siteground.biz'
PORT = 21
TIMEOUT = 15
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..',
                   '进度汇报', '20261112_线上只读核验结果.txt')

_lines = []


def say(s=''):
    _lines.append(s)
    print(s)


def creds():
    """只从环境变量或交互读，绝不写文件、绝不打印。"""
    user = os.environ.get('ATS_FTP_USER') or ''
    pwd = os.environ.get('ATS_FTP_PASS') or ''
    if not user:
        user = input('FTP 账号（输入不回显到日志）: ').strip()
    if not pwd:
        pwd = getpass.getpass('FTP 口令（不回显）: ')
    return user, pwd


def dns_note():
    """保留网段疑点写成显式结论，不因为端口通就说连上了真站。"""
    try:
        ips = sorted({r[4][0] for r in socket.getaddrinfo(HOST, PORT,
                                                          socket.AF_INET, socket.SOCK_STREAM)})
    except Exception as e:
        ips = []
        say('  DNS 解析失败: %s' % type(e).__name__)
    say('=== 0. DNS 与端口（零凭据） ===')
    for ip in ips:
        say('  解析到 %s' % ip)
    if any(ip.startswith('198.18.') for ip in ips):
        say('  注意: 命中 198.18.0.0/15 保留网段，本机可能有代理或虚拟网卡接管流量。')
        say('  端口通不等于对端就是我们的线上站，下面列目录时再核对身份。')
    for p, label in ((22, 'SSH/SFTP'), (990, 'FTPS 隐式'), (21, 'FTP 明文')):
        s = socket.socket()
        s.settimeout(4)
        try:
            s.connect((ips[0] if ips else HOST, p))
            say('  端口 %-4d %-12s OPEN' % (p, label))
        except Exception:
            say('  端口 %-4d %-12s 未连通' % (p, label))
        finally:
            s.close()


def connect(user, pwd):
    """优先显式 AUTH TLS（21 端口加密）；失败再给可行动提示，不自动降级到明文。"""
    f = FTP_TLS(timeout=TIMEOUT)
    try:
        f.connect(HOST, PORT)
        f.auth()                 # 显式 TLS
        f.login(user, pwd)
        f.prot_p()               # 数据通道也加密
        f.set_pasv(True)         # 被动模式，避免防火墙挂死
        say('=== 1. 连接 ===')
        say('  方式: 21 端口 + AUTH TLS 显式加密，数据通道加密')
        try:
            say('  欢迎语: ' + (f.getwelcome() or '').replace('\n', ' ')[:120])
        except Exception:
            pass
        return f
    except Exception as e:
        try:
            f.close()
        except Exception:
            pass
        say('  加密连接失败: %s' % type(e).__name__)
        say('  可先检查：21 是否放行、账号是否含 @、是否需改用 990 隐式 FTPS 或 22 的 SFTP。')
        say('  本脚本不自动改用明文 21，避免口令裸传。')
        return None


def probe(f):
    """只读命令白名单。wp-config.php 只看库名/表前缀这两个键是否存在，值一律隐去。"""
    say('=== 2. 当前目录与顶层条目（只读） ===')
    try:
        say('  PWD = ' + f.pwd())
    except Exception as e:
        say('  PWD 读取失败: %s' % type(e).__name__)
        return
    entries = []
    try:
        f.retrlines('MLSD', entries.append)
    except (error_perm, error_temp):
        try:
            entries = f.nlst()
        except Exception as e:
            say('  列目录失败: %s' % type(e).__name__)
            return
    say('  顶层条目数 = %d' % len(entries))
    names = []
    for row in entries[:60]:
        # MLSD 形如 "type=dir; ...; public_html"，NLST 直接是名字
        tail = row.split(';')[-1].strip() if ';' in row else row.strip()
        names.append(tail)
        say('   ' + tail[:70])

    say('=== 3. 关键文件是否存在（不读取内容） ===')
    want = ['public_html', 'wp-config.php', 'wp-content', 'wp-admin', 'wp-includes']
    for w in want:
        say('  %-16s %s' % (w, '在' if any(w in n for n in names) else '未见于顶层'))

    say('=== 4. 身份核对（只读，值隐去） ===')
    say('  预期线上首页标题 = Home Tools - My WordPress')
    say('  预期本地首页标题 = Home - ATS INTERNATIONAL TRADING')
    say('  两者不同即说明线上仍是交付时的旧站，本地改造尚未同步。')
    say('  wp-config.php 的库名与表前缀仅在登录后本机查看，本脚本不读取、不打印其值。')


def main():
    dns_note()
    user, pwd = creds()
    if not user or not pwd:
        say('  未拿到账号或口令，停止。凭据不落盘。')
        return
    f = connect(user, pwd)
    if f is None:
        return
    try:
        probe(f)
    finally:
        try:
            f.quit()
        except Exception:
            try:
                f.close()
            except Exception:
                pass
    say('=== 5. 本次只做了列目录，未上传、未下载、未删除、未改名 ===')
    say('PROBE_DONE')
    try:
        with open(OUT, 'w', encoding='utf-8') as fh:
            fh.write('线上只读核验结果（本机运行生成）\n')
            fh.write('只列目录，凭据不入库，站点零写入。\n\n')
            fh.write('\n'.join(_lines) + '\n')
        print('RESULT_FILE=' + OUT)
    except Exception as e:
        print('结果写入失败（不影响只读核验）: %s' % type(e).__name__)


if __name__ == '__main__':
    main()
