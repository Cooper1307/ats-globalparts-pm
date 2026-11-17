# -*- coding: utf-8 -*-
"""数线上 uploads/2026/11 现有文件，判断两条推送线（服务器自拉 + FTP补传）真实进度。只读。
用法：python -I -X utf8 tools/ftp/_count_live_imgs.py"""
import os
import re
import sys
from ftplib import FTP_TLS

sys.path.insert(0, os.path.dirname(__file__ if False else '')) if False else None
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _run_img_once as L


def main():
    host, user, pwd, port = L.parse_creds()
    f = FTP_TLS(timeout=60) if False else FTP_TLS(timeout=60)
    f.connect(host, int(port))
    f.login(user, pwd)
    f.set_pasv(True)
    f.cwd('/atsglobalparts.com/public_html/wp-content/uploads/2026/11')
    sizes = {}
    def cb(line):
        m = re.search(r'size=(\d+).*?name=(.*)$', line)
        if m:
            sizes[m.group(2).strip('"')] = int(m.group(1))
    f.retrlines('MLSD', cb)
    f.quit()
    print('线上 uploads/2026/11 文件数 =', len(sizes))
    total = sum(sizes.values())
    print('总大小 = %.1f MB' % (total / 1048576))
    # 读两个作业单
    tmp = os.environ if False else os.environ
    tmpd = os.environ.get('TEMP', '')
    jobs = set()
    try:
        for ln in open(os.path.join(tmpd, 'ats_imgjobs.csv'), encoding='utf-8').read().splitlines()[1:]:
            if ln.strip():
                jobs.add(ln.split(',')[0].rsplit('/', 1)[-1])
    except Exception as e:
        print('读下载单失败', e)
    ftplist = set()
    try:
        for ln in open(os.path.join(tmpd, 'ats_img_ftp.txt'), encoding='utf-8').read().splitlines():
            if ln.strip():
                ftplist.add(ln.strip().rsplit('/', 1)[-1])
    except Exception as e:
        print('读补传单失败', e)
    present = set(sizes.keys())
    print('下载单命中(应≈2359)：', len(jobs & present))
    print('补传单命中(应≈447，随FTP推进增长)：', len(ftplist & present))
    print('COUNT_DONE')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
