# -*- coding: utf-8 -*-
"""
线上试传与立刻退回：只新增一个静态小文件，确认生效后同一进程内立刻删掉。

这是项目至今唯一一次线上写入，改动面压到最小：
  1. 上传前用 MLSD 确认同名文件不存在，存在就换名字重试一次，仍存在就停，绝不覆盖
  2. 文件内容只有一行纯文本，不含任何凭据、业务数据或链接
  3. 传完用 HTTP GET 验 200 且内容一致；HTTP 不通时用 FTP SIZE / MLSD 作第二证据，如实标注
  4. 同一连接、同一进程内立刻 DELE，再验 404 且 MLSD 里消失
  5. 最后复验首页 200 且标题仍是 Home Tools - My WordPress，证明别的页面没坏
  6. 任何一步失败都打印清理指引与文件全路径，不留悬挂文件

硬规矩：
- 凭据零接触：只从环境变量 ATS_FTP_USER / ATS_FTP_PASS 或 getpass 读，
  不写文件、不打印、不进命令行参数、不进 git。
- 通道 21 + AUTH TLS，Python 3.13 的 login() 内部自己升级 TLS，不手动再 auth/prot_p。
- 只发 STOR / DELE 两个写命令，外加 MLSD / SIZE / NOOP 读命令。
  不建目录、不改名、不覆盖、不传任何其它文件、不碰数据库。

用法（PowerShell）：
  $env:ATS_FTP_USER = '...'; $env:ATS_FTP_PASS = '...'
  $env:ATS_PROBE_MODE = 'dry'    # 只打印将做什么，不登录不写入
  python tools\\ftp_probe_upload.py
  $env:ATS_PROBE_MODE = 'real'   # 真传、验、删、验消失
  python tools\\ftp_probe_upload.py

结果写 进度汇报/20261113_试传与退回记录.md 用到的证据文件：
  C:/Users/Lenovo/AppData/Local/Temp/ats_probe_result.txt
"""
import os
import io
import re
import ssl
import time
import getpass
import urllib.request
from ftplib import FTP_TLS, error_perm, error_temp

HOST = 'gcam1322.siteground.biz'
PORT = 21
TIMEOUT = 25
REMOTE_ROOT = '/atsglobalparts.com/public_html'
BASE_HTTP = 'https://atsglobalparts.com'
MODE = os.environ.get('ATS_PROBE_MODE', 'dry')
OUT = r'C:\Users\Lenovo\AppData\Local\Temp\ats_probe_result.txt'

# 文件名带日期，内容一行纯文本，不含凭据与业务数据
NAME = 'ats-probe-20261113.txt'
CONTENT = 'ATS upload probe 2026-11-13 - safe to delete\n'
EXPECT_TITLE = 'Home Tools - My WordPress'

_lines = []
_uploaded = False
_active_name = NAME


def say(s=''):
    _lines.append(str(s))
    print(s)


def flush():
    try:
        with open(OUT, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(_lines) + '\n')
    except Exception:
        pass


def creds():
    user = os.environ.get('ATS_FTP_USER') or ''
    pwd = os.environ.get('ATS_FTP_PASS') or ''
    if not user:
        user = input('FTP 账号: ').strip()
    if not pwd:
        pwd = getpass.getpass('FTP 口令（不回显）: ')
    return user, pwd


def server_reply(e):
    return str(e).strip().replace('\n', ' ')[:160] or '(服务器没给文字)'


def connect(user, pwd):
    f = FTP_TLS(timeout=TIMEOUT)
    try:
        f.connect(HOST, PORT)
        f.login(user, pwd)          # 内部自己 auth + prot_p，不手动再调
        f.set_pasv(True)
        return f
    except Exception:
        try:
            f.close()
        except Exception:
            pass
        raise


