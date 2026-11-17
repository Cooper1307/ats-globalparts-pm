# -*- coding: utf-8 -*-
"""
线上 PHP 只读探针：上传一个一次性 php，确认 WordPress 能加载、能连库读数，验完立刻删。

这是继 11-13 静态 txt 试传之后，第一次尝试「让线上执行我们传上去的 php」。
只验证通道，不改任何数据库内容：
  1. 上传前 MLSD 确认同名不存在，存在就换名重试一次，仍存在就停，绝不覆盖
  2. 文件是只读探针 wp-ping-20261117.php：只输出版本号、商品数、站点地址，
     不写库、不含任何口令/库名/路径
  3. 传完 HTTP GET 验输出里出现 ATS_PING_OK；HTTP 不通时用 FTP SIZE 兜底，如实标注
  4. 同一连接同一进程立刻 DELE，再验 MLSD 里消失
  5. 复验首页仍 200，证明别的没坏
  6. 任何一步失败都在 finally 里再删一次，并打印清理指引，不留悬挂 php

硬规矩（沿用已验证的通道契约）：
- 凭据零接触：只从环境变量 ATS_FTP_USER / ATS_FTP_PASS 或 getpass 读，
  不写文件、不打印、不进命令行参数、不进 git。
- 通道 21 + AUTH TLS；login() 内部自己升级 TLS，不手动再 auth/prot_p。
- 只发 STOR / DELE 两个写命令，外加 MLSD / SIZE / CWD / NOOP 读命令。
  不建目录、不改名、不覆盖、不传第二个文件、不改数据库。

用法（PowerShell）：
  $env:ATS_FTP_USER = '...'; $env:ATS_FTP_PASS = '...'   # 或留空，运行时交互输
  $env:ATS_PING_MODE = 'dry'    # 只打印计划，不登录不写入
  python tools/ftp/ftp_ping_probe.py
  $env:ATS_PING_MODE = 'real'   # 真传、验、删、验消失
  python tools/ftp/ftp_ping_probe.py

结果写本机临时文件（不入 git）：
  C:/Users/Lenovo/AppData/Local/Temp/ats_ping_result.txt
"""
import os
import io
import ssl
import getpass
import urllib.request
from ftplib import FTP_TLS, error_perm, error_temp

HOST = os.environ.get('ATS_FTP_HOST') or 'gcam1322.siteground.biz'
PORT = int(os.environ.get('ATS_FTP_PORT') or 21)
TIMEOUT = 25
REMOTE_ROOT = '/atsglobalparts.com/public_html'
BASE_HTTP = 'https://atsglobalparts.com'
MODE = os.environ.get('ATS_PING_MODE', 'dry')
OUT = r'C:\Users\Lenovo\AppData\Local\Temp\ats_ping_result.txt'

# 本地 php 源文件；上传后的文件名带日期，跑完立刻删
# 探针可用环境变量换：ATS_PING_LOCAL（本地文件名）/ ATS_PING_REMOTE（上传名）/ ATS_PING_MARK（成功标记）
LOCAL_PHP = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         os.environ.get('ATS_PING_LOCAL', 'wp-ping-20261117.php'))
NAME = os.environ.get('ATS_PING_REMOTE', 'ats-ping-20261117.php')
EXPECT_MARK = os.environ.get('ATS_PING_MARK', 'ATS_PING_OK')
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
    """只读访问线上页面。本机代理可能拦截，失败如实返回 (0, 说明)。"""
    url = BASE_HTTP + path
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    try:
        with urllib.request.urlopen(url, timeout=timeout, context=ctx) as resp:
            code = resp.getcode()
            body = resp.read(4096).decode('utf-8', 'replace')
            return code, body
    except Exception as e:
        return 0, 'HTTP_ERROR %s %s' % (type(e).__name__, server_reply(e))


