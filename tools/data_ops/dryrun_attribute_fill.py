# -*- coding: utf-8 -*-
"""149 件无属性商品：属性候选清单（只读）。

按 2026-11-29 站长拍板的词表规则，从本机库（已同步线上）逐条生成
载重 / 车型 / 材质候选，分 A/B/C 三档输出 Markdown 报告。

只读保证：脚本只执行 SELECT；写出的唯一文件是 进度汇报/*.md 报告。
不写库、不建词、不改商品、不部署。

用法：python tools/data_ops/dryrun_attribute_fill.py
"""
import os
import re
import html
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

ROOT = Path(__file__).resolve().parents[2]
CFG = Path(r'D:\ats-site\public_html\wp-config.php')
MY = r'D:\atslocal\mariadb-11.4.8-winx64\bin\mysql.exe'
REPORT = ROOT / '进度汇报' / '20261129_属性候选清单_只读.md'


def pick_cfg(k):
    m = re.search(r"define\(\s*'" + k + r"'\s*,\s*'([^']*)'\s*\)",
                  CFG.read_text(encoding='utf-8', errors='replace'))
    return m.group(1) if m else None


HOST, PORT = (pick_cfg('DB_HOST') or '127.0.0.1:3307').split(':', 1)
DB = pick_cfg('DB_NAME')
ENV = dict(os.environ)
ENV['MYSQL_PWD'] = pick_cfg('DB_PASSWORD') or ''


def q(sql):
    r = subprocess.run([MY, '-h', HOST, '-P', PORT, '-u', pick_cfg('DB_USER'),
                        '--default-character-set=utf8mb4', '-N', '-B', DB, '-e', sql],
                       env=ENV, capture_output=True)
    if r.returncode:
        raise RuntimeError('SQL 失败: ' + r.stderr.decode('utf-8', 'replace')[:300])
    return r.stdout.decode('utf-8', 'replace')


def spec_fields(content):
    """从 post_content 抽 spec table 键值对（仅用于证据，不写回）。"""
    out = {}
    for m in re.finditer(r'<th[^>]*>(.*?)</th>\s*<td[^>]*>(.*?)</td>', content, re.S):
        k = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip().lower()
        v = html.unescape(re.sub(r'<[^>]+>', '', m.group(2))).strip()
        out.setdefault(k, []).append(v)
    # 纯文本规格（无 table）的 "Key: value" 行
    text = re.sub(r'<[^>]+>', ' ', content)
    for line in text.split('\\n'):
        if ':' in line:
            k, v = line.split(':', 1)
            k, v = k.strip().lower(), v.strip()
            if k and len(k) < 45 and k not in out:
                out[k] = [v]
    return out


# ---------- 读数据（全 SELECT） ----------
ids = [x for x in q("""
SELECT p.ID FROM wjp_posts p
LEFT JOIN wjp_term_relationships tr ON p.ID=tr.object_id
LEFT JOIN wjp_term_taxonomy tt ON tr.term_taxonomy_id=tt.term_taxonomy_id
WHERE p.post_type='product' AND p.post_status='publish'
GROUP BY p.ID HAVING SUM(CASE WHEN tt.taxonomy IN
('pa_capacity','pa_material','pa_vehicle-model') THEN 1 ELSE 0 END)=0
""").strip().split('\n') if x.strip()]

rows = {}
for line in q("SELECT ID,post_title,post_content,post_excerpt FROM wjp_posts WHERE post_type='product' AND post_status='publish'").split('\n'):
    parts = line.split('\t', 3)
    if len(parts) == 4:
        rows[parts[0]] = (parts[1], parts[2], parts[3])

skus = {}
for line in q("SELECT post_id,meta_value FROM wjp_postmeta WHERE meta_key='_sku'").split('\n'):
    parts = line.split('\t', 1)
    if len(parts) == 2:
        skus[parts[0]] = parts[1]


