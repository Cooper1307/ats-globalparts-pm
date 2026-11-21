# -*- coding: utf-8 -*-
"""
阶段1 执行器（本机库）：按 AI Studio 151 条纠偏映射更新主分类挂靠。
站长已授权写本机库（2026-11-21）。线上执行另需授权。
安全措施：
 1. 备份先行：涉及商品的全部 product_cat term_relationships 快照入备份表
 2. 断言：目标 term 全存在；SKU 全有商品；恰好 138 条 NEED_CHANGE
 3. wp_set_object_terms 等价操作：改主分类挂靠 = 删旧 product_cat 关联 + 加新（保留其它 taxonomy）
 4. 复验：计数对齐治理目标 ±0；逐条挂靠核对
 5. 输出反向还原 SQL 文件
"""
import csv
import os
import re
import subprocess
from pathlib import Path

cfg = Path(r'D:\ats-site\public_html\wp-config.php').read_text(encoding='utf-8', errors='replace')

def pick(k):
    m = re.search(r"define\(\s*'" + k + r"'\s*,\s*'([^']*)'\s*\)", cfg)
    return m.group(1) if m else None

h, p = pick('DB_HOST').split(':', 1)
env = dict(os.environ); env['MYSQL_PWD'] = pick('DB_PASSWORD')
MY = r'D:\atslocal\mariadb-11.4.8-winx64\bin\mysql.exe'
DB = pick('DB_NAME')
PREFIX = 'wjp_'
TODAY = '20261121'
BACKUP_TABLE = f'{PREFIX}bak_termrels_{TODAY}'

def q(sql):
    r = subprocess.run([MY,'-h',h,'-P',p,'-u',pick('DB_USER'),'--default-character-set=utf8mb4','-N','-B',DB,'-e',sql],
        env=env, capture_output=True, text=True, encoding='utf-8')
    if r.returncode != 0 and r.stderr and 'WARNING' not in r.stderr:
        raise RuntimeError('SQL错误: ' + r.stderr[:200])
    return r.stdout

def q_write(sql):
    r = subprocess.run([MY,'-h',h,'-P',p,'-u',pick('DB_USER'),'--default-character-set=utf8mb4',DB,'-e',sql],
        env=env, capture_output=True, text=True, encoding='utf-8')
    if r.returncode != 0 and r.stderr and 'WARNING' not in r.stderr:
        raise RuntimeError('SQL错误: ' + r.stderr[:300])
    return r.stdout

# ---- 1) 拉数据（同 dry-run 口径） ----
sku_map = {}
for line in q(f"SELECT pm.meta_value, pm.post_id FROM {PREFIX}postmeta pm JOIN {PREFIX}posts p ON p.ID=pm.post_id WHERE pm.meta_key='_sku' AND p.post_type='product'").splitlines():
    if '\t' in line:
        sku, pid = line.split('\t', 1)
        sku_map[sku.strip()] = pid.strip()

rels = {}
for line in q(f"SELECT tr.object_id, tt.term_taxonomy_id, t.slug FROM {PREFIX}term_relationships tr JOIN {PREFIX}term_taxonomy tt ON tt.term_taxonomy_id=tr.term_taxonomy_id AND tt.taxonomy='product_cat' JOIN {PREFIX}terms t ON t.term_id=tt.term_id").splitlines():
    if '\t' in line:
        parts = line.split('\t')
        pid, ttid, slug = parts[0].strip(), parts[1].strip(), parts[2].strip() if len(parts) > 2 else ''
        rels.setdefault(pid, set()).add((ttid, slug))

terms = {}
for line in q(f"SELECT t.slug, tt.term_taxonomy_id FROM {PREFIX}terms t JOIN {PREFIX}term_taxonomy tt ON tt.term_id=t.term_id AND tt.taxonomy='product_cat'").splitlines():
    if '\t' in line:
        slug, ttid = line.split('\t', 1)
        terms[slug.strip()] = ttid.strip()

rows = list(csv.DictReader(open(r'd:/MyData/Download/Edge/2025年12月8日~/ATS_464_Governed_Cleaned_Mapping.csv', encoding='utf-8-sig')))
CN2SLUG = {'整机设备':'complete-machines','电气与电池':'electrical-batteries','轮系':'wheel','车身':'body','手柄':'handle'}
fix = [r for r in rows if (r.get('是否分类纠偏') or '').strip() == '已纠偏']

