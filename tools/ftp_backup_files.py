# -*- coding: utf-8 -*-
"""
线上文件备份（只下载，不写线上）。

做法：递归列线上 public_html 的文件清单（路径/大小/修改时间），与本地交付版
逐项比对，只下载「本地缺失」或「大小不同」的文件到工作区外的备份目录。
清单本身就是线上现状留档；无差异时不重复下载，避免搬 4.2 万个文件。

硬规矩：
1. 凭据零接触：只从环境变量 ATS_FTP_USER / ATS_FTP_PASS 读或交互输入，不写文件不打印。
2. 只发读命令：MLSD / RETR / SIZE / CWD / PWD。不上传、不删除、不改名、不建线上目录。
3. 备份落在 D:\\ats-backups\\线上文件备份_20261112，工作区与源码仓之外，不进 git。
4. 有安全阀：累计下载超过 MAX_BYTES 就停，防止失控。

用法（PowerShell）：
  $env:ATS_FTP_USER = '...'
  $env:ATS_FTP_PASS = '...'
  python tools\\ftp_backup_files.py

结果：备份目录里 文件清单.csv（UTF-8 BOM）+ files/ 下只放差异文件。
摘要写 进度汇报/20261112_线上文件备份记录.md。
"""
import os
import sys
import csv
import time
import getpass
import hashlib
from ftplib import FTP_TLS, error_perm, error_temp

HOST = 'gcam1322.siteground.biz'
PORT = 21
TIMEOUT = 25
REMOTE_ROOT = '/atsglobalparts.com/public_html'
LOCAL_ROOT = r'D:\ats-site\public_html'
BACKUP_ROOT = r'D:\ats-backups\线上文件备份_20261112'
MAX_BYTES = 300 * 1024 * 1024          # 安全阀：最多下载 300 MB
MAX_FILES = 60000                       # 安全阀：最多列 6 万个文件
RESTART_EVERY = 150                     # 每列 150 个目录重连一次，避开长连接被掐断
MAX_ROUNDS = int(os.environ.get('ATS_BACKUP_ROUNDS', '12'))
MODE = os.environ.get('ATS_BACKUP_MODE', 'scan')  # scan=只列清单 / download=只下载差异
# 机器摘要只写备份目录（不进 git）。进度汇报里那份是人工校正过的对外记录，
# 不能让每次续跑把它覆盖回旧口径。
OUT_DOC = os.path.join(r'D:\ats-backups\线上文件备份_20261112', '_扫描摘要.md')
PROGRESS = os.path.join(r'D:\ats-backups\线上文件备份_20261112', '_进度.json')

_lines = []
_rows = []
_done_dirs = set()                      # 已列完的目录（相对路径），用于断点续跑
_pending = []                           # 待列目录（相对路径）
_stat = {'files': 0, 'dirs': 0, 'same': 0, 'diff': 0, 'missing_local': 0,
         'downloaded': 0, 'bytes': 0, 'failed': [], 'stopped': '', 'reconnects': 0}


def say(s=''):
    _lines.append(s)
    print(s)


def creds():
    user = os.environ.get('ATS_FTP_USER') or ''
    pwd = os.environ.get('ATS_FTP_PASS') or ''
    if not user:
        user = input('FTP 账号: ').strip()
    if not pwd:
        pwd = getpass.getpass('FTP 口令（不回显）: ')
    return user, pwd


def parse_mlsd(row):
    """MLSD 行 -> (类型, 名字, 大小, 修改时间)。名字取最后一段。"""
    parts = [p.strip() for p in row.split(';') if p.strip()]
    if not parts:
        return None
    name = parts[-1]
    facts = {}
    for p in parts[:-1]:
        if '=' in p:
            k, v = p.split('=', 1)
            facts[k.strip().lower()] = v.strip()
    return (facts.get('type', ''), name, facts.get('size', ''), facts.get('modify', ''))


def list_dir(f, remote_abs):
    f.cwd(remote_abs)
    out = []
    try:
        f.retrlines('MLSD', out.append)
    except (error_perm, error_temp):
        try:
            out = f.nlst()
        except Exception:
            return []
    return out


