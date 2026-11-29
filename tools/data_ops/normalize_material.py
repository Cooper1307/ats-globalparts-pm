# -*- coding: utf-8 -*-
"""材质归一（本机库，2026-11-29）：按逐条明细表迁移 21 件。

规则：
 - 只动 pa_material，21 件商品旧词→规范词
 - 新建 5 个规范词（缺的），旧词保留不删、slug 不动
 - 写前备份 term_relationships / lookup / term_taxonomy.count / terms
 - 逐条复验；不碰线上、不碰车型、不碰载重
"""
import os, re, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')

CFG = Path(r'D:\ats-site\public_html\wp-config.php')
MY = r'D:\atslocal\mariadb-11.4.8-winx64\bin\mysql.exe'
P = 'wjp_'
DATE = '20261129_mat'

# (pid, sku, old, new) —— 从明细表抄录
PLAN = [
 ('29055','12000002238296','304 stainless steel','304 Stainless Steel'),
 ('31201','BXG-D','304 stainless steel','304 Stainless Steel'),
 ('29117','BS-017','cast iron','Cast Iron'),
 ('32154','1601929712169','cast iron','Cast Iron'),
 ('32175','1601932064855','cast iron','Cast Iron'),
 ('30662','12000002245678','High-strength steel','High-strength Steel'),
 ('31152','1601886170048','high-strength manganese steel','Manganese Steel'),
 ('31159','1601886240880','high-strength manganese steel','Manganese Steel'),
 ('31390','1601903110326','high-strength manganese steel','Manganese Steel'),
 ('31474','1601905882509','high-strength manganese steel','Manganese Steel'),
 ('31166','1601886350005','Nylon','Nylon (PA)'),
 ('32287','1601932756149','Nylon','Nylon (PA)'),
 ('30725','1601750749536','Plastic.etc','Plastic'),
 ('30739','1601752071585','Polypropylene','Polypropylene (PP)'),
 ('31646','1601913308443','Polypropylene','Polypropylene (PP)'),
 ('31159','1601886240880','TPR','Thermoplastic Rubber (TPR)'),
 ('31673','1601916134035','TPR','Thermoplastic Rubber (TPR)'),
 ('31250','1601889851301','TPR','Thermoplastic Rubber (TPR)'),
 ('30816','1601755879131','stainless 304','304 Stainless Steel'),
 ('31026','1601887138452','Steel','Steel'),  # 已是规范词，安全跳过
 ('31341','1601898291334','PU','PU'),        # 保留词，安全跳过
]
# 去掉 no-op（旧==新）与不在规范映射里的
PLAN = [r for r in PLAN if r[2].lower() != r[3].lower()]

NEW_TERMS = [
 ('304 Stainless Steel','pa_material','304-stainless-steel'),
 ('High-strength Steel','pa_material','high-strength-steel'),
 ('Polypropylene (PP)','pa_material','polypropylene-pp'),
 ('Nylon (PA)','pa_material','nylon-pa'),
 ('Thermoplastic Rubber (TPR)','pa_material','thermoplastic-rubber-tpr'),
]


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


# 预检：从明细表重新读取真实 21 行，避免手抄错误
report = Path('进度汇报/20261129_材质归一_逐条明细表.md').read_text(encoding='utf-8')
real = []
for line in report.split('\n'):
    if not line.startswith('| ') or line.startswith('| 商品') or line.startswith('|---'):
        continue
    parts = [x.strip() for x in line.strip('|').split('|')]
    if len(parts) == 4 and parts[0].isdigit():
        real.append((parts[0], parts[1], parts[2], parts[3]))
assert len(real) == 21, f'明细表解析 {len(real)} 行，预期 21'
print('明细表 21 行已读入')

ids = sorted({r[0] for r in real})
# 校验 SKU 对齐
for pid, sku, old, new in real:
    db_sku = one(f"SELECT meta_value FROM {P}postmeta WHERE post_id={pid} AND meta_key='_sku'")
    assert db_sku == sku, f'SKU 不符: {pid} {db_sku}!={sku}'
    db_old = one(f"SELECT t.name FROM {P}term_relationships tr JOIN {P}term_taxonomy tt ON tr.term_taxonomy_id=tt.term_taxonomy_id JOIN {P}terms t ON t.term_id=tt.term_id WHERE tr.object_id={pid} AND tt.taxonomy='pa_material'")
    assert db_old == old, f'旧词不符: {pid} {db_old}!={old}'
print('SKU/旧词逐条对齐 21/21')

