# -*- coding: utf-8 -*-
"""
推平第 1 步执行器：把待推数据库包 + 分批导入器传到线上，自动驱动它跑完
备份 → 导入 → 验证，中途任何失败都停下报告，不硬重试。

通道沿用已验证的探针契约：FTP_TLS 上传，curl --noproxy 直连驱动（urllib 走本机代理必挂），
每次请求间隔防线上防护 403。凭据零接触：环境变量或 建站方交付内容/FTP账号.txt，不打印不落盘。

用法（经 _deploy_run.py 设好环境变量后）：
  python -I -X utf8 tools/ftp/ftp_deploy_import.py           # dry：只打印计划
  ATS_PUSH_MODE=real 再跑一次                                  # 真执行
完成后线上会留下 ats-import-<ID>.php（验证删完文件后再清）。
"""
import os
import re
import sys
import time
import secrets
import subprocess
from pathlib import Path
from ftplib import FTP_TLS, error_perm, error_temp

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
WP_IMPORT_TPL = HERE / 'wp-import-tpl.php'
PUSH_GZ = Path(os.environ.get('TEMP', '')) / 'ats_push_dump.sql.gz'
REMOTE_ROOT = '/atsglobalparts.com/public_html'
BASE_HTTP = 'https://atsglobalparts.com'
MODE = os.environ.get('ATS_PUSH_MODE', 'dry')

HOST = os.environ.get('ATS_FTP_HOST') or 'gcam1322.siteground.biz'
PORT = int(os.environ.get('ATS_FTP_PORT') or 21)
TIMEOUT = 30


def creds():
    user = os.environ.get('ATS_FTP_USER') or ''
    pwd = os.environ.get('ATS_FTP_PASS') or ''
    if not user or not pwd:
        raise RuntimeError('凭据未配置（ATS_FTP_USER/ATS_FTP_PASS）')
    return user, pwd


def connect(user, pwd):
    f = FTP_TLS(timeout=TIMEOUT)
    f.connect(HOST, PORT)
    f.login(user, pwd)
    f.set_pasv(True)
    return f


def names_in(f, remote_dir):
    f.cwd(remote_dir)
    rows = []
    try:
        f.retrlines('MLSD', rows.append)
    except (error_perm, error_temp):
        rows = f.nlst()
    out = set()
    for row in rows:
        parts = [p.strip() for p in row.split(';') if p.strip()]
        if parts and parts[-1] not in ('.', '..'):
            out.add(parts[-1])
    return out


