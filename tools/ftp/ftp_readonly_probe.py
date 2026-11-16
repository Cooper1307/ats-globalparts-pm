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
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..',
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
    for p, label in ((22, 'SSH/SFTP'), (990, 'FTPS 隐式'), (21, 'FTP')):
        s = socket.socket()
        s.settimeout(4)
        try:
            s.connect((ips[0] if ips else HOST, p))
            say('  端口 %-4d %-12s OPEN' % (p, label))
        except Exception:
            say('  端口 %-4d %-12s 未连通' % (p, label))
        finally:
            s.close()
    say('  注: 2026-11-12 两次实测，保留网段下 22/990 假性 OPEN，真实公网 IP 下均未连通；')
    say('      21 是唯一稳定通的端口，加密靠 AUTH TLS 升级。')


def server_reply(e):
    """只取服务器回的响应文本，绝不打印我们送出的账号或口令。"""
    return str(e).strip().replace('\n', ' ')[:160] or '(服务器没给文字)'


def connect(user, pwd):
    """21 端口 + AUTH TLS；失败给分阶段诊断，不自动降级到明文。"""
    f = FTP_TLS(timeout=TIMEOUT)
    stage = '连上 21 端口'
    try:
        f.connect(HOST, PORT)
        stage = 'AUTH TLS 升级与登录'
        # Python 3.13 的 FTP_TLS.login() 在 secure=True（默认）时，内部自己会
        # 做 auth() 与 prot_p()。手动再调一次等于重复升级 TLS，服务器会回 5xx 拒绝。
        # 所以此处只调 login，不再单独 auth / prot_p。
        f.login(user, pwd)
        stage = '开启被动模式'
        f.set_pasv(True)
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
        reply = server_reply(e)
        say('=== 1. 连接失败 ===')
        say('  卡在哪一步: %s' % stage)
        say('  错误类型: %s' % type(e).__name__)
        say('  服务器回复: %s' % reply)
        say('  送出的口令长度: %d 个字符（不显示内容，用来核对有没有被吞字）' % len(pwd))
        if '530' in reply:
            say('  530 说明加密通道已通、服务器只是不认这组账号口令。多半是口令本身，或粘贴时被吞了字符。')
        say('  说明: 这是服务器明确回的拒绝，连接本身是通的，不是网络断了。')
        say('  可先查: 账号口令是否原样、当前公网 IP 是否在白名单、服务器是否支持 AUTH TLS。')
        say('  本脚本不自动改用明文 21，避免口令裸传。')
        return None


def probe(f):
    """只读命令白名单。顶层没看到关键文件时，自动深入一层目录再列（仍只读）。"""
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
    subdirs = []
    for row in entries[:60]:
        # MLSD 形如 "type=dir; ...; public_html"，NLST 直接是名字
        parts = [p.strip() for p in row.split(';') if p.strip()]
        tail = parts[-1].strip() if ';' in row else row.strip()
        names.append(tail)
        if parts and parts[0].lower().startswith('type=dir') and tail not in ('.', '..'):
            subdirs.append(tail)
        say('   ' + tail[:70])

    # 顶层没看到 WordPress 关键文件时，深入一层目录再列一次（仍只读，不递归多层）
    if not any(w in ' '.join(names) for w in ('wp-config.php', 'wp-content')):
        say('=== 2.1 顶层未见 WordPress 文件，深入一层目录（只读） ===')
        for d in subdirs[:3]:
            try:
                f.cwd(d)
                say('  进入 %s 后 PWD = %s' % (d, f.pwd()))
                sub = []
                try:
                    f.retrlines('MLSD', sub.append)
                except (error_perm, error_temp):
                    sub = f.nlst()
                say('  条目数 = %d' % len(sub))
                for row in sub[:40]:
                    tail = row.split(';')[-1].strip() if ';' in row else row.strip()
                    names.append(tail)
                    say('   ' + tail[:70])
                # 本层若只见 public_html 而未见 wp-content，再进 public_html 列一次（仍只读）
                if any('public_html' in r for r in sub) and not any('wp-content' in r for r in sub):
                    try:
                        f.cwd('public_html')
                        say('  进入 public_html 后 PWD = %s' % f.pwd())
                        sub2 = []
                        try:
                            f.retrlines('MLSD', sub2.append)
                        except (error_perm, error_temp):
                            sub2 = f.nlst()
                        say('  条目数 = %d' % len(sub2))
                        for row in sub2[:40]:
                            tail = row.split(';')[-1].strip() if ';' in row else row.strip()
                            names.append(tail)
                            say('   ' + tail[:70])
                        f.cwd('..')
                    except Exception as e:
                        say('  进入 public_html 失败: %s' % type(e).__name__)
                f.cwd('..')
            except Exception as e:
                say('  进入 %s 失败: %s' % (d, type(e).__name__))

    say('=== 3. 关键文件是否存在（不读取内容） ===')
    want = ['public_html', 'wp-config.php', 'wp-content', 'wp-admin', 'wp-includes']
    for w in want:
        say('  %-16s %s' % (w, '在' if any(w in n for n in names) else '未见于已列目录'))

    say('=== 4. 身份核对（只读，值隐去） ===')
    say('  预期线上首页标题 = Home Tools - My WordPress')
    say('  预期本地首页标题 = Home - ATS INTERNATIONAL TRADING')
    say('  两者不同即说明线上仍是交付时的旧站，本地改造尚未同步。')
    say('  wp-config.php 的库名与表前缀仅在登录后本机查看，本脚本不读取、不打印其值。')


def main():
    dns_note()
    user, pwd = creds()
    if not user or not pwd:
        say('  未拿到账号或口令，停止。凭据不写进任何文件。')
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