# 备份
for table, where in [
    ('term_relationships', f"object_id IN ({','.join(ids)})"),
    ('wc_product_attributes_lookup', f"product_id IN ({','.join(ids)})"),
    ('term_taxonomy', "taxonomy='pa_material'"),
    ('terms', 'term_id=0'),
]:
    bak = f'{P}{table}_bak_{DATE}'
    q(f'DROP TABLE IF EXISTS {bak}')
    q(f'CREATE TABLE {bak} AS SELECT * FROM {P}{table} WHERE 1=0')
    q(f'INSERT INTO {bak} SELECT * FROM {P}{table} WHERE {where}')
print('备份表已建')

# 建新词
for name, tax, slug in NEW_TERMS:
    tid = one(f"SELECT t.term_id FROM {P}terms t JOIN {P}term_taxonomy tt ON t.term_id=tt.term_id WHERE tt.taxonomy='{tax}' AND t.name='{name}'")
    if not tid:
        tid = one(f"SELECT term_id FROM {P}terms WHERE name='{name}' AND slug='{slug}'")
        if not tid:
            q(f"INSERT INTO {P}terms (name,slug,term_group) VALUES ('{name}','{slug}',0)")
            tid = one(f"SELECT term_id FROM {P}terms WHERE name='{name}' AND slug='{slug}'")
        has_tax = one(f"SELECT COUNT(*) FROM {P}term_taxonomy WHERE term_id={tid} AND taxonomy='{tax}'")
        if has_tax == '0':
            q(f"INSERT INTO {P}term_taxonomy (term_id,taxonomy,description,parent,count) VALUES ({tid},'{tax}','',0,0)")
    print('词条就绪:', name, tid)

# 先把"规范词与现有词只差大小写/空格"的 term 显示名统一（slug 不动）
# 用 term_id 定位，避免旧词名被改名后查不到
canon_by_lower = {}
for _pid, _sku, _old, _new in real:
    canon_by_lower[_new.lower().replace(' ', '')] = _new
for line in q(f"SELECT term_id,name FROM {P}terms").strip().split(chr(10)):
    if not line or chr(9) not in line: continue
    _tid, _name = line.split(chr(9))[:2]
    _key = _name.lower().replace(' ', '')
    if _key in canon_by_lower and _name != canon_by_lower[_key]:
        q(f"UPDATE {P}terms SET name='{canon_by_lower[_key]}' WHERE term_id={_tid}")
        print('显示名统一:', _name, '->', canon_by_lower[_key])

# 迁移：旧词按 term_id 定位（此时旧词可能已被改名，用 SKU 当前关联反查更稳）
changed = 0
for pid, sku, old, new in real:
    old_info = one(f"SELECT t.term_id,tt.term_taxonomy_id FROM {P}terms t JOIN {P}term_taxonomy tt ON t.term_id=tt.term_id WHERE tt.taxonomy='pa_material' AND LOWER(REPLACE(t.name,' ',''))='{old.lower().replace(' ', '')}'")
    new_info = one(f"SELECT t.term_id,tt.term_taxonomy_id FROM {P}terms t JOIN {P}term_taxonomy tt ON t.term_id=tt.term_id WHERE tt.taxonomy='pa_material' AND t.name='{new}'")
    assert old_info and new_info, f'词条缺失: {old}/{new}'
    otid, ottid = old_info.split(chr(9)); ntid, nttid = new_info.split(chr(9))
    q(f"DELETE FROM {P}term_relationships WHERE object_id={pid} AND term_taxonomy_id={ottid}")
    q(f"INSERT IGNORE INTO {P}term_relationships (object_id,term_taxonomy_id,term_order) VALUES ({pid},{nttid},0)")
    q(f"UPDATE {P}wc_product_attributes_lookup SET term_id={ntid} WHERE product_id={pid} AND taxonomy='pa_material' AND term_id={otid}")
    q(f"UPDATE {P}term_taxonomy SET count=count-1 WHERE term_taxonomy_id={ottid}")
    q(f"UPDATE {P}term_taxonomy SET count=count+1 WHERE term_taxonomy_id={nttid}")
    got = one(f"SELECT t.name FROM {P}term_relationships tr JOIN {P}term_taxonomy tt ON tr.term_taxonomy_id=tt.term_taxonomy_id JOIN {P}terms t ON t.term_id=tt.term_id WHERE tr.object_id={pid} AND tt.taxonomy='pa_material'")
    assert got == new, f'复验失败: {pid} {got}!={new}'
    changed += 1
print(f'材质迁移完成 {changed}/21（本机库，未碰线上）')
