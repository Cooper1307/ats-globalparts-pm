# -*- coding: utf-8 -*-
"""
审校包自检与打包。只用 Python 标准库。

做的事：
  1. 脱敏扫描（命中敏感值就停止打包并报出文件与行号）
  2. 生成 07_全部内容合一_复制即可.md（把说明 + 全部待审正文合成一个文件）
  3. 逐文件算 SHA256，写 04_文件清单与校验.csv
  4. 打 zip
  5. 逐条打印验收项结果

用法：python tools/check_review_package.py
重复执行结果一致（合一文件与清单会重新生成，排除自身与 zip）。
"""
import csv
import hashlib
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PKG = os.path.join(ROOT, '对外审校包_20261110')
ZIP = os.path.join(ROOT, '对外审校包_20261110.zip')
SUB = os.path.join(PKG, '01_待审文件')
MANIFEST = os.path.join(PKG, '04_文件清单与校验.csv')
MERGED = os.path.join(PKG, '07_全部内容合一_复制即可.md')

# 这两份是生成物，不参与清单指纹，也不进合一文件
GENERATED = {'04_文件清单与校验.csv', '07_全部内容合一_复制即可.md'}

# 允许出现的对外信息（白名单）
WHITELIST = [
    'maxtan@atstrading.cn',
    '+86 152 8265 1307',
    'ATS INTERNATIONAL TRADING',
]
# 敏感值扫描规则：命中即停。注意排除白名单里的官方电话（格式与身份证不同，不会误伤）
SENSITIVE = [
    ('税号/统一社会信用代码', r'91[0-9]{2}[0-9A-Z]{14}'),
    ('身份证号', r'(?<![0-9])[1-9][0-9]{16}[0-9Xx](?![0-9])'),
    ('银行账号', r'(?<![0-9])[0-9]{16,19}(?![0-9])'),
    ('GitHub token', r'gh[pousr]_[A-Za-z0-9]{20,}'),
    ('GitHub fine-grained token', r'github_pat_[A-Za-z0-9_]{20,}'),
    ('OpenAI 类密钥', r'sk-[A-Za-z0-9]{20,}'),
    ('占位符替换残留', r'\{\{[A-Z_]+_[a-z0-9]{6,}\}\}'),
]

