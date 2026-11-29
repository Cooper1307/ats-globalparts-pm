# -*- coding: utf-8 -*-
"""载重归一（本机库）：按明细表迁移 69 件、保留 3 件；先备份后迁移。"""
import os, re, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')

CFG = Path(r'D:\ats-site\public_html\wp-config.php')
MY = r'D:\atslocal\mariadb-11.4.8-winx64\bin\mysql.exe'
P = 'wjp_'
HOLD = {'31522', '31516', '29046'}  # 大吨位配件适配值 + 负载轮错挂


def pick(k):
    m = re.search(r"define\(\s*'" + k + r"'\s*,\s*'([^']*)'\s*\)",
                  CFG.read_text(encoding='utf-8', errors='replace'))
    return m.group(1) if m else None


h, p = (pick('DB_HOST') or '127.0.0.1:3307').split(':', 1)
env = dict(os.environ); env['MYSQL_PWD'] = pick('DB_PASSWORD') or ''


def q(sql):
    r = subprocess.run([MY, '-h', h, '-P', p, '-u', pick('DB_USER'),
                        '--default-character-set=utf8mb4', '-N', '-B', pick('DB_NAME'), '-e', sql],
                       env=env, capture_output=True)
    if r.returncode:
        raise RuntimeError('SQL 失败: ' + r.stderr.decode('utf-8', 'replace')[:300])
    return r.stdout.decode('utf-8', 'replace')


def one(sql):
    out = q(sql).strip()
    return out.split(chr(10))[0] if out else ''


# 从明细表读取（跳过保留项）
report = Path('进度汇报/20261129_载重归一_逐条明细表.md').read_text(encoding='utf-8')
real = []
for line in report.split('\n'):
    if not line.startswith('| ') or line.startswith('| 商品') or line.startswith('|---'):
        continue
    parts = [x.strip() for x in line.strip('|').split('|')]
    if len(parts) >= 5 and parts[0].isdigit() and parts[4] == '迁移':
        real.append((parts[0], parts[1], parts[2], parts[3]))
print('迁移明细', len(real))
assert len(real) == 69, f'预期 69，实际 {len(real)}'

# 校验 SKU 与旧词
for pid, sku, old, new in real:
    db_sku = one(f"SELECT meta_value FROM {P}postmeta WHERE post_id={pid} AND meta_key='_sku'")
    assert db_sku == sku, f'SKU 不符 {pid}'
    db_old = one(f"SELECT t.name FROM {P}term_relationships tr JOIN {P}term_taxonomy tt ON tr.term_taxonomy_id=tt.term_taxonomy_id JOIN {P}terms t ON t.term_id=tt.term_id WHERE tr.object_id={pid} AND tt.taxonomy='pa_capacity'")
    assert db_old == old, f'旧词不符 {pid}: {db_old}!={old}'
print('SKU/旧词对齐 69/69')

ids = [r[0] for r in real]
for table, where in [
    ('term_relationships', f"object_id IN ({','.join(ids)})"),
    ('wc_product_attributes_lookup', f"product_id IN ({','.join(ids)})"),
    ('term_taxonomy', "taxonomy='pa_capacity'"),
    ('terms', 'term_id=0'),
]:
    bak = f'{P}{table}_bak_20261129_cap'
    q(f'DROP TABLE IF EXISTS {bak}')
    q(f'CREATE TABLE {bak} AS SELECT * FROM {P}{table} WHERE 1=0')
    q(f'INSERT INTO {bak} SELECT * FROM {P}{table} WHERE {where}')
print('备份表已建')

# 规范词按需创建（用 name/slug 精确找，兼容上次部分迁移）
new_names = sorted({r[3] for r in real})
for name in new_names:
    info = one(f"SELECT t.term_id,tt.term_taxonomy_id FROM {P}terms t JOIN {P}term_taxonomy tt ON t.term_id=tt.term_id WHERE tt.taxonomy='pa_capacity' AND t.name='{name}'")
    if not info:
        slug = name.lower().replace(' ', '-')
        q(f"INSERT INTO {P}terms (name,slug,term_group) VALUES ('{name}','{slug}',0)")
        tid = one(f"SELECT term_id FROM {P}terms WHERE name='{name}' AND slug='{slug}'")
        q(f"INSERT INTO {P}term_taxonomy (term_id,taxonomy,description,parent,count) VALUES ({tid},'pa_capacity','',0,0)")
    print('词条就绪:', name)

changed = 0
for pid, sku, old, new in real:
    old_info = one(f"SELECT t.term_id,tt.term_taxonomy_id FROM {P}terms t JOIN {P}term_taxonomy tt ON t.term_id=tt.term_id WHERE tt.taxonomy='pa_capacity' AND t.name='{old}'")
    new_info = one(f"SELECT t.term_id,tt.term_taxonomy_id FROM {P}terms t JOIN {P}term_taxonomy tt ON t.term_id=tt.term_id WHERE tt.taxonomy='pa_capacity' AND t.name='{new}'")
    assert old_info and new_info, f'词条缺失 {pid}: {old}/{new}'
    otid, ottid = old_info.split(chr(9)); ntid, nttid = new_info.split(chr(9))
    q(f"DELETE FROM {P}term_relationships WHERE object_id={pid} AND term_taxonomy_id={ottid}")
    q(f"INSERT IGNORE INTO {P}term_relationships (object_id,term_taxonomy_id,term_order) VALUES ({pid},{nttid},0)")
    q(f"UPDATE {P}wc_product_attributes_lookup SET term_id={ntid} WHERE product_id={pid} AND taxonomy='pa_capacity' AND term_id={otid}")
    q(f"UPDATE {P}term_taxonomy SET count=count-1 WHERE term_taxonomy_id={ottid}")
    q(f"UPDATE {P}term_taxonomy SET count=count+1 WHERE term_taxonomy_id={nttid}")
    got = one(f"SELECT t.name FROM {P}term_relationships tr JOIN {P}term_taxonomy tt ON tr.term_taxonomy_id=tt.term_taxonomy_id JOIN {P}terms t ON t.term_id=tt.term_id WHERE tr.object_id={pid} AND tt.taxonomy='pa_capacity'")
    assert got == new, f'复验失败 {pid}: {got}!={new}'
    changed += 1
print(f'载重迁移完成 {changed}/69（本机库；保留 3 件未动）')
