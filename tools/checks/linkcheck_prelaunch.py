# -*- coding: utf-8 -*-
"""只读：上线前站内链接走查。不改任何站点内容。

用法：python tools/linkcheck_prelaunch.py
结果同时打印并写入 进度汇报/20261112_链接走查结果.txt

注意：本地是 PHP 内置单线程服务，每个页面约 7~8 秒。
不要并发请求，会互相排队导致超时。因此本脚本串行、抽样检查。
"""
import re, urllib.request, urllib.error, ssl, os

BASE = 'http://127.0.0.1:8080'
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..',
                   '进度汇报', '20261112_链接走查结果.txt')
MAX_LINK_CHECK = 12          # 站内链接抽样上限，全量逐个访问太慢
_lines = []


def say(s=''):
    _lines.append(s)
    print(s)


ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE


def get(u, t=25):
    req = urllib.request.Request(u, headers={'User-Agent': 'ATS-linkcheck/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=t, context=ctx) as x:
            body = x.read()
            return x.status, body.decode('utf-8', 'replace'), len(body)
    except urllib.error.HTTPError as e:
        return e.code, '', 0
    except Exception:
        return 0, '', 0


pages = ['/', '/shop/', '/contact-us/', '/product-category/body/',
         '/product-category/wheel/', '/product-category/handle/']

say('=== 1. 关键页面可达性（串行，每页约 8 秒） ===')
page_html = {}
for p in pages:
    c, h, n = get(BASE + p)
    page_html[p] = h
    say('  %-42s %-4s bytes=%d' % (p, c, n))

# 站内链接：从已抓到的页面里收集，不重复请求
links = set()
for p in ['/', '/shop/', '/contact-us/']:
    h = page_html.get(p, '')
    if not h:
        continue
    for m in re.finditer(r'href=["\']([^"\']+)["\']', h, re.I):
        u = m.group(1)
        if u.startswith(('#', 'mailto:', 'javascript:')):
            continue
        if u.startswith(BASE):
            u = u[len(BASE):]
        elif u.startswith(('http', '//')):
            continue
        if not u.startswith('/'):
            u = '/' + u
        links.add(u.split('#')[0])
links = sorted(x for x in links if x)
say('=== 2. 站内链接去重=%d，抽样检查前 %d 条 ===' % (len(links), min(len(links), MAX_LINK_CHECK)))
sample = links[:MAX_LINK_CHECK]
bad = []
for u in sample:
    c, _, n = get(BASE + u)
    say('    %-52s %-4s bytes=%d' % (u, c, n))
    if c != 200:
        bad.append((u, c))
say('  抽样中非 200=%d' % len(bad))

say('=== 3. 询价按钮链路 ===')
shop = page_html.get('/shop/', '')
prod = re.findall(r'href="([^"]*/product/[^"]+)"', shop)
s = prod[0] if prod else ''
if s.startswith(BASE):
    s = s[len(BASE):]
c, ph, n = get(BASE + s) if s else (0, '', 0)
say('  抽样商品页=%s 状态=%s bytes=%d' % (s, c, n))
say('  含询价按钮=%s' % ('Request a Quote by Email' in ph))
say('  含官方邮箱 mailto=%s' % ('mailto:maxtan@atstrading.cn?subject=' in ph))
# 主题经 rawurlencode：空格为 %20、冒号为 %3A，故匹配编码后的形式
say('  邮件主题带货号/商品名=%s' % ('subject=Quote%20request%3A%20' in ph))

say('=== 4. 首页残留检查（首页字节数=%d） ===' % len(page_html.get('/', '')))
home = page_html.get('/', '')
if not home:
    say('  警告：首页抓取为空，以下结果不可信')
for k in ['Fashion', 'Hand Made', 'Minimalism', 'Electronics', 'Cars', 'Deutsch', 'Japan (JPY)',
          '手动托盘车', 'TO BE CONFIRMED', 'This page is a draft', '100% compatible', 'guaranteed',
          'zero risk', 'fully tested', 'Free Shipping', 'in Stock']:
    say('  %-22s %s' % (k, 'HIT' if k in home else 'ok'))
say('LINKCHECK_DONE')

with open(OUT, 'w', encoding='utf-8') as f:
    f.write('站内链接走查结果（2026-11-12）\n')
    f.write('只读检查，不改任何站点内容。数据来自 http://127.0.0.1:8080\n')
    f.write('本地 PHP 为单线程服务，每页约 7~8 秒，链接为抽样检查。\n\n')
    f.write('\n'.join(_lines) + '\n')
print('RESULT_FILE=' + OUT)