# 文件 ID -> 类别 / 是否对外可见 / 是否已脱敏 / 审校重点 / 对应口径条款
META = {
    'README_先看我.md': ('入口', '否', '是', '一页纸入口与可复制提示词', '00 说明'),
    '00_审校说明.md': ('说明', '否', '是', '范围、红线、回传流程', '全部'),
    '02_口径与规则.md': ('口径', '否', '是', '锁定值、分级、术语表', '全部'),
    '05_交付与验收说明.md': ('说明', '否', '是', '交付形式与验收判据', '全部'),
    '06_首份回传核验与待拍板清单.md': ('说明', '否', '是', '首份回传核验与 8 处待拍板', '全部'),
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def collect_files():
    """返回包内所有需要进清单的文件（相对路径, 绝对路径），排除生成物与 zip。"""
    out = []
    for base, dirs, files in os.walk(PKG):
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        for name in files:
            rel = os.path.relpath(os.path.join(base, name), PKG).replace('\\', '/')
            if name in GENERATED:
                continue
            if rel in GENERATED:
                continue
            out.append((rel, os.path.join(base, name)))
    return sorted(out)


def scan_sensitive(files):
    """逐文件扫敏感值。返回 [(文件, 行号, 规则名, 片段前 8 字)]。"""
    hits = []
    for rel, path in files:
        try:
            text = open(path, encoding='utf-8-sig').read()
        except (UnicodeDecodeError, OSError):
            continue
        text = re.sub(r'`[A-Za-z0-9_.+-]+@[A-Za-z0-9.-]+`', ' ', text)  # 邮箱占位
        for label, pat in SENSITIVE:
            for m in re.finditer(pat, text):
                val = m.group()
                if any(w in val for w in WHITELIST):
                    continue
                line = text.count('\n', 0, m.start()) + 1
                hits.append((rel, line, label, val[:8]))
    return hits


def file_id(rel):
    name = os.path.basename(rel)
    m = re.match(r'^([A-Z]\d{2})_', name)
    if m:
        return m.group(1)
    if rel.startswith('03_回传模板/'):
        return 'T'
    return name.split('_')[0][:4]


def category(rel):
    name = os.path.basename(rel)
    if rel.startswith('01_待审文件/'):
        fid = file_id(rel)
        return {'S': '站内英文文案(必审)', 'P': '提示词(选审)',
                'C': '配置说明(选审)', 'V': '版本说明(选审)'}.get(fid[:1], '待审副本')
    if rel.startswith('03_回传模板/'):
        return '回传模板'
    return META.get(name, ('说明',))[0]


def visible(rel):
    name = os.path.basename(rel)
    if name in META:
        return META[name][1]
    fid = file_id(rel)[:1]
    return '是' if fid in ('S',) else '否'


def sanitized(rel):
    name = os.path.basename(rel)
    if name in META:
        return META[name][2]
    return '是'


def focus(rel):
    name = os.path.basename(rel)
    if name in META:
        return META[name][3]
    fid = file_id(rel)
    return {
        'S01': '首页英文、品牌与联系方式口径',
        'S02': '条款页，含 2 处待确认', 'S03': '物流页，含 2 处待确认',
        'S04': '退换货与保修页，含 2 处待确认', 'S05': '隐私页，含 1 处待确认',
        'S06': '联系页(已发布)，含 1 处待确认', 'S07': '页脚页头导航文字',
        'S08': '商品文案抽样 19 件', 'V03': '易混数字与页面状态对照',
    }.get(fid, '选审：仅看是否与对外口径自相矛盾')


def write_manifest(files):
    rows = []
    for rel, path in files:
        raw = open(path, 'rb').read()
        try:
            text = raw.decode('utf-8-sig')
            words = len(text)
        except UnicodeDecodeError:
            words = 0
        rows.append([
            file_id(rel), rel, category(rel), '2026-11-11', len(raw), words,
            visible(rel), sanitized(rel), focus(rel), '02_口径与规则.md', sha256(path),
        ])
    with open(MANIFEST, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['文件ID', '相对路径', '类别', '版本或日期', '字节数', '字符数',
                    '是否对外可见', '是否已脱敏', '审校重点', '对应口径条款', 'SHA256'])
        w.writerows(rows)
    return rows


def write_merged(files):
    """把说明 + 全部待审正文合成一个可一次复制的文件。"""
    order_docs = ['README_先看我.md', '00_审校说明.md', '02_口径与规则.md',
                  '05_交付与验收说明.md', '06_首份回传核验与待拍板清单.md']
    parts = []
    parts.append('# ATS 独立站英文文案审校包 · 全部内容合一\n\n')
    parts.append('> 本文件把说明、口径、全部待审正文、回传模板合成一份，方便一次全选复制进 AI Studio。\n')
    parts.append('> 分目录里的文件内容与此处一致。审校时以「文件 ID + 行号」定位，行号以各待审文件内的 `N|` 前缀为准。\n')
    parts.append('> 时间基准：2026-11-11。\n\n---\n\n')

    def add(title, path):
        parts.append('## ' + title + '\n\n')
        try:
            t = open(path, encoding='utf-8-sig').read()
        except (UnicodeDecodeError, OSError) as e:
            t = '(此文件无法以文本读取：%s)' % e
        parts.append(t.strip() + '\n\n---\n\n')

    for name in order_docs:
        p = os.path.join(PKG, name)
        if os.path.isfile(p):
            add('说明 · ' + name, p)

    parts.append('## 待审文件（`01_待审文件/`，共 %d 份）\n\n' %
                 len([r for r, _ in files if r.startswith('01_待审文件/')]))
    for rel, path in files:
        if rel.startswith('01_待审文件/'):
            add('待审 · ' + os.path.basename(rel) + '（文件 ID ' + file_id(rel) + '）', path)

    parts.append('## 回传模板（`03_回传模板/`）\n\n')
    for rel, path in files:
        if rel.startswith('03_回传模板/'):
            add('模板 · ' + os.path.basename(rel), path)

    with open(MERGED, 'w', encoding='utf-8') as f:
        f.write(''.join(parts))
    return len(''.join(parts))


def make_zip():
    if os.path.exists(ZIP):
        os.remove(ZIP)
    with zipfile.ZipFile(ZIP, 'w', zipfile.ZIP_DEFLATED) as z:
        for base, dirs, fs in os.walk(PKG):
            dirs[:] = [d for d in dirs if not d.startswith('.')]
            for name in fs:
                full = os.path.join(base, name)
                z.write(full, os.path.relpath(full, os.path.dirname(PKG)))
    return os.path.getsize(ZIP)


def main():
    print('=== 审校包自检与打包 ===')
    if not os.path.isdir(PKG):
        print('FAIL 包目录不存在:', PKG)
        return 1
    files = collect_files()
    print('1) 文件数:', len(files))

    # 2. 脱敏
    hits = scan_sensitive(files)
    if hits:
        print('2) 脱敏扫描: FAIL，命中 %d 处，停止打包' % len(hits))
        for h in hits[:20]:
            print('   ', h)
        return 2
    print('2) 脱敏扫描: PASS（零命中；白名单：官方邮箱/WhatsApp/品牌名/对外地址）')

    # 3. 合一文件
    n = write_merged(files)
    print('3) 合一文件: OK，%d 字符 -> 07_全部内容合一_复制即可.md' % n)

    # 4. 清单（合一文件已生成，需在清单里也登记它，单独补一行）
    rows = write_manifest(files)
    # 把两个生成物补进清单
    extra = []
    for name in ['07_全部内容合一_复制即可.md', '04_文件清单与校验.csv']:
        p = os.path.join(PKG, name)
        if not os.path.isfile(p):
            continue
        raw = open(p, 'rb').read()
        extra.append(['T' if name.startswith('07') else 'M', name, '生成物',
                      '2026-11-11', len(raw), len(raw.decode('utf-8-sig', 'replace')),
                      '否', '是', '一次复制可读全' if name.startswith('07') else '文件指纹清单',
                      '05_交付与验收说明.md', sha256(p) if name.startswith('07') else '(本文件，不记自身指纹)'])
    with open(MANIFEST, 'a', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows(extra)
    print('4) 文件清单: OK，%d + %d 行 -> 04_文件清单与校验.csv' % (len(rows), len(extra)))

    # 5. 验收项
    print('5) 验收项:')
    checks = [
        ('说明文档齐全', all(os.path.isfile(os.path.join(PKG, d)) for d in
                       ['README_先看我.md', '00_审校说明.md', '02_口径与规则.md',
                        '05_交付与验收说明.md', '06_首份回传核验与待拍板清单.md'])),
        ('待审文件 16 份', len([r for r, _ in files if r.startswith('01_待审文件/')]) == 16),
        ('回传模板三件套', len([r for r, _ in files if r.startswith('03_回传模板/')]) == 3),
        ('合一文件存在', os.path.isfile(MERGED)),
        ('清单存在', os.path.isfile(MANIFEST)),
        ('措辞：无破折号揭示式', all('——' not in open(os.path.join(PKG, d), encoding='utf-8').read()
                                for d in ['README_先看我.md', '00_审校说明.md',
                                          '02_口径与规则.md', '05_交付与验收说明.md'])),
    ]
    for label, ok in checks:
        print('   ', ('PASS' if ok else 'FAIL'), label)

    # 6. zip
    size = make_zip()
    print('6) 压缩包: OK，%.1f KB -> 对外审校包_20261110.zip' % (size / 1024))
    print('=== DONE ===')
    return 0


if __name__ == '__main__':
    sys.exit(main())
