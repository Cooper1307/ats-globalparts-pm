# -*- coding: utf-8 -*-
"""
阶段2 执行器（本机库）：商品详情页规格化重建（站长已授权本机先行）。
把 464 条 CSV 的规格键值文本重写为结构化 HTML 规格表，写入 post_content。
安全措施：
 1. 逐商品备份原 post_content 到备份表 ats_bak_postcontent_20261122
 2. 解析跳过键：Warranty / Warranty Period / Volume pricing / Condition（合规已清或无信息量）
 3. 只更新 post_content；不碰 title / meta / 图片 / 分类
 4. 幂等：重复运行先清已有重建标记（检测 '<table class="ats-spec-table">' 存在则跳过）
 5. 输出反向还原 SQL
"""
import csv
import os
import re
import subprocess
import sys
from pathlib import Path

cfg = Path(r'D:\ats-site\public_html\wp-config.php').read_text(encoding='utf-8', errors='replace')

def pick(k):
    m = re.search(r"define\(\s*'" + k + r"'\s*,\s*'([^']*)'\s*\)", cfg)
    return m.group(1) if m else None

h, p = pick('DB_HOST').split(':', 1)
env = dict(os.environ); env['MYSQL_PWD'] = pick('DB_PASSWORD')
MY = r'D:\atslocal\mariadb-11.4.8-winx64\bin\mysql.exe'
DB = pick('DB_NAME')
PFX = 'wjp_'
DRY = os.environ.get('DRY', '0') == '1'

def q(sql):
    r = subprocess.run([MY,'-h',h,'-P',p,'-u',pick('DB_USER'),'--default-character-set=utf8mb4','-N','-B',DB,'-e',sql],
        env=env, capture_output=True, text=True, encoding='utf-8')
    return r.stdout

def w(sql):
    r = subprocess.run([MY,'-h',h,'-P',p,'-u',pick('DB_USER'),'--default-character-set=utf8mb4',DB,'-e',sql],
        env=env, capture_output=True, text=True, encoding='utf-8')
    if r.returncode != 0 and r.stderr and 'WARNING' not in r.stderr:
        raise RuntimeError('SQL: ' + r.stderr[:200])
    return r.stdout

# ---- 1) 已知键表（长键优先匹配） ----
KNOWN = sorted([
    'Forklift Attachments & Parts Type', 'Forklift Attachments type', 'Battery voltage (V/AH)',
    'Fork height,lowered', 'Forklift Attachments Type', 'Warranty Period', 'Place of Origin',
    'Applicable Industries', 'Forklift Battery Type', 'Load centre distance', 'Operating Mode',
    'Terrain Adaptability', 'Forklift Turning radius', 'Volume pricing', 'Model Number',
    'Forklift Tyre', 'Forklift Attachments', 'Brand Name', 'Certification', 'Lifting height',
    'Lifting Height', 'Max Lifting Height', 'Min Turning Radius', 'Load Capacity', 'Rated Load',
    'Fork Length', 'Fork Width', 'Fork Size', 'Side Shifter', 'Drive Type', 'Power Source',
    'Service Weight', 'Machine Weight', 'Self-weight', 'Overall Dimension', 'Overall dimensions',
    'Overall Height', 'Overall Length', 'Overall width', 'Travel Speed', 'Turning Radius',
    'Front Wheel Distance', 'Lift Drive / Actuation', 'Gradeability', 'Wheelbase', 'Weight (kg)',
    'Condition', 'Material', 'Warranty', 'Type', 'Weight', 'Color', 'Size',
], key=len, reverse=True)
EXCLUDE = {'Warranty', 'Warranty Period', 'Volume pricing', 'Condition'}

def parse_specs(d):
    """按已知键切分规格文本。返回 [(key, value)]。"""
    positions = []
    for k in KNOWN:
        for m in re.finditer(re.escape(k) + r'\s*[:：]\s*', d):
            positions.append((m.start(), m.end(), k))
    positions.sort()
    # 去重叠：同起点只留一个；后一个起点若在前一个值区间的虚位置可共存
    seen_starts = set()
    cleaned = []
    for s, e, k in positions:
        if s in seen_starts:
            continue
        seen_starts.add(s)
        cleaned.append((s, e, k))
    result = []
    EXCLUDE_PREFIX = ('Warranty', 'Volume pricing', 'Condition')
    for idx, (s, e, k) in enumerate(cleaned):
        if any(k == x or k.startswith(x) for x in EXCLUDE_PREFIX):
            continue
        end = cleaned[idx + 1][0] if idx + 1 < len(cleaned) else len(d)
        val = d[e:end].strip()
        vm = re.search(r'Volume pricing', val)
        if vm:
            val = val[:vm.start()].strip().rstrip(',; ')
        if len(val) > 120:
            val = val[:120].rstrip(',; ')
        if not val or val.lower() in ('none', '/', '-', 'n/a'):
            continue
        result.append((k, val))
    return result