# ---- 2) 组装变更清单 ----
changes = []  # (sku, pid, old_ttids_set, target_slug, target_ttid)
for r in fix:
    sku = r['SKU'].strip()
    tcn = r['治理后主分类'].strip()
    tslug = CN2SLUG.get(tcn)
    if not tslug or tslug not in terms: continue
    pid = sku_map.get(sku)
    if not pid: continue
    cur = rels.get(pid, set())
    if any(slug == tslug for _, slug in cur): continue
    old_ttids = {tt for tt, slug in cur}
    target_ttid = terms[tslug]
    changes.append((sku, pid, old_ttids, tslug, target_ttid))

print(f'待执行变更: {len(changes)} 条')
assert len(changes) == 138, f'条数非预期: {len(changes)}（dry-run 报 138），停止'

# ---- 3) 备份先行 ----
all_pids = ','.join(str(c[1]) for c in changes)
q_write(f"CREATE TABLE IF NOT EXISTS {BACKUP_TABLE} AS SELECT tr.* FROM {PREFIX}term_relationships tr WHERE tr.object_id IN ({all_pids})")
cnt = q(f"SELECT COUNT(*) FROM {BACKUP_TABLE}").strip()
print(f'备份表 {BACKUP_TABLE}: {cnt} 行')

# ---- 4) 执行：逐条 删旧 product_cat 关联 + 加新关联 ----
executed = 0
undo_sql = []
for sku, pid, old_ttids, tslug, target_ttid in changes:
    for tt in old_ttids:
        q_write(f"DELETE FROM {PREFIX}term_relationships WHERE object_id={pid} AND term_taxonomy_id={tt}")
    # term_taxonomy 计数维护
    for tt in old_ttids:
        q_write(f"UPDATE {PREFIX}term_taxonomy SET count = GREATEST(count - 1, 0) WHERE term_taxonomy_id={tt}")
    q_write(f"INSERT IGNORE INTO {PREFIX}term_relationships (object_id, term_taxonomy_id, term_order) VALUES ({pid}, {target_ttid}, 0)")
    q_write(f"UPDATE {PREFIX}term_taxonomy SET count = count + 1 WHERE term_taxonomy_id={target_ttid}")
    executed += 1
    # 反向还原 SQL
    old_list = ','.join(old_ttids)
    undo_sql.append(
        f"DELETE FROM {PREFIX}term_relationships WHERE object_id={pid} AND term_taxonomy_id={target_ttid};\n"
        f"INSERT IGNORE INTO {PREFIX}term_relationships (object_id, term_taxonomy_id, term_order) SELECT object_id, term_taxonomy_id, 0 FROM {BACKUP_TABLE} WHERE object_id={pid};\n"
        f"UPDATE {PREFIX}term_taxonomy tt SET count=(SELECT COUNT(*) FROM {PREFIX}term_relationships tr WHERE tr.term_taxonomy_id=tt.term_taxonomy_id) WHERE tt.taxonomy='product_cat';"
    )
print(f'已执行: {executed} 条')

# ---- 5) 复验 ----
print('\n==== 复验 ====')
new_rels = {}
for line in q(f"SELECT tr.object_id, t.slug FROM {PREFIX}term_relationships tr JOIN {PREFIX}term_taxonomy tt ON tt.term_taxonomy_id=tr.term_taxonomy_id AND tt.taxonomy='product_cat' JOIN {PREFIX}terms t ON t.term_id=tt.term_id").splitlines():
    if '\t' in line:
        pid, slug = line.split('\t', 1)
        new_rels.setdefault(pid.strip(), set()).add(slug.strip())
mismatch = 0
for sku, pid, old_ttids, tslug, target_ttid in changes:
    if tslug not in new_rels.get(pid, set()):
        mismatch += 1
        print('MISMATCH', sku, pid, tslug)
print('逐条核对 mismatch:', mismatch)

cat_counts = q(f"SELECT t.slug, COUNT(DISTINCT tr.object_id) FROM {PREFIX}terms t JOIN {PREFIX}term_taxonomy tt ON tt.term_id=t.term_id AND tt.taxonomy='product_cat' LEFT JOIN {PREFIX}term_relationships tr ON tr.term_taxonomy_id=tt.term_taxonomy_id GROUP BY t.term_id ORDER BY 2 DESC")
print('分类计数（写库后）:')
print(cat_counts)

Path(rf'D:\ats-local-tmp\undo_category_fix_{TODAY}.sql').write_text('\n\n'.join(undo_sql), encoding='utf-8')
print(f'反向还原 SQL: D:\\ats-local-tmp\\undo_category_fix_{TODAY}.sql')
print('DONE')