# ---------- 规则 ----------
# 载重黑名单：电池型号、电压安时、载荷中心距、自重、尺寸、型号片段、配件适配
CAP_BLACK = re.compile(
    r'(?i)(?:6-EVF-\d+T|\b\d+V\d+Ah\b|\b\d+V\d+A\b|load[ -]?centre|load[ -]?center|'
    r'self-weight|weight\s*\(kg\)|\bfit for\b|\brated\b|\d+\s*\*\s*\d+|'
    r'\b\d+x\d+mm\b|\bCPD[A-Z]?\d+|\bCBD\d+|\bXG\d+|\bFD\d+|\bFork Teeth\b)'
)
# 载重值：数字 + ton/tons/t/kg，忽略大小写
CAP_VAL = re.compile(r'(?i)(?<![\w-])(\d+(?:\.\d+)?)\s*(tons?|t|kg)\b')
# 区间/多值
CAP_RANGE = re.compile(r'\d+(?:\.\d+)?\s*[-–]\s*\d+(?:\.\d+)?\s*(?:tons?|t|kg)\b', re.I)

# 站长 2026-11-29 复核后逐条排除的误判/存疑候选（B 档）。
# 这些商品即使规则命中也不入候选清单，理由写在这里便于复核。
MANUAL_EXCLUDE = {
    # 键 = 商品 ID；值 = {维度: 排除原因}；维度用 all 表示整件排除
    '29111': {'vehicle': '升降台车，不是高空作业平台，Scissor Lift 候选排除'},
    '32336': {'vehicle': '升降台车，不是高空作业平台，Scissor Lift 候选排除'},
    '29730': {'vehicle': '电池配件，Pallet Jack 只是适配车型，车型候选排除'},
    '30222': {'vehicle': '标题 Fully Electric 与 Manual Truck 矛盾，车型候选排除'},
    '31068': {'vehicle': '全电动剪叉托盘车，不是手动，Manual Pallet Truck 排除'},
    '31944': {'capacity': '汽车维修千斤顶，非叉车配件，载重 2 T 排除'},
    '32105': {'capacity': '叉车转向轮毂配件，3.5 Ton 是适配吨位，载重排除'},
    '32273': {'material': '轮胎配件（钢圈是部件），规格表 Steel 不代表整机材质，材质排除'},
    '29574': {'material': 'Nylon 指轮子材质，按拍板不算整机材质，材质候选排除（载重 350 kg 保留）'},
    '32042': {'material': '转向节配件，304 Stainless Steel 不是整机材质，材质候选排除'},
    '32315': {'material': '门把手/柜把手，非配件整机，Nylon 材质候选排除'},
}

# 配件词（出现即认为载重是"适配"而非自身）
PART_WORDS = re.compile(
    r'(?i)\b(battery|tire|tyre|load wheel|forks?|brake|bearing|motor|chain|roller|pin|'
    r'shaft|castor|tie rod|bushing|cover|switch|controller|sensor|cable|hose|seal)\b'
)

# 整机 vs 配件：高置信整机关键词
WHOLE_WORDS = re.compile(
    r'(?i)\b(forklift|pallet truck|pallet jack|stacker|scissor lift|aerial work|'
    r'lift table|drum truck|drum handler|fork lift)\b'
)

# 车型别名（按优先级）
VEH_RULES = [
    ('Reach Truck', re.compile(r'(?i)\breach truck\b')),
    ('Electric Stacker', re.compile(r'(?i)\b(electric pallet stacker|walkie stacker|electric stacker|walk-behind stacker)\b')),
    ('Electric Pallet Truck', re.compile(r'(?i)\b(electric pallet truck|powered pallet|full electric pallet|ride-on pallet)\b')),
    ('Manual Pallet Truck', re.compile(r'(?i)\b(manual pallet truck|hand pallet|manual truck|pallet jack)\b')),
]
VEH_GENERIC = re.compile(r'(?i)\b(forklift|muletto|transpallet|truck|lift)\b')
SCAFFOLD = re.compile(r'(?i)\b(scissor lift|aerial work platform|scissor high lift|high lift pallet)\b')
PART_VEH_BLOCK = re.compile(r'(?i)\b(conveyor roller|roller chain|hollow pin|bearing|pin|battery|tire|tyre)\b')