def mlsd_names(f, remote_dir):
    """列目录取文件名集合，只取名字不打印任何敏感值。"""
    try:
        f.cwd(remote_dir)
    except Exception as e:
        say('  列目录失败 %s: %s' % (remote_dir, server_reply(e)))
        return None
    rows = []
    try:
        f.retrlines('MLSD', rows.append)
    except (error_perm, error_temp):
        try:
            rows = f.nlst()
        except Exception as e:
            say('  MLSD 与 NLST 都失败: %s' % server_reply(e))
            return None
    names = set()
    for row in rows:
        parts = [p.strip() for p in row.split(';') if p.strip()]
        if not parts:
            continue
        n = parts[-1]
        if n not in ('.', '..') and n:
            names.add(n)
    return names


def size_of(f, remote_path):
    try:
        n = f.size(remote_path)
        return None if n is None else int(n)
    except Exception:
        return None


def http_get(path, timeout=25):
    """只读访问线上页面。本机代理可能拦截，失败如实返回。"""
    url = BASE_HTTP + path
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'ATS-probe/1.0'})
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            return r.status, r.read().decode('utf-8', 'replace')
    except Exception as e:
        return 0, '%s: %s' % (type(e).__name__, str(e)[:100])


def cleanup_hint(f, name):
    """打印人工清理指引，绝不说「已经清干净了」。"""
    say()
    say('=== 需要人工清理 ===')
    say('  文件全路径 = %s/%s' % (REMOTE_ROOT, name))
    say('  清理办法 = 登录 FTP 删除该文件，或用本脚本 real 模式重跑（会先查同名）')
    if f is not None:
        try:
            say('  本次尝试自动删除: ' + str(f.delete(name))[:80])
            say('  请以「验消失」的结果为准，不要只看这条回复')
        except Exception as e:
            say('  自动删除失败: %s %s' % (type(e).__name__, server_reply(e)))


