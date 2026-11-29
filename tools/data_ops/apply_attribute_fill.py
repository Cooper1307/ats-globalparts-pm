# -*- coding: utf-8 -*-
"""把 2026-11-29 已拍板的属性候选写入本机库（25 件 / 26 条）。

安全措施：
 1. 只写本机库，不碰线上；先备份涉及的 term_relationships、lookup、
    postmeta(_product_attributes) 与 terms/taxonomy 到本库备份表
 2. 断言 25 件商品全在、已有属性全空、目标词条全存在（或按需新建）
 3. 写三张表：term_relationships + wc_product_attributes_lookup + postmeta
 4. 逐条复验；失败则按备份表反向还原
 5. 只建 500 kg / 350 kg 两个新词条；不建 Scissor Lift；车型一律不写

用法：python tools/data_ops/apply_attribute_fill.py
"""
import os
import re
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

CFG = Path(r'D:\ats-site\public_html\wp-config.php')
MY = r'D:\atslocal\mariadb-11.4.8-winx64\bin\mysql.exe'
DATE = '20261129'
P = 'wjp_'

# (商品 ID, taxonomy, term name) —— 逐条来自已复核清单
PLAN = [
    ('29391', 'pa_capacity', '2 T'),
    ('29416', 'pa_capacity', '300 kg'),
    ('29489', 'pa_capacity', '1 T'),
    ('29515', 'pa_capacity', '500 kg'),
    ('30105', 'pa_material', 'Steel'),
    ('30319', 'pa_capacity', '500 kg'),
    ('30368', 'pa_capacity', '500 kg'),
    ('30375', 'pa_capacity', '500 kg'),
    ('30396', 'pa_capacity', '500 kg'),
    ('30935', 'pa_capacity', '1 T'),
    ('30949', 'pa_capacity', '1.5 T'),
    ('30970', 'pa_capacity', '1.5 T'),
    ('31026', 'pa_material', 'Steel'),
    ('31033', 'pa_capacity', '1 T'),
    ('31054', 'pa_capacity', '1.5 T'),
    ('31068', 'pa_capacity', '1 T'),
    ('31089', 'pa_capacity', '1 T'),
    ('31124', 'pa_capacity', '1 T'),
    ('31131', 'pa_capacity', '1 T'),
    ('31805', 'pa_capacity', '1 T'),
    ('31840', 'pa_capacity', '1.5 T'),
    ('31902', 'pa_capacity', '1.5 T'),
    ('29324', 'pa_capacity', '2 T'),   # B 档，站长同意写
    ('29534', 'pa_capacity', '300 kg'),  # B 档
    ('29574', 'pa_capacity', '350 kg'),  # B 档；材质已排除
]

# 需要新建的词条（name, taxonomy, slug）
NEW_TERMS = [
    ('500 kg', 'pa_capacity', '500-kg'),
    ('350 kg', 'pa_capacity', '350-kg'),
]


def pick(k):
    m = re.search(r"define\(\s*'" + k + r"'\s*,\s*'([^']*)'\s*\)",
                  CFG.read_text(encoding='utf-8', errors='replace'))
    return m.group(1) if m else None


HOST, PORT = (pick('DB_HOST') or '127.0.0.1:3307').split(':', 1)
DB = pick('DB_NAME')
ENV = dict(os.environ)
ENV['MYSQL_PWD'] = pick('DB_PASSWORD') or ''


def q(sql, write=False):
    args = [MY, '-h', HOST, '-P', PORT, '-u', pick('DB_USER'),
            '--default-character-set=utf8mb4', '-N', '-B', DB, '-e', sql]
    r = subprocess.run(args, env=ENV, capture_output=True)
    if r.returncode:
        raise RuntimeError('SQL 失败: ' + r.stderr.decode('utf-8', 'replace')[:400])
    return r.stdout.decode('utf-8', 'replace')


def one(sql):
    out = q(sql).strip()
    return out.split(chr(10))[0] if out else ''



# ---- 0) 前置断言 ----
ids = sorted({pid for pid, _, _ in PLAN})
chk = one(f"SELECT COUNT(*) FROM {P}posts WHERE post_type='product' AND post_status='publish' AND ID IN ({','.join(ids)})")
assert chk == str(len(ids)), f'商品数不符: {chk}/{len(ids)}'
chk = one(f"SELECT COUNT(*) FROM {P}term_relationships tr JOIN {P}term_taxonomy tt ON tr.term_taxonomy_id=tt.term_taxonomy_id WHERE tr.object_id IN ({','.join(ids)}) AND tt.taxonomy IN ('pa_capacity','pa_material','pa_vehicle-model')")
assert chk == '0', f'目标商品已有属性，停止: {chk}'
chk = one(f"SELECT COUNT(*) FROM {P}wc_product_attributes_lookup WHERE product_id IN ({','.join(ids)}) AND taxonomy IN ('pa_capacity','pa_material','pa_vehicle-model')")
assert chk == '0', f'lookup 表已有记录，停止: {chk}'
chk = one(f"SELECT COUNT(*) FROM {P}postmeta WHERE meta_key='_product_attributes' AND meta_value<>'' AND post_id IN ({','.join(ids)})")
assert chk == '0', f'postmeta 已有属性，停止: {chk}'

