# -*- coding: utf-8 -*-
"""
推平第 2 步（图片）启动器：读本地凭据 → 设环境变量 → 跑 ftp_deploy_images.py。

凭据流转同 _run_push_once.py：FTP账号.txt → 本进程内存 → 子进程环境变量 → 随进程消失。
不打印、不落盘、不进命令行参数。本文件不含任何凭据值。

透传的开关（默认全量 D+G）：
  ATS_IMG_MODE=dry|real（默认 real）  ATS_IMG_LIMIT=N（冒烟只下前 N 张）  ATS_IMG_PHASES=DG|D|G
用法：python -I -X utf8 tools/ftp/_run_img_once.py
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CRED_FILE = HERE.parent.parent / '建站方交付内容' / 'FTP账号.txt'
DEPLOY = HERE / 'ftp_deploy_images.py'


def parse_creds():
    lines = CRED_FILE.read_text(encoding='utf-8', errors='replace').splitlines()
    if len(lines) < 7:
        raise RuntimeError('凭据文件行数不对，中止')

    def grab(idx, must):
        ln = lines[idx]
        if must not in ln.lower():
            raise RuntimeError('凭据文件第%d行不像%s行，中止' % (idx + 1, must))
        for sep in (':', '：'):
            if sep in ln:
                ln = ln.split(sep, 1)[1]
                break
        return ln.strip()

    host = grab(0, 'host'); user = grab(2, 'user'); pwd = grab(4, 'pass'); port = grab(6, 'port')
    if not port.isdigit():
        raise RuntimeError('端口解析不是数字，中止')
    if not user or not pwd:
        raise RuntimeError('账号或口令为空，中止')
    return host, user, pwd, port


def main():
    host, user, pwd, port = parse_creds()
    env = dict(os.environ)
    env['ATS_FTP_USER'] = user
    env['ATS_FTP_PASS'] = pwd
    env['ATS_FTP_HOST'] = host
    env['ATS_FTP_PORT'] = port
    env.setdefault('ATS_IMG_MODE', 'real')
    env['PYTHONUTF8'] = '1'
    print('图片推平：MODE=%s LIMIT=%s PHASES=%s' % (
        env['ATS_IMG_MODE'], env.get('ATS_IMG_LIMIT', '(全量)'), env.get('ATS_IMG_PHASES', 'DG')))
    r = subprocess.run([sys.executable, '-I', '-X', 'utf8', str(DEPLOY)], env=env)
    return r.returncode


if __name__ == '__main__':
    raise SystemExit(main())