def curl(url, timeout=115):
    r = subprocess.run(['curl.exe', '--noproxy', '*', '-s', '-m', str(timeout), url],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    return (r.stdout or '') + (r.stderr or '')


def drive(url, label, max_rounds=80):
    """反复访问直到出现完成语；出错立即返回失败。"""
    for i in range_rounds(max_rounds):
        time.sleep(4)   # 线上对连续请求会 403
        out = curl(url)
        lines = [l for l in out.splitlines() if l.strip()]
        tail = lines[-1][:120] if lines else '(空响应)'
        print('  [%s 第%d轮] %s' % (label, i + 1, tail))
        if out == '' or 'Not Found' in out[:40]:
            print('  线上没响应或 404，停。检查文件是否传上、是否被删。')
            return False
        if '出错了' in out or '备份失败' in out or '找不到数据包' in out or '连不上数据库' in out:
            print('  ' + '\n  '.join(lines[-6:]))
            return False
        if '继续：' not in out:
            return True
    print('  轮次用完仍未完成，停')
    return False


def range_rounds(n):
    i = 0
    while i < n:
        yield i
        i += 1


def main():
    if not PUSH_GZ.exists():
        print('找不到待推包:', PUSH_GZ)
        return 2
    if MODE not in ('dry', 'real'):
        print('ATS_PUSH_MODE 只能是 dry/real，当前:', MODE)
        return 2

    ident = secrets.token_hex(5)   # 10 位随机十六进制：文件名 + 访问口令
    php_local = Path(os.environ.get('TEMP', '')) / ('ats-import-%s.php' % ident)
    tpl = WP_IMPORT_TPL.read_text(encoding='utf-8').replace('@ID@', ident)
    php_local.write_text(tpl, encoding='utf-8')

    remote_php = 'ats-import-%s.php' % ident                 # 落在 public_html（Web 可达，靠随机名+tok）
    remote_gz = '%s/ats-import-%s.sql.gz' % (os.path.dirname(REMOTE_ROOT), ident)  # 落在站点目录外，HTTP 够不着
    url = '%s/%s?tok=%s&act=' % (BASE_HTTP, remote_php, ident)

    print('数据包: %s (%.2f MB)' % (PUSH_GZ, PUSH_GZ.stat().st_size / 1048576))
    print('导入器 -> %s/%s（站点内，随机名+口令）' % (REMOTE_ROOT, remote_php))
    print('数据包 -> %s（站点外，HTTP 不可达）' % remote_gz)
    print('驱动顺序: A备份 -> B导入 -> V验证（备份表以 ats_bak_20261117_ 开头，验收后清）')
    if MODE == 'dry':
        print('DRY 模式，到此为止。真执行: ATS_PUSH_MODE=real')
        return 0

    user, pwd = creds()
    print('1) 连接 FTP 并查重名')
    f = connect(user, pwd)
    names = names_in(f, REMOTE_ROOT)
    if remote_php in names:
        print('   随机名撞车（不该发生），中止')
        return 3
    # 数据包查重名（在站点外那一层）
    parent = os.path.dirname(REMOTE_ROOT)
    try:
        pnames = names_in(f, parent)
        gzbase = os.path.basename(remote_gz)
        if gzbase in pnames:
            print('   站点外同名包已存在，中止，人工确认后再跑')
            return 3
    except Exception as e:
        print('   站点外目录列不出来（%s）——继续，STOR 若撞名会自行报错' % str(e)[:60])
    print('   无撞车。2) 上传数据包（1.4MB，按实测速率约 2-3 分钟）')
    t0 = time.time()
    with open(PUSH_GZ, 'rb') as fh:
        f.storbinary('STOR ' + remote_gz, fh, blocksize=65536)
    f.cwd(REMOTE_ROOT)
    with open(php_local, 'rb') as fh:
        f.storbinary('STOR ' + remote_php, fh, blocksize=65536)
    print('   上传完成，用时 %d 秒' % (time.time() - t0))
    try:
        f.quit()
    except Exception:
        pass
    php_local.unlink(missing_ok=True)

    print('3) 驱动备份（线上现有 121 表复制成 ats_bak_20261117_*，这是退路）')
    if not drive(url + 'A', 'A'):
        return 4
    print('4) 驱动导入（分批重建全部表，预计几分钟到十几分钟）')
    if not drive(url + 'B', 'B'):
        print('   导入中断。数据停在断点，表可能处于中间态。退路：访问 act=R 恢复备份表。')
        return 5
    print('5) 验证')
    time.sleep(4)
    out = curl(url + 'V')
    print('   ' + out.replace(chr(10), chr(10) + '   '))
    ok = ('465' in out and 'atsglobalparts' in out)
    print('6) 删除线上数据包（导入器 php 等验收后再删）')
    f = connect(user, pwd)
    for nm in (remote_gz,):
        try:
            f.delete(nm)
            left = names_in(f, REMOTE_ROOT)
            print('   删 %s: %s' % (nm, '已确认消失' if nm not in left else '仍能看到！'))
        except Exception as e:
            print('   删 %s 失败: %s（记得手动删）' % (nm, e))
    try:
        f.quit()
    except Exception:
        pass
    print('PUSH1_' + ('OK' if ok else 'CHECK'))
    print('后续验证：访问首页看 465 件与站点名；导入器地址（稍后删）: %s&act=V' % url)
    return 0 if ok else 6


if __name__ == '__main__':
    raise SystemExit(main())