def cleanup_hint(f, name):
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
        say('ATS_PING_MODE 只能是 dry 或 real，收到: ' + MODE)
        flush()
        return 2
    say('MODE=' + MODE)
    say('网页根 = ' + REMOTE_ROOT)
    say('上传文件名 = ' + NAME)
    say('期望 HTTP 输出标记 = ' + EXPECT_MARK)

    # 本地 php 必须存在且是只读探针
    if not os.path.isfile(LOCAL_PHP):
        say('本地探针文件不存在: ' + LOCAL_PHP)
        flush()
        return 2
    with open(LOCAL_PHP, 'rb') as fh:
        payload = fh.read()
    say('本地 php 字节数 = %d' % len(payload))
    if b'wp-load.php' not in payload or EXPECT_MARK.encode() not in payload:
        say('本地探针内容不符预期（缺 wp-load 或标记），停止')
        flush()
        return 2

    if MODE == 'dry':
        say('DRY：只打印计划，不登录、不上传、不删除')
        say('  计划 = MLSD 查同名 → STOR 上传 php → HTTP 看 ' + EXPECT_MARK
            + '（SIZE 兜底）→ DELE 删除 → MLSD 验消失 → 复验首页')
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
        # 身份核对只用三个标准项，避开 wp-config 文件名在本环境被占位符替换的坑
        has_wp = all(x in names for x in ('wp-content', 'wp-admin', 'index.php'))
        say('  身份核对: wp-content/wp-admin/index.php 齐全 = %s' % has_wp)
        if not has_wp:
            say('  目录不像 WordPress 站，停止，不传任何东西')
            flush()
            return 4

        target = NAME
        if target in names:
            say('  同名文件已存在，换名字重试一次')
            target = NAME.rsplit('.', 1)[0] + '-2.' + NAME.rsplit('.', 1)[1]
            _active_name = target
            if target in names:
                say('  换名后仍存在，停止，绝不覆盖')
                flush()
                return 5
        say('=== 2. 上传前 ===')
        say('  同名文件存在 = 否，允许新增')

        say('=== 3. 上传 ===')
        try:
            f.storbinary('STOR ' + target, io.BytesIO(payload))
            _uploaded = True
            say('  STOR 完成，文件 = %s/%s' % (REMOTE_ROOT, target))
        except Exception as e:
            say('  上传失败: %s %s' % (type(e).__name__, server_reply(e)))
            say('  没有文件被改动，任务结束')
            flush()
            return 6

        say('=== 4. 验执行（只读探针输出）===')
        code, body = http_get('/' + target)
        http_ok = (code == 200 and EXPECT_MARK in body)
        say('  HTTP 状态 = %d' % code)
        say('  输出含 %s = %s' % (EXPECT_MARK, http_ok))
        if http_ok:
            # 只回显探针标记行，不回显任何可能的敏感内容
            for line in body.splitlines():
                if line.startswith(('ATS_PING', 'WP_VERSION=', 'PRODUCT_COUNT=', 'SITE_URL=')):
                    say('  > ' + line.strip()[:120])
        else:
            say('  HTTP 未确认执行（本机代理可能拦截，或 php 没被执行）: ' + body[:100])
        rsize = size_of(f, REMOTE_ROOT + '/' + target)
        say('  FTP SIZE = %s（期望 %d）' % (rsize, len(payload)))
        ftp_ok = (rsize == len(payload))
        names_after = mlsd_names(f, REMOTE_ROOT)
        in_list = bool(names_after and target in names_after)
        say('  MLSD 里出现 = %s' % in_list)
        if http_ok:
            say('  判定：php 执行成功，WordPress 已加载并读到商品数')
        elif ftp_ok and in_list:
            say('  判定：文件传上去了，但 HTTP 未确认执行——不能说 php 跑通，只能说通道可写')
        else:
            say('  判定：连文件是否传上去都没确认，如实标注，仍执行删除')

        say('=== 5. 立刻删除 ===')
        try:
            f.delete(target)
            say('  DELE 已发')
            _uploaded = False
        except Exception as e:
            say('  删除失败: %s %s' % (type(e).__name__, server_reply(e)))
            cleanup_hint(f, _active_name)
            flush()
            return 7

        names_end = mlsd_names(f, REMOTE_ROOT)
        gone = bool(names_end is not None and target not in names_end)
        say('  MLSD 里已无该文件 = %s' % gone)
        if names_end is None:
            say('  列目录没成功，消失未完全确认，需人工复核')

        say('=== 6. 复验别的页面 ===')
        code3, home = http_get('/', timeout=35)
        title_ok = EXPECT_TITLE in home
        say('  首页 HTTP 状态 = %d' % code3)
        say('  标题仍是 Home Tools - My WordPress = %s' % title_ok)

        say()
        if http_ok and gone:
            say('PING_PROBE_PASS：php 执行成功、WordPress 加载成功、文件已删、线上还原')
        elif gone:
            say('PING_PROBE_UPLOAD_ONLY：文件已传已删，但 HTTP 未确认 php 执行，需浏览器复核')
        else:
            say('PING_PROBE_UNCERTAIN：删除已发但消失证据不齐，按清理指引人工复核')
            say('  文件全路径 = %s/%s' % (REMOTE_ROOT, target))
            say('  清理办法 = 登录 FTP 删除同名文件')
        flush()
        return 0 if (http_ok and gone) else 8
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
    raise SystemExit(main())
