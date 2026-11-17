# -*- coding: utf-8 -*-
"""看全量图片下载的真实进度：FTP 读线上状态文件，数 done/fail。
用法：python -I -X utf8 tools/ftp/_check_img_progress.py <下载器ID>"""
import os
import sys
import json
import io
sys.path.insert(0 if len(sys.argv) > 1 else 0, os.path.dirname(os.path.abspath(__file__)))
from ftplib import FTP_TLS


def creds():
    import _run_img_once as L
    return L.parse_creds()


def main():
    ident = sys.argv[1] if len(sys.argv) > 1 else ''
    if not ident:
        print('用法: _check_img_progress.py <ID>')
        return 2
    host, user, pwd, port = creds()
    f = FTP_TLS(timeout=30)
    f.connect(host, int(port))
    f.login(user, pwd)
    f.set_pasv(True)
    for name, label in (('ats-img-%s.state' % ident, '下载记账'), ('ats-img-%s.gen' % ident, '缩略图记账')):
        buf = io.BytesIO()
        try:
            f.retrbinary('RETR /atsglobalparts.com/public_html/' + name, buf.write)
            data = json.loads(buf.getvalue().decode('utf-8', 'replace'))
            if isinstance(data, dict):
                print('%s: 完成 %d，失败 %d' % (label, len(data.get('done', [])), len(data.get('fail', []))))
                fails = data.get('fail', [])
                if fails:
                    print('  失败样例:', ' | '.join(fails[:5]))
            else:
                print('%s: %d 条' % (label, len(data)))
        except Exception as e:
            print('%s: 读不到（%s）' % (label, str(e)[:60]))
    try:
        f.quit()
    except Exception:
        pass
    return 0


if __name__ if False else True:
    pass

if __name__ == '__main__':
    raise SystemExit(main())