# 材质规范词与别名（只收整机材质；部件词不映射）
MAT_MAP = {
    '304 Stainless Steel': ['304 stainless steel', 'stainless 304', '304'],
    'Stainless Steel': ['stainless steel'],
    'Carbon Steel': ['carbon steel'],
    'Steel': ['steel'],
    'Manganese Steel': ['manganese steel', 'high-strength manganese steel'],
    'High-strength Steel': ['high-strength steel'],
    'Alloy Steel': ['alloy steel'],
    'Cast Iron': ['cast iron'],
    'Aluminum': ['aluminum'],
    'Metal': ['metal'],
    'Plastic': ['plastic'],
    'ABS': ['abs'],
    'Polypropylene (PP)': ['polypropylene'],
    'Nylon (PA)': ['nylon'],
    'Thermoplastic Rubber (TPR)': ['thermoplastic rubber', 'tpr'],
    'Rubber': ['rubber'],
    'Phenolic': ['phenolic'],
    'Wood': ['wood', 'plywood'],
    'Activated Carbon': ['activated carbon'],
}
MAT_HOLD = re.compile(r'(?i)\b(bearing steel|carbon fib(?:re|er)|316|food-grade|pu wheel|'
                      r'steel core polyurethane|polyurethane|none|other|material handling)\b')
# 部件材质词，不算整机材质
PART_MAT = re.compile(r'(?i)\b(forklift tyre|tyre|tire|roller material|wheel material|battery)\b')


def norm_cap(num, unit):
    u = unit.lower()
    kg = float(num) * (1000 if u in ('t', 'ton', 'tons') else 1)
    if kg < 1000:
        n = int(kg) if kg == int(kg) else kg
        return f'{n} kg'
    t = kg / 1000
    return f'{t:g} T'