def esc(s):
    BS = chr(92)
    return s.replace(BS, BS*2).replace("'", "''")

# ---- 2) 读取 CSV 与库内 SKU 映射 ----
rows = list(csv.DictReader(open(r'd:\MyData\projects\02_独立站\全店商品_统一导入_464条_20261109.csv', encoding='utf-8-sig')))
sku_map = {}
for line in q(f"SELECT pm.meta_value, pm.post_id FROM {PFX}postmeta pm JOIN {PFX}posts p ON p.ID=pm.post_id WHERE pm.meta_key='_sku' AND p.post_type='product'").splitlines():
    if '\t' in line:
        sku, pid = line.split('\t', 1)
        sku_map[sku.strip()] = pid.strip()
print('库内 SKU 商品:', len(sku_map))

# ---- 3) 备份表 ----
w(f"CREATE TABLE IF NOT EXISTS {PFX}bak_postcontent_{TODAY if False else '20261122'} LIKE {PFX}posts")
w(f"CREATE TABLE IF NOT EXISTS {PFX}bak_postcontent_20261122 (bak_time datetime, post_id bigint, post_content longtext)")

# ---- 4) 逐商品重建 ----
BACKUP_IDS = []
done = skip = no_change = 0
undo_sql = []
for r in rows:
    sku = (r.get('SKU') or '').strip()
    pid = sku_map.get(sku)
    if not pid:
        continue
    desc = (r.get('Description') or '').strip()
    specs = parse_specs(desc)
    if len(specs) < 2:
        skip += 1
        continue
    cur = q(f"SELECT post_content FROM {PFX}posts WHERE ID={pid}").strip()
    if '<table class="ats-spec-table">' in cur:
        skip += 1
        continue
    # 备份
    BACKUP_IDS.append(pid)
    w(f"INSERT INTO {PFX}bak_postcontent_20261122 (bak_time, post_id, post_content) SELECT NOW(), ID, post_content FROM {PFX}posts WHERE ID={pid}")
    # 构造新 post_content：标题行 + 规格表 + 原文折叠
    name = (r.get('Name') or '').strip()
    title_clean = re.sub(r'\b(?:Hot\s*Sale|Low\s*Cost|Cheap|Best\s*Price|Factory\s*Direct|Factory\s*Price|Factory\s*Supply|High\s*Quality|Durable|Free\s*Shipping|Customizable|New\s*Top\s*Sellers?|Made\s+in\s+China)\b', '', name, flags=re.I)
    title_clean = re.sub(r'\s{2,}', ' ', title_clean).strip(' ,-')
    trs = ''.join(
        f'<tr><th style="padding:6px 10px;background:#f4f7fb;text-align:left;width:40%;font-weight:600">{esc(k)}</th>'
        f'<td style="padding:6px 10px;border-bottom:1px solid #e8e8e8">{esc(v)}</td></tr>'
        for k, v in specs)
    blocks = [
        f'<h3>Specifications</h3>',
        f'<table class="ats-spec-table" style="width:100%;border-collapse:collapse;font-size:13px">{trs}</table>',
        f'<details style="margin-top:12px"><summary style="cursor:pointer;font-weight:600">Raw specifications text</summary>'
        f'<p style="white-space:pre-wrap;font-size:12px;color:#666">{esc(desc)}</p></details>',
    ]
    new_content = '\n'.join(blocks)
    undo_sql.append(f"-- PID {pid} ({sku})\nUPDATE {PFX}posts SET post_content='{esc(cur)}' WHERE ID={pid};")
    if DRY:
        done += 1
        continue
    w(f"UPDATE {PFX}posts SET post_content='{esc(new_content)}' WHERE ID={pid}")
    done += 1

print(f'重建完成: {done} 件 | 跳过(键值<2 或已重建): {skip}')
print(f'备份件数: {len(BACKUP_IDS)}')
Path(rf'D:\ats-local-tmp\undo_postcontent_20261122.sql').write_text('\n\n'.join(undo_sql), encoding='utf-8')
print('反向还原 SQL: D:\\ats-local-tmp\\undo_postcontent_20261122.sql')
print('DONE')
