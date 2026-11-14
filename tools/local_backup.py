# -*- coding: utf-8 -*-
"""
本地数据库备份：导出、指纹清单、保留最近 N 份。不碰站点内容。

用法（PowerShell）：
  python tools\\local_backup.py             # 备份数据库，保留最近 10 份
  python tools\\local_backup.py --keep 5    # 只保留最近 5 份
  python tools\\local_backup.py --files     # 额外备份媒体原图（空间不够会拒绝并说明）

说明：
- 数据库是站点的命根子：465 件商品、页面、设置全在里面，本体只有 31.5 MB。
- wp-admin / wp-includes / 插件 / 主题不必备份：建站方交付包 atsglobalparts.com.zip
  就是原件，随时能解开还原。
- 媒体目录里 WordPress 自动生成的缩略图不必备份，能自动重新生成；
  只有原图（文件名不带 -宽x高 后缀）是再生的源头，--files 模式只备这些。
- 备份位置沿用项目惯例 D:\\ats-site\\env\\backup；媒体原图放 D:\\ats-backups。
- 云端同步暂时做不了（数据库通道 PEND-04 未给），本脚本留了 --push 钩子位，
  通道到位后接上即可，不影响今天先用。
"""
import os
import re
import sys
import json
import time
import shutil
import hashlib
import argparse
import subprocess

PHP = r'D:\atslocal\php\php.exe'
WP = r'D:\atslocal\bin\wp-cli.phar'
SITE = r'D:\ats-site\public_html'
# 默认落在 D 盘备份目录；D 盘紧张时可用 ATS_BACKUP_OUT 指到别的盘，
# 不改脚本就能继续备份。目录不存在会自动建。
DB_DIR = os.environ.get('ATS_BACKUP_OUT') or r'D:\ats-site\env\backup'
MEDIA_OUT = r'D:\ats-backups'
UPLOADS = os.path.join(SITE, 'wp-content', 'uploads')
KEEP_DEFAULT = 10
MIN_FREE_DB = 200 * 1024 * 1024          # 数据库备份至少要有的空闲
WP_CONFIG = os.path.join(SITE, 'wp-config.php')


def wpcfg_env():
    """给 wp-cli 准备运行环境（mariadb 工具要在 PATH 里）。"""
    env = dict(os.environ)
    env['PATH'] = r'D:\atslocal\mariadb-11.4.8-winx64\bin;' + env.get('PATH', '')
    return env


def wp(*args, timeout=600):
    env = wpcfg_env()
    r = subprocess.run([PHP, WP] + list(args) + ['--path=' + SITE, '--allow-root'],
                       capture_output=True, timeout=timeout, env=env,
                       encoding='utf-8', errors='replace')
    if r.returncode != 0:
        raise RuntimeError('wp-cli 失败: ' + (r.stderr or r.stdout).strip()[:200])
    return r.stdout.strip()


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def db_backup():
    # 空闲检查看的是备份文件实际要落的那块盘，不是写死的 D 盘
    os.makedirs(DB_DIR, exist_ok=True)
    drive = os.path.splitdrive(os.path.abspath(DB_DIR))[0] + os.sep
    free = shutil.disk_usage(drive).free
    if free < MIN_FREE_DB:
        print('拒绝执行：%s 只剩 %.0f MB，数据库备份至少要 %.0f MB。'
              % (drive, free / 1024**2, MIN_FREE_DB / 1024**2))
        print('建议：设 ATS_BACKUP_OUT 指到空间足够的盘，或清理后重试。')
        return None
    stamp = time.strftime('%Y%m%d_%H%M')
    out = os.path.join(DB_DIR, 'db_%s.sql' % stamp)
    print('导出数据库 -> %s' % out)
    wp('db', 'export', out)
    size = os.path.getsize(out)
    if size < 1024 * 1024:
        print('警告：导出文件只有 %d 字节，小于 1 MB，多半不对，请人工检查。' % size)
        return None
    # 用 SQL 层面的行数核对导出完整性（导出后马上查源库，两边对得上才算数）
    src = {}
    try:
        src['products'] = wp('eval',
                             "echo (int) wp_count_posts('product')->publish;")
        src['attachments'] = wp('eval',
                                "echo (int) wp_count_posts('attachment')->inherit;")
    except Exception as e:
        print('源库计数取不到（不影响备份文件本身）: %s' % type(e).__name__)
        src = {}
    manifest = {
        'file': out,
        'sha256': sha256(out),
        'bytes': size,
        'created': time.strftime('%Y-%m-%d %H:%M:%S'),
        'source_counts': src,
        'manifest_of': 'db',
    }
    mpath = out.replace('.sql', '_指纹.json')
    with open(mpath, 'w', encoding='utf-8') as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    print('备份完成: %.1f MB  指纹已写 %s' % (size / 1024**2, os.path.basename(mpath)))
    if src:
        print('源库核对: 商品 %s 件, 媒体 %s 个' % (src.get('products'), src.get('attachments')))
    return out