def analyze(pid, title, content, excerpt):
    result = {'capacity': [], 'vehicle': [], 'material': [], 'blacklist': []}
    # 站长复核排除：只剔除指定维度，其余维度照常生成候选
    for dim, reason in MANUAL_EXCLUDE.get(pid, {}).items():
        result['blacklist'].append('站长复核排除：' + reason)
        if dim == 'all':
            return result
    excluded_dims = set(MANUAL_EXCLUDE.get(pid, {}))
    fields = spec_fields(content)

    # 先做整机/配件与型号判定，供三维度共用
    is_whole = bool(WHOLE_WORDS.search(title))
    is_part = bool(PART_WORDS.search(title))
    model_noise = bool(re.search(r'(?i)\b\d{4,}[A-Z]?\d*[A-Z]*T\b|\b[A-Z]+\d+T\b', title))

    # ---- 载重 ----
    # 先看规格表字段名：命中黑名单字段就不从正文取数
    cap_field_hit = False
    for k, vals in fields.items():
        if CAP_BLACK.search(k) or 'load' in k or 'capacity' in k:
            cap_field_hit = True
            result['blacklist'].append(
                f'载重：规格表字段 `{k}` = {vals[0][:40]}（载荷中心距/自重/适配值，不是额定载重）')

    if CAP_RANGE.search(title):
        result['blacklist'].append('载重：标题含区间/多型号，不能挂单一值')

    matches = [m for m in CAP_VAL.finditer(title) if not CAP_BLACK.search(m.group(0))]
    # 剔除型号包围的数字：前后紧挨字母/连字符的更可能是型号
    clean = []
    for m in matches:
        s, e = m.span()
        left = title[max(0, s - 12):s]
        right = title[e:e + 12]
        if CAP_BLACK.search(left) or CAP_BLACK.search(right):
            result['blacklist'].append(f'载重：`{m.group(0)}` 紧邻型号/噪声，不取')
            continue
        clean.append(m)

    # 型号噪声（如 10311T、6-EVF-59T）：整条标题含长数字型号时，
    # 只允许独立带空格的 "数字 + ton/tons/kg" 写法通过（如 "3 Ton"）。
    if model_noise:
        kept = [m for m in clean if re.search(r'(?i)\b(tons?|kg)\b', m.group(0))
                and not re.match(r'(?i)^[\d.]+t$', m.group(0))]
        for m in clean:
            if m not in kept:
                result['blacklist'].append(f'载重：`{m.group(0)}` 疑似型号/电池号，不取')
        clean = kept

    if clean:
        vals = {norm_cap(m.group(1), m.group(2)) for m in clean}
        if len(vals) > 1:
            result['blacklist'].append(f'载重：标题出现多个值 {sorted(vals)}，不取')
        elif is_part:
            result['blacklist'].append(
                f'载重：配件标题（{sorted(vals)[0]} 是适配机型吨位，不是自身载重），不取')
        else:
            confidence = 'A' if is_whole and not is_part else 'B'
            if 'capacity' not in excluded_dims:
                result['capacity'].append((confidence, sorted(vals)[0],
                                       f'标题「{clean[0].group(0)}」；整机={is_whole}，配件={is_part}'))
    elif not cap_field_hit:
        result['blacklist'].append('载重：标题无可靠 ton/kg，规格表无 Load Capacity 字段')

    # ---- 车型 ----
    veh_hits = [name for name, pat in VEH_RULES if pat.search(title)]
    if PART_VEH_BLOCK.search(title) and not WHOLE_WORDS.search(title):
        result['blacklist'].append('车型：配件标题（输送辊/轴承/电池/销轴等），不挂车型')
    elif SCAFFOLD.search(title):
        if re.search(r'(?i)\b(scissor lift|aerial work platform)\b', title):
            result['blacklist'].append('车型：高空作业平台，按拍板只补载重、车型留空；Scissor Lift 候选另记')
            if 'vehicle' not in excluded_dims:
                result['vehicle'].append(('B', 'Scissor Lift', '待建词候选：高空作业平台（6 件之一）'))
        else:
            result['blacklist'].append('车型：剪叉高托盘车，归属未定，留空')
    elif veh_hits:
        if 'vehicle' not in excluded_dims:
                result['vehicle'].append(('B', ' / '.join(veh_hits), f'标题命中 {len(veh_hits)} 个车型别名'))
    elif VEH_GENERIC.search(title):
        result['blacklist'].append('车型：只有 forklift/truck 泛词，不算命中')
    else:
        result['blacklist'].append('车型：标题无车型线索')

    # ---- 材质 ----
    mat_field = None
    for k, vals in fields.items():
        if k == 'material' and len(vals) == 1:
            v = html.unescape(vals[0]).replace('&amp;amp;', '&').strip()
            mat_field = v
            break
    if mat_field:
        if PART_MAT.search(mat_field) or ':' in mat_field or len(mat_field) > 40:
            result['blacklist'].append(f'材质：字段值 `{mat_field[:40]}` 是部件/多角色值，不自动取')
        elif MAT_HOLD.search(mat_field):
            result['blacklist'].append(f'材质：字段值 `{mat_field[:40]}` 命中保留词/词表外，进人工队列')
        else:
            found = [canon for canon, aliases in MAT_MAP.items()
                     if any(re.search(r'(?i)(?:^|[^a-z])' + re.escape(a) + r'(?:[^a-z]|$)', mat_field)
                            for a in aliases)]
            # 优先最具体的词（如 304 Stainless Steel 优先于 Steel）
            found.sort(key=lambda x: -max(len(a) for a in MAT_MAP[x]))
            if len(found) == 1:
                if 'material' not in excluded_dims:
                    result['material'].append(('A', found[0], f'规格表 Material = `{mat_field}`'))
            elif len(found) > 1:
                result['blacklist'].append(f'材质：字段值 `{mat_field}` 命中多个规范词，进人工')
            else:
                result['blacklist'].append(f'材质：字段值 `{mat_field}` 不在规范词表，进人工')
    else:
        # 从标题取整机材质，谨慎：标题有部件词则拒
        if PART_MAT.search(title) or is_part:
            result['blacklist'].append('材质：标题是配件或部件材质词（轮胎/轮/电池/盖板/手柄/转向节），不取')
        elif MAT_HOLD.search(title):
            result['blacklist'].append('材质：标题命中 Food-Grade/316/Bearing Steel/Carbon Fibre 保留词，进人工')
        else:
            found = [canon for canon, aliases in MAT_MAP.items()
                     if any(re.search(r'(?i)(?:^|[^a-z])' + re.escape(a) + r'(?:[^a-z]|$)', title)
                            for a in aliases)]
            if len(found) == 1:
                if 'material' not in excluded_dims:
                    result['material'].append(('B', found[0], f'标题命中材质词（{found[0]}）'))
            elif len(found) > 1:
                result['blacklist'].append(f'材质：标题命中多个词 {found}，进人工')
            else:
                result['blacklist'].append('材质：标题无可靠整机材质词')
    return result