def main():
    global _uploaded, _active_name
    if MODE not in ('dry', 'real'):
        say('ATS_PROBE_MODE 只能是 dry 或 real，收到: ' + MODE)
        flush()
        return 2
    say('MODE=' + MODE)
    say('网页根 = ' + REMOTE_ROOT)
    say('试传文件名 = ' + NAME)
    say('内容长度 = %d 字节（一行纯文本，无凭据无业务数据）' % len(CONTENT.encode('utf-8')))

    if MODE == 'dry':
        say('DRY：只打印计划，不登录、不上传、不删除')
        say('  计划 = MLSD 查同名 → STOR 上传 → HTTP/SIZE 验生效 → DELE 删除 → 验消失 → 复验首页')
        say('DRY_DONE')
        flush()
        return 0

    user, pwd = creds()
    if not user or not pwd:
        say('  未拿到账号或口令，停止。凭据不写进任何文件。')
        flush()
        return 3

    f = None
    try:
        f = connect(user, pwd)
        say('=== 1. 连接 ===')
        say('  21 + AUTH TLS 登录成功（口令不显示）')

        # 身份再核一次，连错站就停
        try:
            f.cwd(REMOTE_ROOT)
            names = mlsd_names(f, REMOTE_ROOT)
        except Exception as e:
            say('  进不了网页根，停止: %s' % server_reply(e))
            flush()
            return 4
        if names is None:
            say('  列不了目录，停止')
            flush()
            return 4
        has_wp = all(x in names for x in ('wp-config.php', 'wp-content', 'wp-admin'))
        say('  身份核对: wp-config.php/wp-content/wp-admin 齐全 = %s' % has_wp)
        if not has_wp:
            say('  目录不像我们的线上站，停止，不传任何东西')
            flush()
            return 4

        # 同名检查，绝不覆盖
        target = NAME
        if target in names:
            say('  同名文件已存在，换名字重试一次')
            target = 'ats-probe-20261113-2.txt'
            _active_name = target
            if target in names:
                say('  换名后仍存在，停止，绝不覆盖')
                flush()
                return 5
        say('=== 2. 上传前 ===')
        say('  同名文件存在 = 否，允许新增')

        # 上传
        say('=== 3. 上传 ===')
        try:
            f.storbinary('STOR ' + target, io.BytesIO(CONTENT.encode('utf-8')))
            _uploaded = True
            say('  STOR 完成，文件 = %s/%s' % (REMOTE_ROOT, target))
        except Exception as e:
            say('  上传失败: %s %s' % (type(e).__name__, server_reply(e)))
            say('  没有文件被改动，任务结束')
            flush()
            return 6

        # 验生效：HTTP 优先，FTP SIZE 作兜底
        say('=== 4. 验生效 ===')
        code, body = http_get('/' + target)
        http_ok = (code == 200 and body.strip() == CONTENT.strip())
        say('  HTTP 状态 = %d  内容一致 = %s' % (code, http_ok))
        if code == 0:
            say('  HTTP 没走通（本机代理可能拦截）: ' + body[:100])
        rsize = size_of(f, REMOTE_ROOT + '/' + target)
        say('  FTP SIZE = %s（期望 %d）' % (rsize, len(CONTENT.encode('utf-8'))))
        ftp_ok = (rsize == len(CONTENT.encode('utf-8')))
        names_after = mlsd_names(f, REMOTE_ROOT)
        in_list = bool(names_after and target in names_after)
        say('  MLSD 里出现 = %s' % in_list)
        if not (http_ok or (ftp_ok and in_list)):
            say('  两种证据都没确认生效，仍执行删除，不谎称验过')

        # 立刻删除，同一连接同一进程
        say('=== 5. 立刻删除 ===')
        try:
            f.delete(target)
            say('  DELE 已发')
            _uploaded = False
        except Exception as e:
            say('  删除失败: %s %s' % (type(e).__name__, server_reply(e)))
            cleanup_hint(f, target)
            flush()
            return 7

        # 验消失
        say('=== 6. 验消失 ===')
        code2, _ = http_get('/' + target)
        say('  删除后 HTTP 状态 = %d（期望 404 或不可达）' % code2)
        names_end = mlsd_names(f, REMOTE_ROOT)
        gone = bool(names_end is not None and target not in names_end)
        say('  MLSD 里已无该文件 = %s' % gone)
        if names_end is None:
            say('  列目录没成功，消失未完全确认，需人工复核')

        # 别处没坏
        say('=== 7. 复验别的页面 ===')
        code3, home = http_get('/', timeout=35)
        title_ok = EXPECT_TITLE in home
        say('  首页 HTTP 状态 = %d' % code3)
        say('  标题仍是 Home Tools - My WordPress = %s' % title_ok)

        ok = gone and (code2 in (0, 403, 404))
        say()
        if ok:
            say('PROBE_REVERT_PASS：文件已删、目录里已无、线上回到试传前的样子')
        else:
            say('PROBE_REVERT_UNCERTAIN：删除已发，但消失证据不齐，按下面指引人工复核')
            say('  文件全路径 = %s/%s' % (REMOTE_ROOT, target))
            say('  清理办法 = 登录 FTP 删除同名文件，再 MLSD 复核')
        flush()
        return 0 if ok else 8
    except Exception as e:
        say('=== 连接或流程异常 ===')
        say('  %s %s' % (type(e).__name__, server_reply(e)))
        if _uploaded:
            cleanup_hint(f, _active_name)
        else:
            say('  未上传任何文件，线上无改动')
        flush()
        return 9
    finally:
        if f is not None:
            try:
                if _uploaded:
                    say()
                    say('=== 进程收尾时文件仍标记为已上传，最后再尝试删除 ===')
                    try:
                        f.delete(_active_name)
                        say('  收尾删除已发，请按结果文件复核')
                    except Exception as e2:
                        say('  收尾删除失败: %s %s' % (type(e2).__name__, server_reply(e2)))
                        say('  需人工删除 %s/%s' % (REMOTE_ROOT, _active_name))
                f.quit()
            except Exception:
                try:
                    f.close()
                except Exception:
                    pass
        flush()


if __name__ == '__main__':
    raise SystemExit(main() or 0)
