# -*- coding: utf-8 -*-
"""
把本机才有的文件传线上（第 3 步文件 + 第 2 步补传单）：
  - 固定清单：mu-plugins/ats-inquiry-button.php（询价按钮）
  - 补传单 ats_img_ftp.txt 里的 447 张自制图（logo/banner/无源图）

逐文件：先 SIZE 查线上是否已有且大小一致 → 有就跳过（可反复重跑）；缺或大小不符才 STOR。
凭据零接触：环境变量 ATS_FTP_USER/PASS/HOST/PORT 或 FTP账号.txt，不打印不落盘。

用法（环境变量模式=测试）：
  ATS_FTP_MODE=list  只看计划不传
  ATS_FTP_MODE=part  只传 mu-plugin + 补传单前 3 张（验证链路）
  ATS_FTP_MODE=full  全量
前置：本机站点跑着（读 wp-config 拿库口令，用只读查询列 447 张的准确路径由补传单提供，
     本脚本不查库——补传单已是 _build_imgjobs.py 离线算好的结果）。
"""
import os
import sys
import time
from pathlib import Path
from ftplib import FTP_TLS, error_perm, error_temp

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
CRED_FILE = ROOT / '建站方交付内容' / 'FTP账号.txt'
SITE_LOCAL = Path('D:/ats-site/public_html')
UPLOADS_LOCAL = SITE_LOCAL / 'wp-content/uploads'
FTPLIST = Path(os.environ.get('TEMP', '')) / 'ats_img_ftp.txt'
MODE = os.environ.get('ATS_FTP_MODE', 'list')

MUPRO = 'wp-content/mu-plugins/ats-inquiry-button.php'     # 相对 public_html
REMOTE_ROOT = '/atsglobalparts.com/public_html'
HOST = os.environ.get('ATS_FTP_HOST') or 'gcam1322.siteground.biz'
PORT = int(os.environ.get('ATS_FTP_PORT') or 21)


def creds():
    user = os.environ.get('ATS_FTP_USER') or ''
    pwd = os.environ.get('ATS_FTP_PASS') or ''
    return user, pwd


def connect():
    user, pwd = creds()
    if not user or not pwd:
        raise RuntimeError('凭据未配置（ATS_FTP_USER/ATS_FTP_PASS）')
    f = FTP_TLS(timeout=60)
    f.connect(HOST, PORT)
    f.login(user, pwd)
    f.set_pasv(True)
    return f


def remote_size(f, path):
    """线上文件大小；不存在/取不到返回 None。"""
    try:
        return f.size(path)
    except (error_perm, error_temp, OSError):
        return None


def ensure_dirs(f, relpath):
    """逐级 CWD + MKD 建出 relpath 的目录（已存在就忽略）。"""
    parts = relpath.split('/')[:-1]
    for p in parts:
        if not p:
            continue
        try:
            f.cwd(p)
        except error_perm:
            try:
                f.mkd(p)
            except (error_perm, error_temp):
                pass   # 已存在（服务器报 550）也走这里，下面重试 CWD
            f.cwd(p)


def upload_one(f, local_rel, verbose=True):
    lp = SITE_LOCAL / local_rel
    if not lp.is_file():
        return ('缺本机文件', 0)
    rp = REMOTE_ROOT + '/' + local_rel
    lsz = lp.stat().st_size
    rsz = remote_size(f, rp)
    if rsz == lsz:
        return ('跳过(已同)', lsz)
    f.cwd(REMOTE_ROOT)
    ensure_dirs(f, local_rel)
    with open(lp, 'rb') as fh:
        f.storbinary('STOR ' + rp, fh, blocksize=65536)
    return ('传输', lsz)


def main():
    if not FTPLIST.exists():
        print('找不到补传单:', FTPLIST)
        return 2
    img_jobs = [x.strip() for x in FTPLIST.read_text(encoding='utf-8').splitlines() if x.strip()]
    only = os.environ.get('ATS_FTP_ONLY', '')
    if only:
        img_jobs = [p for p in img_jobs if only.lower() in p.lower()]
        print('过滤模式 ATS_FTP_ONLY=%r：只传 %d 项' % (only, len(img_jobs)))
    jobs = [MUPRO] + ['wp-content/uploads/' + p for p in img_jobs]
    total = sum((SITE_LOCAL / j).stat().st_size for j in jobs if (SITE_LOCAL / j).is_file())
    print('任务: mu-plugin 1 个 + 自制图 %d 张，本机合计 %.1f MB' % (len(img_jobs), total / 1048576))
    if MODE == 'list':
        for j in jobs[:6]:
            lp = SITE_LOCAL / j
            print('  ', j, lp.stat().st_size if lp.is_file() else '本机缺')
        print('  ... 共', len(jobs), '项。真传: ATS_FTP_MODE=part（试点）或 full（全量）')
        return 0
    if MODE == 'part':
        jobs = [MUPRO] + jobs[1:4]
        print('试点模式：只传 mu-plugin + 前 3 张')

    f = connect()
    print('已连 FTP')
    t0 = time.time()
    n_up = n_skip = n_miss = 0
    bytes_up = 0
    for i, j in enumerate(jobs):
        try:
            st, sz = upload_one(f, j)
        except Exception as e:
            print('  失败 %s: %s' % (j.rsplit('/', 1)[-1], str(e)[:100]))
            n_miss += 1
            continue
        if st == '传输':
            n_up += 1; bytes_up += sz
            if n_up % 25 == 0 or i == len(jobs) - 1:
                el = time.time() - t0
                print('  进度 %d/%d 已传 %.1f MB，用时 %d 分（%.2f MB/s）' % (
                    i + 1, len(jobs), bytes_up / 1048576, el / 60, bytes_up / 1048576 / max(el, 1)))
        elif st == '跳过(已同)':
            n_skip += 1
        else:
            n_miss += 1
            print('  本机缺文件:', j)
    try:
        f.quit()
    except Exception:
        pass
    print('文件推送完成：传 %d，跳过 %d，缺/错 %d，共 %.1f MB，用时 %d 分' % (
        n_up, n_skip, n_miss, bytes_up / 1048576, (time.time() - t0) / 60))
    return 0 if n_miss == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())