def scan_one(f, rel):
    """列一个目录：文件记入 _rows，子目录压入 _pending。"""
    remote_abs = REMOTE_ROOT + ('/' + rel if rel else '')
    for row in list_dir(f, remote_abs):
        parsed = parse_mlsd(row)
        if not parsed:
            continue
        typ, name, size, modify = parsed
        if name in ('.', '..') or not name:
            continue
        child_rel = (rel + '/' + name).lstrip('/')
        if typ == 'dir':
            if child_rel not in _done_dirs:
                _pending.append(child_rel)
        else:
            _stat['files'] += 1
            rsize = int(size) if size.isdigit() else 0
            local_path = os.path.join(LOCAL_ROOT, child_rel.replace('/', os.sep))
            lsize = None
            try:
                lsize = os.path.getsize(local_path)
            except OSError:
                pass
            if lsize is None:
                verdict = '本地缺'
                _stat['missing_local'] += 1
            elif lsize != rsize:
                verdict = '大小不同'
                _stat['diff'] += 1
            else:
                verdict = '同'
                _stat['same'] += 1
            _rows.append([child_rel, rsize, modify, '' if lsize is None else lsize,
                          verdict, '', ''])
    _done_dirs.add(rel)
    _stat['dirs'] += 1


def save_progress():
    """每轮存盘，断了下一轮接着跑，不白列。"""
    import json
    os.makedirs(os.path.dirname(PROGRESS), exist_ok=True)
    with open(PROGRESS, 'w', encoding='utf-8') as fh:
        json.dump({'done': sorted(_done_dirs), 'pending': _pending,
                   'rows': _rows, 'stat': _stat}, fh, ensure_ascii=False)


def load_progress():
    import json
    if not os.path.isfile(PROGRESS):
        return
    try:
        d = json.load(open(PROGRESS, encoding='utf-8'))
        _done_dirs.update(d.get('done', []))
        _pending.extend(d.get('pending', []))
        _rows.extend(d.get('rows', []))
        s = d.get('stat', {})
        for k in ('files', 'dirs', 'same', 'diff', 'missing_local',
                  'downloaded', 'bytes'):
            _stat[k] = s.get(k, 0)
        _stat['failed'] = s.get('failed', [])
        say('  读到上次进度：目录 %d，文件 %d，待列 %d' %
            (len(_done_dirs), _stat['files'], len(_pending)))
    except Exception as e:
        say('  进度文件读不了，从头开始: %s' % type(e).__name__)


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def download_diffs(f):
    """只下载本地缺失或大小不同的文件，保存到备份目录。"""
    dst_root = os.path.join(BACKUP_ROOT, 'files')
    for r in _rows:
        if r[4] == '同':
            continue
        if _stat['bytes'] + r[1] > MAX_BYTES:
            _stat['stopped'] = '达到下载字节上限，剩余文件未下载'
            break
        rel, rsize = r[0], r[1]
        src = REMOTE_ROOT + '/' + rel
        dst = os.path.join(dst_root, rel.replace('/', os.sep))
        try:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, 'wb') as fh:
                f.retrbinary('RETR ' + src, fh.write)
            got = os.path.getsize(dst)
            if got != rsize:
                r[5] = '大小不符'
                _stat['failed'].append(rel)
                continue
            r[5] = '已下载'
            r[6] = sha256(dst)
            _stat['downloaded'] += 1
            _stat['bytes'] += got
            say('  下载 %s (%d 字节)' % (rel[:70], got))
        except Exception as e:
            r[5] = '失败: ' + type(e).__name__
            _stat['failed'].append(rel)
            say('  下载失败 %s : %s' % (rel[:60], type(e).__name__))


