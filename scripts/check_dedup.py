#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""感知哈希查重：16x16 平均哈希，汉明距离 < 阈值 视为近似重复。

用法： python check_dedup.py <图片目录> [阈值=40]
"""
import os, sys, glob, itertools
from PIL import Image
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

def ahash(path):
    im = Image.open(path).convert('L').resize((16, 16), Image.Resampling.LANCZOS)
    px = list(im.getdata())
    avg = sum(px) / len(px)
    return ''.join('1' if v > avg else '0' for v in px)

def ham(a, b):
    return sum(x != y for x, y in zip(a, b))

def main():
    if len(sys.argv) < 2:
        print('用法: python check_dedup.py <目录> [阈值]'); return 1
    folder = sys.argv[1]
    thr = int(sys.argv[2]) if len(sys.argv) > 2 else 40
    files = sorted(glob.glob(os.path.join(folder, '*.jpg')) + glob.glob(os.path.join(folder, '*.png')))
    if len(files) < 2:
        print('[NG] 至少要有 2 张图'); return 1
    hs = [(os.path.basename(f), ahash(f)) for f in files]
    bad = []
    for (n1, h1), (n2, h2) in itertools.combinations(hs, 2):
        d = ham(h1, h2)
        if d < thr:
            bad.append((d, n1, n2))
    if not bad:
        print('[OK] %d 张图，两两距离全部 >= %d，没有近似重复。' % (len(hs), thr))
        return 0
    print('[!] 发现 %d 组近似重复（< %d）：' % (len(bad), thr))
    for d, n1, n2 in sorted(bad):
        print('   %3d  %s  <->  %s' % (d, n1, n2))
    print()
    print('处理：每组只留一张。同一盘菜的两个角度也算重复。')
    return 0

if __name__ == '__main__':
    sys.exit(main())
