# -*- coding: utf-8 -*-
"""
一次性启动器：读本地凭据文件 → 设环境变量 → 调 ftp_ping_probe.py（real）。

口令流转路径：FTP账号.txt → 本进程内存 → 子进程环境变量 → 随进程消失。
不打印任何值、不写任何文件、不进命令行参数。本文件本身不含任何凭据值，可入库留用。

凭据文件解析按乙方 11-13 交付包 FTP账号.txt 的实际结构：
  行1 = host，行3 = user，行5 = pass，行7 = port（隔行排列，只取值不打值）
"""
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent          # tools/ftp
CRED_FILE = HERE.parent.parent / '建站方交付内容' / 'FTP账号.txt'   # 仓库根下的交付包
PROBE = HERE / 'ftp_ping_probe.py'


def parse_creds():
    lines = CRED_FILE.read_text(encoding='utf-8', errors='replace').splitlines()
    if len(lines) < 7:
        raise RuntimeError('凭据文件行数不对，解析中止')
    # 按"标志行"取下一节内容：host 行 / user 行 / pass 行 / port 行
    # 该文件实际是 值、空行、值、空行…… 排列，直接按行号取并做关键字校验
    def grab(idx, must_contain):
        ln = lines[idx]
        if must_contain not in ln.lower():
            raise RuntimeError('凭据文件第%d行不像%s行，中止' % (idx + 1, must_contain))
        # 值 = 冒号/冒号后剩余部分，若该行就是纯值则整行
        for sep in (':', '：'):
            if sep in ln:
                ln = ln.split(sep, 1)[1]
                break
        return ln.strip()

    # 结构是行1=host值、行3=user值、行5=pass值、行7=port值（关键字校验放行内）
    host = grab(0, 'host')
    user = grab(2, 'user')
    pwd = grab(4, 'pass')
    port = grab(6, 'port')
    if not port.isdigit():
        raise RuntimeError('端口解析结果不是数字，中止')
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
    env['ATS_PING_MODE'] = 'real'
    env['PYTHONUTF8'] = '1'
    r = subprocess.run([sys.executable, '-I', str(PROBE)], env=env)
    return r.returncode


if __name__ == '__main__':
    raise SystemExit(main())