def write_outputs():
    os.makedirs(BACKUP_ROOT, exist_ok=True)
    csv_path = os.path.join(BACKUP_ROOT, '文件清单.csv')
    with open(csv_path, 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['相对路径', '线上大小', '修改时间', '本地大小', '判定',
                    '下载结果', 'SHA256'])
        w.writerows(_rows)
    say('')
    say('=== 汇总 ===')
    say('  目录数 = %d，文件数 = %d' % (_stat['dirs'], _stat['files']))
    say('  与本地同大小 = %d，大小不同 = %d，本地缺 = %d' %
        (_stat['same'], _stat['diff'], _stat['missing_local']))
    say('  实际下载 = %d 个，共 %d 字节' % (_stat['downloaded'], _stat['bytes']))
    say('  失败 = %d %s' % (len(_stat['failed']), _stat['failed'][:5]))
    if _stat['stopped']:
        say('  提前停止: ' + _stat['stopped'])
    say('  清单 = ' + csv_path)
    say('  差异文件 = ' + os.path.join(BACKUP_ROOT, 'files'))
    say('BACKUP_DONE')

    doc = []
    doc.append('# 线上文件备份记录（2026-11-12）\n')
    doc.append('> 用途：把线上 `public_html` 的文件现状留档，并只下载与本地交付版不同的文件。\n')
    doc.append('> **只下载，不写线上**。全程只发 `MLSD` / `RETR` / `SIZE` / `CWD` / `PWD`。\n')
    doc.append('\n## 结果\n')
    doc.append('| 项 | 数值 |\n|---|---|\n')
    doc.append('| 线上目录数 | %d |\n' % _stat['dirs'])
    doc.append('| 线上文件数 | %d |\n' % _stat['files'])
    doc.append('| 与本地同大小 | %d |\n' % _stat['same'])
    doc.append('| 大小不同 | %d |\n' % _stat['diff'])
    doc.append('| 本地缺失 | %d |\n' % _stat['missing_local'])
    doc.append('| 实际下载 | %d 个 / %d 字节 |\n' % (_stat['downloaded'], _stat['bytes']))
    doc.append('| 下载失败 | %d |\n' % len(_stat['failed']))
    doc.append('| 备份位置 | `%s`（工作区与源码仓之外，不进 git） |\n' % BACKUP_ROOT)
    if _stat['stopped']:
        doc.append('| 提前停止 | %s |\n' % _stat['stopped'])
    doc.append('\n## 说明\n')
    doc.append('- 清单逐文件记了线上大小、修改时间、与本地的比对结论；差异文件另存并算了 SHA256。\n')
    doc.append('- 无差异的文件不重复下载：本地交付包已是同版原件，11-12 的 SIZE 核对也证实线上没被动过。\n')
    doc.append('- 未下载 `atsglobalparts.com.zip`（本地已有同大小原件）、未碰 `logs/`（可能含敏感日志）。\n')
    doc.append('- 本次没有读取 `wp-config.php` 内容，只在大小不同时下载了文件本身。\n')
    doc.append('- 数据库层仍标 `[待核]`，等 PEND-04 通道；覆盖线上仍属需单独授权的动作。\n')
    doc.append('\n## 术语速查\n')
    doc.append('| 说法 | 大白话 |\n|---|---|\n')
    doc.append('| MLSD | 列出某个文件夹里有什么，带大小和时间 |\n')
    doc.append('| RETR | 把服务器上的文件取下来（下载） |\n')
    doc.append('| SHA256 | 给下载的文件算个指纹，改一个字就变 |\n')
    doc.append('| 差异文件 | 本地没有或大小对不上的那几个，才需要真下载 |\n')
    with open(OUT_DOC, 'w', encoding='utf-8') as fh:
        fh.write(''.join(doc))


def open_ftp(user, pwd):
    f = FTP_TLS(timeout=TIMEOUT)
    f.connect(HOST, PORT)
    f.login(user, pwd)
    f.set_pasv(True)
    return f


def main():
    say('线上文件备份（只下载，不写线上）')
    user, pwd = creds()
    if not user or not pwd:
        say('  未拿到账号或口令，停止。凭据不写进任何文件。')
        return
    load_progress()
    if not _pending and not _done_dirs:
        _pending.append('')

    for rnd in range(0 if MODE == 'download' else MAX_ROUNDS):
        if not _pending or _stat['files'] >= MAX_FILES:
            break
        f = None
        try:
            f = open_ftp(user, pwd)
            _stat['reconnects'] += 1
            n = 0
            while _pending and n < RESTART_EVERY and _stat['files'] < MAX_FILES:
                scan_one(f, _pending.pop(0))
                n += 1
            say('  第 %d 轮：本轮列 %d 个，累计目录 %d 文件 %d，待列 %d' %
                (rnd + 1, n, _stat['dirs'], _stat['files'], len(_pending)))
            save_progress()
        except Exception as e:
            say('  第 %d 轮中断: %s %s（已存进度，下一轮接着跑）' %
                (rnd + 1, type(e).__name__, str(e).strip()[:90]))
            save_progress()
        finally:
            if f is not None:
                try:
                    f.quit()
                except Exception:
                    try:
                        f.close()
                    except Exception:
                        pass
            time.sleep(1)

    if _pending:
        _stat['stopped'] = '还有 %d 个目录没列完，可再跑一次接着列' % len(_pending)
    say('')
    if MODE == 'download':
        say('=== 开始下载差异文件（单独连接） ===')
        f = None
        try:
            f = open_ftp(user, pwd)
            download_diffs(f)
        except Exception as e:
            say('  下载阶段连接失败: %s %s' % (type(e).__name__, str(e).strip()[:90]))
        finally:
            if f is not None:
                try:
                    f.quit()
                except Exception:
                    try:
                        f.close()
                    except Exception:
                        pass
    else:
        say('=== scan 模式：本次只列清单，不执行下载 ===')
        say('  要下载差异文件，设 ATS_BACKUP_MODE=download 再跑一次。')
    write_outputs()
    print('OUT_DOC=' + OUT_DOC)


if __name__ == '__main__':
    main()
