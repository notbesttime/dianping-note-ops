#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""生成筛图总览（一张图里看全部素材，逐张决定去留）。

用法： python contact_sheet.py <图片目录> <输出jpg> [每行几张]
"""
import os, sys, glob
from PIL import Image, ImageDraw, ImageFont
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

def main():
    if len(sys.argv) < 3:
        print('用法: python contact_sheet.py <目录> <输出jpg> [cols]'); return 1
    folder, out = sys.argv[1], sys.argv[2]
    cols = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    files = sorted(glob.glob(os.path.join(folder, '*.jpg')) + glob.glob(os.path.join(folder, '*.png')))
    if not files:
        print('[NG] 目录里没有图片:', folder); return 1
    W, H = 320, 300
    rows = max(1, (len(files) + cols - 1) // cols)
    canvas = Image.new('RGB', (cols * W, rows * H), (245, 245, 245))
    d = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype('C:/Windows/Fonts/msyh.ttc', 14)
    except Exception:
        font = ImageFont.load_default()
    for i, p in enumerate(files):
        try:
            im = Image.open(p).convert('RGB')
            im.thumbnail((W - 12, H - 45), Image.Resampling.LANCZOS)
        except Exception as e:
            d.text(((i % cols) * W + 6, (i // cols) * H + 20), 'ERR', fill=(200, 0, 0), font=font)
            continue
        x = (i % cols) * W + 6
        y = (i // cols) * H + 6
        canvas.paste(im, (x, y))
        d.text((x, y + H - 60), os.path.basename(p)[:36], fill=(20, 20, 20), font=font)
    canvas.save(out, quality=88)
    print('[OK] %d 张 → %s (%dx%d)' % (len(files), out, canvas.size[0], canvas.size[1]))
    print('[提示] 按 references/04 的 12 类逐张剔：水印/大字/海报/二维码/价格牌/人脸/异地门头/楼景/黑板/同菜两角度/现成拼图/日期牌')
    return 0

if __name__ == '__main__':
    sys.exit(main())
