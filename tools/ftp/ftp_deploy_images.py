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
import csv
import time
import secrets
import subprocess
from pathlib import Path
from ftplib import FTP_TLS, error_perm, error_temp

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
WP_IMG_TPL = HERE / 'wp-img-dl-tpl.php'
JOBS_CSV = Path(os.environ.get('TEMP', '')) / 'ats_imgjobs.csv'
REMOTE_ROOT = '/atsglobalparts.com/public_html'
BASE_HTTP = 'https://atsglobalparts.com'
MODE = os.environ.get('ATS_IMG_MODE', 'dry')
LIMIT = os.environ.get('ATS_IMG_LIMIT', '')          # 冒烟测试用：只下前 N 张
PHASES = os.environ.get('ATS_IMG_PHASES', 'DG')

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


def drive(url, label, max_rounds=400):
    """反复访问直到出现完成语。空响应/403 先连试 4 次（防火墙偶尔掐），仍不通才停。"""
    empties = 0
    for i in range_rounds(max_rounds):
        time.sleep(4)   # 线上对连续请求会 403
        out = curl(url)
        lines = [l for l in out.splitlines() if l.strip()]
        tail = lines[-1][:120] if lines else '(空响应)'
        print('  [%s 第%d轮] %s' % (label, i + 1, tail))
        if out == '' or 'Not Found' in out[:40]:
            # 空响应多半是防火墙 403/掐线，不是任务死；连吃 4 次才认输
            empties += 1
            if empties < 4:
                print('    线上暂时没响应（第%d次），等 %d 秒重试' % (empties, 10 * empties))
                time.sleep(10 * empties)
                continue
            print('  连试 4 次都不响应，停。数据在断点上，重跑即续。')
            return False
        if '找不到作业单' in out or '找不到 wp-load' in out or 'Fatal error' in out or ('Warning: ' in out and ' Undefined' in out):
            print('  ' + '\n  '.join(lines[-6:]))
            return False
        empties = 0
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
    if not JOBS_CSV.exists():
        print('找不到作业单，先跑 _build_imgjobs.py:', JOBS_CSV)
        return 2
    if MODE not in ('dry', 'real'):
        print('ATS_IMG_MODE 只能是 dry/real，当前:', MODE)
        return 2

    ident = secrets.token_hex(5)
    # 冒烟测试：ATS_IMG_LIMIT=N 时，本地裁一个只含前 N 条的作业单再上传
    jobs_local = JOBS_CSV
    if LIMIT.isdigit():
        n = int(LIMIT)
        src = list(csv.reader(open(JOBS_CSV, encoding='utf-8')))
        keep = src[:1] + src[1:1 + n]
        jobs_local = Path(os.environ.get('TEMP', '')) / 'ats_imgjobs_smoke.csv'
        with open(jobs_local, 'w', encoding='utf-8', newline='') as fh:
            csv.writer(fh).writerows(keep)
        print('冒烟模式：只取前 %d 条作业 -> %s' % (n, jobs_local))

    php_local = Path(os.environ.get('TEMP', '')) / ('ats-img-%s.php' % ident)
    php_local.write_text(WP_IMG_TPL.read_text(encoding='utf-8').replace('@ID@', ident), encoding='utf-8')

    remote_php = 'ats-img-%s.php' % ident
    remote_jobs = '%s/ats-imgjobs-%s.csv' % (os.path.dirname(REMOTE_ROOT), ident)  # 站点外
    url = '%s/%s?tok=%s&act=' % (BASE_HTTP, remote_php, ident)

    print('作业单: %s (%d 条)' % (jobs_local, sum(1 for _ in open(jobs_local, encoding='utf-8')) - 1))
    print('下载器 -> %s/%s（站点内，随机名+口令）' % (REMOTE_ROOT, remote_php))
    print('作业单 -> %s（站点外，HTTP 不可达）' % remote_jobs)
    print('驱动: %s（D=下载原图, G=重建缩略图）' % PHASES)
    if MODE == 'dry':
        print('DRY 模式，到此为止。真执行: ATS_IMG_MODE=real')
        return 0

    user, pwd = creds()
    print('1) 连 FTP，查重名')
    f = connect(user, pwd)
    names = names_in(f, REMOTE_ROOT)
    if remote_php in names:
        print('   随机名撞车，中止'); return 3
    try:
        if os.path.basename(remote_jobs) in names_in(f, os.path.dirname(REMOTE_ROOT)):
            print('   站点外同名作业单已存在，中止'); return 3
    except Exception as e:
        print('   站点外列目录失败（%s），继续' % str(e)[:50])
    print('2) 上传作业单 + 下载器')
    t0 = time.time()
    with open(jobs_local, 'rb') as fh:
        f.storbinary('STOR ' + remote_jobs, fh, blocksize=65536)
    f.cwd(REMOTE_ROOT)
    with open(php_local, 'rb') as fh:
        f.storbinary('STOR ' + remote_php, fh, blocksize=65536)
    print('   上传完成，用时 %d 秒' % (time.time() - t0))
    try:
        f.quit()
    except Exception:
        pass
    php_local.unlink(missing_ok=True)

    rc = 0
    if 'D' in PHASES:
        print('3) 驱动下载（服务器自拉原图，几分钟到十几分钟）')
        if not drive(url + 'D', 'D'):
            print('   下载中断，去上面看原因')
            return 4
    if 'G' in PHASES:
        print('4) 驱动缩略图重建（GD 出各尺寸）')
        if not drive(url + 'G', 'G'):
            print('   重建中断')
            rc = 5
    print('IMG_STEP_DONE 下载器地址（验收后删）: %s&act=G' % url)
    return rc


if __name__ == '__main__':
    raise SystemExit(main())
