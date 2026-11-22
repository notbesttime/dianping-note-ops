#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""按配置生成整套笔记图（零复用）：封面 + 单图 + 拼图，并写关键词与文案。

用法： python build_note.py <config.json>
配置示例见 note_config.example.json

核心保证：
  - 每张源图在整套成品里只用一次（脚本断言，不满足直接报错）
  - 每张拼图内部不重复
  - 单图等比完整呈现（不裁主体），拼图每格一张图
"""
import os, sys, json, shutil
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

W, H = 1080, 1440
CAND_FONTS = [
    'ZCOOLKuaiLe-Regular.ttf',
    'C:/Windows/Fonts/ZCOOLKuaiLe-Regular.ttf',
    'C:/Windows/Fonts/msyh.ttc',
]
SMALL_FONT = 'C:/Windows/Fonts/msyh.ttc'


def find_font():
    env = os.environ.get('NOTE_BIG_FONT')
    if env and os.path.isfile(env):
        return env
    for c in CAND_FONTS:
        if os.path.isfile(c):
            return c
    # 在 ayi 技能目录里找
    for root in [os.environ.get('AYI_SKILL_DIR', ''), os.path.join(os.getcwd(), 'ayi-tandian-skill')]:
        if root and os.path.isdir(root):
            for dirpath, _, files in os.walk(root):
                for f in files:
                    if f.lower() == 'zcoolkuaile-regular.ttf':
                        return os.path.join(dirpath, f)
    return 'C:/Windows/Fonts/msyh.ttc'


BIG_FONT = find_font()


def crop_fill(im, w, h):
    im = im.convert('RGB')
    tr, sr = w / h, im.width / im.height
    if sr > tr:
        nw = int(im.height * tr)
        im = im.crop(((im.width - nw) // 2, 0, (im.width - nw) // 2 + nw, im.height))
    else:
        nh = int(im.width / tr)
        im = im.crop((0, (im.height - nh) // 2, im.width, (im.height - nh) // 2 + nh))
    return im.resize((w, h), Image.Resampling.LANCZOS)


def fit_full(im, w=W, h=H, tint=(26, 20, 15), blur=40, mix=0.45):
    """完整呈现：不裁主体，留白用同图高斯模糊补底。"""
    im = im.convert('RGB')
    bg = im.resize((w, h), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(blur))
    bg = Image.blend(bg, Image.new('RGB', (w, h), tint), mix)
    s = min(w / im.width, h / im.height)
    nw, nh = int(im.width * s), int(im.height * s)
    bg.paste(im.resize((nw, nh), Image.Resampling.LANCZOS), ((w - nw) // 2, (h - nh) // 2))
    return bg


def collage(paths, layout):
    """tb2=上下两拼; t1b2=上一下二; t2b1=上二下一; grid4=田字"""
    assert len(set(paths)) == len(paths), '同一拼图内出现重复源图'
    canvas = Image.new('RGB', (W, H), (255, 255, 255))
    ims = [Image.open(p).convert('RGB') for p in paths]
    if layout == 'tb2':
        for i, (y, hh) in enumerate([(0, H // 2), (H // 2, H - H // 2)]):
            canvas.paste(crop_fill(ims[i], W, hh), (0, y))
    elif layout == 't1b2':
        th, bh = H // 2, H - H // 2
        canvas.paste(crop_fill(ims[0], W, th), (0, 0))
        canvas.paste(crop_fill(ims[1], W // 2, bh), (0, th))
        canvas.paste(crop_fill(ims[2], W - W // 2, bh), (W // 2, th))
    elif layout == 't2b1':
        th, bh = H // 2, H - H // 2
        canvas.paste(crop_fill(ims[0], W // 2, th), (0, 0))
        canvas.paste(crop_fill(ims[1], W - W // 2, th), (W // 2, 0))
        canvas.paste(crop_fill(ims[2], W, bh), (0, th))
    elif layout == 'grid4':
        canvas.paste(crop_fill(ims[0], W // 2, H // 2), (0, 0))
        canvas.paste(crop_fill(ims[1], W - W // 2, H // 2), (W // 2, 0))
        canvas.paste(crop_fill(ims[2], W // 2, H - H // 2), (0, H // 2))
        canvas.paste(crop_fill(ims[3], W - W // 2, H - H // 2), (W // 2, H // 2))
    else:
        canvas.paste(crop_fill(ims[0], W, H), (0, 0))
    for im in ims:
        im.close()
    return canvas


def make_cover(src, lines, sub, out):
    """单张实拍 + 底部渐变 + 大字。三行时 y=0.60H/字号88/行距106，避免被底边裁。"""
    base = fit_full(Image.open(src))
    grad = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    top = int(H * 0.42)
    for y in range(top, H):
        gd.line([(0, y), (W, y)], fill=(14, 11, 9, int(230 * ((y - top) / (H - top)) ** 1.5)))
    base = Image.alpha_composite(base.convert('RGBA'), grad).convert('RGB')
    d = ImageDraw.Draw(base)
    big = ImageFont.truetype(BIG_FONT, 88)
    try:
        small = ImageFont.truetype(SMALL_FONT, 40)
    except Exception:
        small = big
    y = int(H * 0.60)
    if sub:
        d.text((66, y), sub, font=small, fill=(255, 234, 196))
        y += 58
    for ln in lines:
        d.text((60, y), ln, font=big, fill=(255, 255, 255), stroke_width=4, stroke_fill=(30, 22, 16))
        y += 106
    base.save(out, 'JPEG', quality=94)


def main():
    if len(sys.argv) < 2:
        print('用法: python build_note.py <config.json>'); return 1
    cfg = json.load(open(sys.argv[1], encoding='utf-8'))
    if isinstance(cfg, dict):
        cfg = [cfg]

    for c in cfg:
        root = c['output_root']
        d = os.path.join(root, c['date'], c['store'])
        nd = os.path.join(d, '笔记 1')
        rd = os.path.join(d, '原图')
        os.makedirs(nd, exist_ok=True)
        os.makedirs(rd, exist_ok=True)
        for f in os.listdir(nd):
            if f.lower().endswith('.jpg'):
                os.remove(os.path.join(nd, f))
        for f in os.listdir(rd):
            try: os.remove(os.path.join(rd, f))
            except Exception: pass

        S = {}
        for i, p in enumerate(c['src_files'], 1):
            assert os.path.isfile(p), '源图不存在: %s' % p
            S[i] = p
            shutil.copy2(p, os.path.join(rd, '源图_%02d.jpg' % i))

        used = [c['cover']] + list(c.get('singles', []))
        for layout, nums in c.get('collages', []):
            used += list(nums)
            assert len(set(nums)) == len(nums), '拼图内重复: %s' % nums
        assert len(used) == len(set(used)), '源图被重复使用: %s' % sorted(used)
        assert len(set(used)) == len(S), '有源图没用上或少用: %s vs %s' % (sorted(used), sorted(S))

        make_cover(S[c['cover']], c['cover_lines'], c.get('cover_sub', ''), os.path.join(nd, '商铺点评笔记_封面.jpg'))
        for i, n in enumerate(c.get('singles', []), 1):
            fit_full(Image.open(S[n])).save(os.path.join(nd, '单图_%d.jpg' % i), 'JPEG', quality=93)
        for i, (layout, nums) in enumerate(c.get('collages', []), 1):
            collage([S[n] for n in nums], layout).save(os.path.join(nd, 'mix_%d.jpg' % i), 'JPEG', quality=93)

        kw = c.get('keywords_text') or ''
        if not kw and c.get('keywords_file'):
            kw = open(c['keywords_file'], encoding='utf-8').read()
        open(os.path.join(d, '店铺关键词.txt'), 'w', encoding='utf-8').write(kw)

        if c.get('note_text'):
            note = c['note_text']
        else:
            note = open(c['note_file'], encoding='utf-8').read()
        open(os.path.join(nd, '商铺点评笔记.txt'), 'w', encoding='utf-8').write(note)

        n_img = len([f for f in os.listdir(nd) if f.lower().endswith('.jpg')])
        print('%s | 源图 %d | 成品 %d 图 | %s' % (c['store'], len(S), n_img,
              'OK' if n_img >= 6 else '不足 6 图，需要补采'))
        if n_img < 6:
            print('  [!] references/04：图不够就补采；实在不行告诉用户补拍或换店，不要裁图凑数。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
