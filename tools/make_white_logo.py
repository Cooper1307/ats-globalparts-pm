# -*- coding: utf-8 -*-
r"""把现有 ATS logo 的深蓝图形改成白色，供页脚深蓝底使用（2026-11-15）。

背景：页脚是深蓝色，原附件 32344「公司logo图_透明底.png」虽然已经是透明底，
但图形是深蓝 RGB(0,32,96)，放上去与背景混成一片看不见。页头是白底，
用原图显示正常，所以不能改原文件。

做法：把每个非透明像素的 RGB 改成白色，alpha 通道与图形形状一点不动。
不是 AI 造新图，不改字形、不裁切、不加底块。

生成的文件落在站点 uploads/2026/11/：
  ats-logo-white-transparent.png                 主图 1080x1080
  ats-logo-white-transparent-220x30.png          页脚用（形状沿用旧裁剪版）
  ats-logo-white-transparent-{300x300,800x800,150x150,768x768,
                              430x430,700x700}.png   与旧附件一致的尺寸

注册与换页脚挂点由 fix_footer_logo_white.php 负责，本脚本只产文件。

用法：python tools\make_white_logo.py
依赖：Pillow（本机已装）。可重复跑，已有文件会跳过。
"""
import os
import sys
from PIL import Image

UP = r'D:\ats-site\public_html\wp-content\uploads\2026\11'
SRC_FULL = os.path.join(UP, '公司logo图_透明底.png')
SRC_SMALL = os.path.join(UP, '公司logo图_透明底-220x30.png')
DST_FULL = os.path.join(UP, 'ats-logo-white-transparent.png')
PREFIX = 'ats-logo-white-transparent'

SIZES = [
    ('medium', 300, 300),
    ('large', 800, 800),
    ('thumbnail', 150, 150),
    ('medium_large', 768, 768),
    ('woocommerce_thumbnail', 430, 430),
    ('woocommerce_single', 700, 700),
    ('woocommerce_gallery_thumbnail', 150, 150),
    ('220x30', 220, 30),
]


def whiten(im):
    """只改颜色，alpha 与形状原样保留"""
    im = im.convert('RGBA')
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a > 0:
                px[x, y] = (255, 255, 255, a)
    return im


def main():
    if not os.path.isfile(SRC_FULL):
        print('原图不存在：' + SRC_FULL)
        return 3
    if not os.path.isdir(UP):
        print('上传目录不存在：' + UP)
        return 3

    full = whiten(Image.open(SRC_FULL))
    full.save(DST_FULL, 'PNG')
    print('主图 %s %dx%d %d bytes' % (
        os.path.basename(DST_FULL), full.width, full.height,
        os.path.getsize(DST_FULL)))

    for name, tw, th in SIZES:
        fn = '%s-%dx%d.png' % (PREFIX, tw, th)
        dst = os.path.join(UP, fn)
        if os.path.isfile(dst):
            print('  已存在 %s' % fn)
            continue
        if name == '220x30':
            # 页脚这张必须沿用旧附件的裁剪形状，直接把旧缩略图变白，
            # 才不会让 logo 形状跟改前不一样。
            if not os.path.isfile(SRC_SMALL):
                print('  旧 220x30 缩略图不存在，跳过 ' + fn)
                continue
            cur = whiten(Image.open(SRC_SMALL))
        else:
            cur = full.copy()
            cur.thumbnail((tw, th), Image.LANCZOS)
            canvas = Image.new('RGBA', (tw, th), (255, 255, 255, 0))
            canvas.paste(cur, ((tw - cur.width) // 2, (th - cur.height) // 2), cur)
            cur = whiten(canvas)
        cur.save(dst, 'PNG')
        print('  生成 %-48s %dx%d %d bytes' % (
            fn, cur.width, cur.height, os.path.getsize(dst)))

    # 复核：四角透明、抽样没有非白像素
    chk = Image.open(DST_FULL).convert('RGBA')
    cp = chk.load()
    corners = [cp[x, y][3] for x, y in
               ((0, 0), (chk.width - 1, 0), (0, chk.height - 1),
                (chk.width - 1, chk.height - 1))]
    nonwhite = 0
    for y in range(0, chk.height, 3):
        for x in range(0, chk.width, 3):
            r, g, b, a = cp[x, y]
            if a > 0 and (r, g, b) != (255, 255, 255):
                nonwhite += 1
    print('复核 四角 alpha=%s 抽样非白像素=%d' % (corners, nonwhite))
    if any(corners) or nonwhite:
        print('复核不通过')
        return 4
    print('WHITE_LOGO_OK')
    return 0


if __name__ == '__main__':
    sys.exit(main())
