# -*- coding: utf-8 -*-
"""页脚/页头 logo 全套急传：本机 uploads/2026/11 里所有含 logo 的 png（原图+各尺寸）。
自制图不在阿里云下载单里，220x30 这种自定义尺寸 G 阶段也未必能凭空造出来，
所以直接从本机传齐，页脚 logo 立刻生效。按 SIZE 判重，可重复跑。
跑法：见底部 main()，凭据从 ATS_FTP_* 环境变量读（由 _run_img_once 解析器注入）。"""
import os
import sys
import time
import fnmatch
from pathlib import Path
from ftplib import FTP_TLS, error_perm, error_temp

HERE = Path(__file__).resolve().parent
SITE_LOCAL = Path('D:/ats-site/public_html')
UPLOADS = SITE_LOCAL / 'wp-content/uploads'
REMOTE_ROOT = '/atsglobalparts.com/public_html'
HOST = os.environ.get('ATS_FTP_HOST') or 'gcam1322.siteground.biz'
PORT = int(os.environ.get('ATS_FTP_PORT') or 21)
PATTERN = os.environ.get('ATS_LOGO_GLOB', '*logo*')


def creds():
    u = os.environ.get('ATS_FTP_USER') or ''
    p = os.environ.get('ATS_FTP_PASS') or ''
    if not u or not p:
        raise RuntimeError('缺 ATS_FTP_USER/PASS')
    return u, p


def connect():
    u, p = creds()
    f = FTP_TLS(timeout=60)
    f.connect(HOST, PORT)
    f.login(u, p)
    f.set_pasv(True)
    return f


def ensure_dirs(f, relpath):
    for part in relpath.split('/')[:-1]:
        if not part:
            continue
        try:
            f.cwd(part)
        except error_perm:
            try:
                f.mkd(part)
            except (error_perm, error_temp):
                pass
            f.cwd(part)


def main():
    up_rel = 'wp-content/uploads'
    locals_ = []
    for root, _dirs, files in os.walk(UPLOADS):
        for fn in files:
            if fnmatch.fnmatch(fn.lower(), PATTERN.lower()):
                full = Path(root) / fn
                rel = str(full.relative_to(SITE_LOCAL)).replace('\\', '/')
                locals_.append(rel)
    locals_.sort()
    print('匹配 %r 的本机文件 %d 个' % (PATTERN, len(locals_)))
    if not locals_:
        return 2
    f = connect()
    print('已连 FTP')
    t0 = time.time()
    n_up = n_skip = n_err = 0
    for rel in locals_:
        lp = SITE_LOCAL / rel
        rp = REMOTE_ROOT + '/' + rel
        lsz = lp.stat().st_size
        try:
            rsz = f.size(rp)
        except (error_perm, error_temp, OSError):
            rsz = None
        if rsz == lsz:
            n_skip += 1
            continue
        try:
            f.cwd(REMOTE_ROOT)
            ensure_dirs(f, rel)
            with open(lp, 'rb') as fh:
                f.storbinary('STOR ' + rp, fh, blocksize=65536)
            n_up += 1
            print('  传 %s (%d B)' % (rel.rsplit('/', 1)[-1], lsz))
        except Exception as e:
            n_err += 1
            print('  失败 %s: %s' % (rel.rsplit('/', 1)[-1], str(e)[:80]))
    try:
        f.quit()
    except Exception:
        pass
    print('logo 传完：传 %d 跳过 %d 错 %d，用时 %d 秒' % (n_up, n_skip, n_err, time.time() - t0))
    return 0 if n_err == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())