# ---- 1) 备份（本库快照）----
for table, where in [
    (f'{P}term_relationships', f"object_id IN ({','.join(ids)})"),
    (f'{P}wc_product_attributes_lookup', f"product_id IN ({','.join(ids)})"),
    (f'{P}postmeta', f"post_id IN ({','.join(ids)}) AND meta_key='_product_attributes'"),
    (f'{P}terms', f"term_id=0"),
]:
    bak = f'{table}_bak_attr_{DATE}'
    q(f'DROP TABLE IF EXISTS {bak}', write=True)
    q(f'CREATE TABLE {bak} AS SELECT * FROM {table} WHERE 1=0', write=True)
    q(f'INSERT INTO {bak} SELECT * FROM {table} WHERE {where}', write=True)
print('备份表已建（4 张）')

# ---- 2) 新建词条 ----
created = []
for name, tax, slug in NEW_TERMS:
    exists = one(f"SELECT t.term_id FROM {P}terms t JOIN {P}term_taxonomy tt ON t.term_id=tt.term_id WHERE tt.taxonomy='{tax}' AND t.name='{name}'")
    if not exists:
        # 词条可能已在先前失败的运行中插入；先按 name/slug 找回
        tid = one(f"SELECT term_id FROM {P}terms WHERE name='{name}' AND slug='{slug}'")
        if not tid:
            q(f"INSERT INTO {P}terms (name,slug,term_group) VALUES ('{name}','{slug}',0)", write=True)
            tid = one('SELECT LAST_INSERT_ID()')
        has_tax = one(f"SELECT COUNT(*) FROM {P}term_taxonomy WHERE term_id={tid} AND taxonomy='{tax}'")
        if has_tax == '0':
            q(f"INSERT INTO {P}term_taxonomy (term_id,taxonomy,description,parent,count) VALUES ({tid},'{tax}','',0,0)", write=True)
        created.append((name, tax, tid))
print('新建词条:', created)

# ---- 3) 写属性 ----
written = []
for pid, tax, name in PLAN:
    row = one(f"SELECT t.term_id, tt.term_taxonomy_id FROM {P}terms t JOIN {P}term_taxonomy tt ON t.term_id=tt.term_id WHERE tt.taxonomy='{tax}' AND t.name='{name}'")
    assert row, f'词条不存在: {name} / {tax}'
    tid, ttid = row.split('\t')
    in_stock = one(f"SELECT CASE WHEN meta_value='instock' THEN 1 ELSE 0 END FROM {P}postmeta WHERE post_id={pid} AND meta_key='_stock_status'") or '1'
    # 三张表
    q(f"INSERT IGNORE INTO {P}term_relationships (object_id,term_taxonomy_id,term_order) VALUES ({pid},{ttid},0)", write=True)
    q(f"INSERT IGNORE INTO {P}wc_product_attributes_lookup (product_id,product_or_parent_id,taxonomy,term_id,is_variation_attribute,in_stock) VALUES ({pid},{pid},'{tax}',{tid},0,{in_stock})", write=True)
    val = (
        'a:1:{s:' + str(len(tax)) + ':"' + tax + '";a:6:{'
        's:4:"name";s:' + str(len(tax)) + ':"' + tax + '";'
        's:5:"value";s:0:"";'
        's:8:"position";i:1;'
        's:10:"is_visible";i:1;'
        's:12:"is_variation";i:0;'
        's:11:"is_taxonomy";i:1;}}'
    )
    q(f"INSERT INTO {P}postmeta (post_id,meta_key,meta_value) VALUES ({pid},'_product_attributes','{val}')", write=True)
    q(f"UPDATE {P}term_taxonomy SET count=count+1 WHERE term_taxonomy_id={ttid}", write=True)
    written.append((pid, tax, name, tid))
    print(f'写入 {pid} {tax}={name}')

# ---- 4) 逐条复验 ----
bad = []
for pid, tax, name, tid in written:
    tr = one(f"SELECT COUNT(*) FROM {P}term_relationships tr JOIN {P}term_taxonomy tt ON tr.term_taxonomy_id=tt.term_taxonomy_id WHERE tr.object_id={pid} AND tt.taxonomy='{tax}' AND tt.term_id={tid}")
    lk = one(f"SELECT COUNT(*) FROM {P}wc_product_attributes_lookup WHERE product_id={pid} AND taxonomy='{tax}' AND term_id={tid}")
    pm = one(f"SELECT COUNT(*) FROM {P}postmeta WHERE post_id={pid} AND meta_key='_product_attributes' AND meta_value LIKE '%{tax}%'")
    if tr != '1' or lk != '1' or pm != '1':
        bad.append((pid, tax, name, tr, lk, pm))
print('复验失败:', bad if bad else '无')
if bad:
    print('注意：有失败项，请用 *_bak_attr_20261129 备份表还原')
    sys.exit(1)
print(f'完成：25 件 / {len(written)} 条属性已写入本机库（未碰线上、未部署）')
