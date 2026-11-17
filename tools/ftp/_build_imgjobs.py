# -*- coding: utf-8 -*-
"""第2步作业单生成：把本机库 2026/11 附件分成两拨——
  下载单 ats_imgjobs.csv：db路径,源URL（CSV 里有阿里云原图链接的，线上服务器自拉）
  补传单 ats_img_ftp.txt：只有本机有的自制图/无源图（FTP 上传）
判 -scaled / -1 改名：去掉改名后缀能对上 CSV 名的，也算下载单（下载后存成库里的名字）。
用法：python -I -X utf8 tools/ftp/_build_imgjobs.py
"""
import os, re, csv, subprocess
from pathlib import Path

WP_CONFIG = Path('D:/ats-site/public_html') / 'wp-config.php'
MYSQL = 'D:/atslocal/mariadb-11.4.8-winx64/bin/mysql.exe'
CSVF = Path('D:/MyData/projects/02_独立站') / '全店商品_统一导入_464条_20261109.csv'
TMP = Path(os.environ['TEMP'])
JOBS = TMP / 'ats_imgjobs.csv'
FTPLIST = TMP / 'ats_img_ftp.txt'

cfg = WP_CONFIG.read_text(encoding='utf-8', errors='replace')
def pick(k):
    m = re.search(r"define\(\s*'" + k + r"'\s*,\s*'([^']*)'\s*\)", cfg)
    return m.group(1) if m else None

name = pick('DB_NAME'); user = pick('DB_USER'); pwd = pick('DB_PASSWORD')
host = pick('DB_HOST') or '127.0.0.1'; port = '3306'
if ':' in host:
    host, port = host.split(':', 1)

def q(sql, db):
    cmd = [MYSQL, '-h', host, '-P', port, '-u', user,
           '--default-character-set=utf8mb4', '-N', '-B', db, '-e', sql]
    env = dict(os.environ); env['MYSQL_PWD'] = pwd
    r = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        raise RuntimeError((r.stderr or '')[:300])
    return r.stdout

url_by_name = {}
with CSVF.open(encoding='utf-8-sig', newline='') as fh:
    for row in csv.DictReader(fh):
        for u in (row.get('Images') or '').split(','):
            u = u.strip()
            if u.startswith('http'):
                url_by_name[u.rsplit('/', 1)[-1]] = u

sql = ("SELECT pm.meta_value FROM wjp_postmeta pm JOIN wjp_posts p ON p.ID=pm.post_id "
       "WHERE pm.meta_key='_wp_attached_file' AND p.post_type='attachment'")
paths = sorted(set(x.strip() for x in q(sql, name).splitlines() if x.strip()))

def find_url(b):
    if b in url_by_name:
        return url_by_name[b]
    for cand in (re.sub(r'-scaled', '', b), re.sub(r'-\d(\.[A-Za-z]+)$', r'\1', b)):
        if cand in url_by_name:
            return url_by_name[cand]
    return None

dl = 0; ftp = 0
with JOBS.open('w', encoding='utf-8', newline='') as jf, FTPLIST.open('w', encoding='utf-8') as ff:
    w = csv.writer(jf); w.writerow(['db_path', 'url'])
    for p in paths:
        if not p.startswith('2026/11/'):
            continue   # 2021/2023 的演示素材线上文件本来就在
        b = p.rsplit('/', 1)[-1]
        u = find_url(b)
        if u:
            w.writerow([p, u]); dl += 1
        else:
            ff.write(p + '\n'); ftp += 1

print('下载单:', dl, '条 ->', JOBS)
print('补传单:', ftp, '个 ->', FTPLIST)
print('IMGBUILD_DONE')