# ---------- 执行 ----------
records = []
for pid in ids:
    title, content, excerpt = rows[pid]
    rec = analyze(pid, title, content, excerpt)
    rec['id'] = pid
    rec['title'] = title
    rec['sku'] = skus.get(pid, '')
    records.append(rec)


def tier(r):
    for k in ('capacity', 'vehicle', 'material'):
        for item in r[k]:
            if item[0] == 'A':
                return 'A'
    for k in ('capacity', 'vehicle', 'material'):
        for item in r[k]:
            if item[0] == 'B':
                return 'B'
    return 'C'


lines = [
    '# 149 件无属性商品 · 属性候选清单（只读，2026-11-29）',
    '',
    '> 本清单按站长 2026-11-29 拍板的词表与拉黑规则生成，**只读、未写库、未建词、未部署**。',
    '> A 档 = 低风险候选；B 档 = 需人工逐条核对；C 档 = 命中拉黑或无线索，明确不填。',
    '> 来源：本机 MariaDB（已同步线上）149 件标题/正文只读查询；置信度：高（规则可复算）。',
    '> **2026-11-29 复核更新**：站长按建议排除 9 件误判/存疑商品的候选（29111、32336、29730、30222、31068、31944、29574 材质、32042、32315），',
    '> 其中 29574 的载重候选保留。排除理由见脚本 `MANUAL_EXCLUDE` 与各商品 C 档记录。',
    '',
    '## 汇总',
    '',
]
cnt = defaultdict(int)
for r in records:
    cnt[tier(r)] += 1
lines += [
    f'- A 档（低风险）：{cnt["A"]} 件',
    f'- B 档（人工核对）：{cnt["B"]} 件',
    f'- C 档（不填/无线索）：{cnt["C"]} 件',
    '',
    '## 明细',
    '',
]
for t in ('A', 'B', 'C'):
    lines.append(f'### {t} 档')
    lines.append('')
    group = [r for r in records if tier(r) == t]
    lines.append(f'共 {len(group)} 件')
    lines.append('')
    for r in group:
        bits = []
        for zh, k in (('载重', 'capacity'), ('车型', 'vehicle'), ('材质', 'material')):
            for conf, val, why in r[k]:
                bits.append(f'- {zh}（{conf}）：**{val}** — {why}')
        if not bits:
            bits.append('- 候选：无')
        for b in r['blacklist'][:6]:
            bits.append(f'- 拉黑：{b}')
        lines.append(f'#### {r["id"]} · {r["title"]}')
        lines.append(f'SKU `{r["sku"]}`')
        lines.append('')
        lines.extend(bits)
        lines.append('')

REPORT.write_text('\n'.join(lines), encoding='utf-8')
print(f'报告已生成：{REPORT}')
print(f'A={cnt["A"]} B={cnt["B"]} C={cnt["C"]} 共 {len(records)} 件')
for k in ('capacity', 'vehicle', 'material'):
    vals = defaultdict(int)
    for r in records:
        for conf, val, why in r[k]:
            vals[(conf, val)] += 1
    print(k, dict(vals))