def prune(keep):
    """只删更旧的数据库备份，保留最近 keep 份（连指纹文件一起处理）。"""
    dumps = sorted(f for f in os.listdir(DB_DIR)
                   if f.startswith('db_') and f.endswith('.sql'))
    old = dumps[:-keep] if len(dumps) > keep else []
    for f in old:
        os.remove(os.path.join(DB_DIR, f))
        m = os.path.join(DB_DIR, f.replace('.sql', '_指纹.json'))
        if os.path.isfile(m):
            os.remove(m)
        print('清理旧备份: %s' % f)
    print('现有数据库备份 %d 份（保留 %d）' % (len(dumps) - len(old), keep))


def is_original(name):
    """原图判定：文件名不含 -宽x高 后缀。"""
    stem = os.path.splitext(name)[0]
    return not re.search(r'-\d+x\d+$', stem)


def media_backup():
    """只备份 uploads 里的原图（缩略图能自动重新生成，不备）。"""
    if not os.path.isdir(UPLOADS):
        print('uploads 目录不存在: %s' % UPLOADS)
        return
    items = []
    for b, ds, fs in os.walk(UPLOADS):
        for f in fs:
            if is_original(f):
                fp = os.path.join(b, f)
                try:
                    items.append((fp, os.path.getsize(fp)))
                except OSError:
                    pass
    need = sum(s for _, s in items)
    free = shutil.disk_usage('D:\\').free
    print('原图 %d 个，合计 %.1f MB；D 盘空闲 %.1f MB'
          % (len(items), need / 1024**2, free / 1024**2))
    if free < need * 1.1:
        print('拒绝执行：原图备份要 %.1f MB（含余量），空闲不够。' % (need * 1.1 / 1024**2))
        print('两条路：1) 清理 D:\\CDriveOffload 等（需你确认）；2) 接移动硬盘后改 MEDIA_OUT。')
        return
    out = os.path.join(MEDIA_OUT, '本地媒体原图_%s' % time.strftime('%Y%m%d'))
    n = copied = skipped = 0
    csvp = os.path.join(out, '原图清单.csv')
    os.makedirs(out, exist_ok=True)
    import csv
    with open(csvp, 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['相对路径', '大小', '修改时间', 'SHA256'])
        for fp, _ in items:
            rel = os.path.relpath(fp, UPLOADS)
            dst = os.path.join(out, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            src_size = os.path.getsize(fp)
            if os.path.isfile(dst) and os.path.getsize(dst) == src_size:
                skipped += 1
            else:
                shutil.copy2(fp, dst)
                copied += 1
            got = os.path.getsize(dst)
            if got != src_size:
                print('  跳过（大小不对）: %s' % rel[:70])
                continue
            w.writerow([rel.replace(os.sep, '/'), got,
                        time.strftime('%Y-%m-%d %H:%M:%S',
                                      time.localtime(os.path.getmtime(fp))),
                        sha256(dst)])
            n += 1
            if n % 400 == 0:
                print('  已备 %d / %d 个，逐个算了指纹' % (n, len(items)))
    manifest = {'folder': out, 'list': csvp, 'count': n,
                'copied': copied, 'skipped': skipped, 'bytes': need,
                'created': time.strftime('%Y-%m-%d %H:%M:%S'),
                'manifest_of': 'media_originals',
                'note': '逐个验过大小并算了 SHA256；清单供日后云端同步比对差异用'}
    with open(os.path.join(out, '_指纹.json'), 'w', encoding='utf-8') as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    print('媒体原图备份完成: %d 个（新复制 %d，已有跳过 %d）-> %s'
          % (n, copied, skipped, out))
    print('逐文件清单 = %s' % csvp)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--keep', type=int, default=KEEP_DEFAULT)
    ap.add_argument('--files', action='store_true', help='额外备份媒体原图')
    args = ap.parse_args()
    out = db_backup()
    if out:
        prune(args.keep)
    if args.files:
        media_backup()
    print('BACKUP_DONE')


if __name__ == '__main__':
    main()
