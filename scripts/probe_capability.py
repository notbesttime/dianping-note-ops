#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""能力探针：让任意 agent 自己跑一遍，判断它能做到哪一步。

用法（在你自己的 agent 里执行）：
    python probe_capability.py
    python probe_capability.py --no-cdp      # 不检查浏览器

输出结论三选一：
    [A] 全流程     —— 能出图 + 能采图
    [B] 半自动     —— 能出图，采图要人工/换机器
    [C] 纯文案     —— 出不了图，只能出选题+文案
"""
import sys, os, json, tempfile, subprocess
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

OK, BAD = '[OK]', '[NG]'
res = {}

def check_python():
    res['python'] = sys.version.split()[0]
    print(OK, 'Python', res['python'], sys.executable)
    res['py_ok'] = True

def check_pillow():
    try:
        from PIL import Image, ImageDraw, ImageFont
        import PIL
        res['pillow'] = getattr(PIL, '__version__', '?')
        print(OK, 'Pillow', res['pillow'])
        res['pillow_ok'] = True
    except Exception as e:
        print(BAD, 'Pillow 不可用：', str(e)[:80])
        res['pillow_ok'] = False

def check_write():
    try:
        d = tempfile.mkdtemp(prefix='dp-probe-')
        p = os.path.join(d, 'ok.txt')
        open(p, 'w', encoding='utf-8').write('ok')
        assert open(p, encoding='utf-8').read() == 'ok'
        print(OK, '本地文件读写正常：', d)
        res['write_ok'] = True
    except Exception as e:
        print(BAD, '写不了本地文件：', str(e)[:80])
        res['write_ok'] = False

def check_render():
    """真正跑一次 Pillow 出图，这才是出图能力的硬证据。"""
    try:
        from PIL import Image, ImageDraw
        p = os.path.join(tempfile.gettempdir(), 'dp-probe-render.jpg')
        im = Image.new('RGB', (1080, 1440), (240, 236, 230))
        d = ImageDraw.Draw(im)
        d.rectangle([60, 60, 1020, 1380], outline=(30, 30, 30), width=4)
        im.save(p, 'JPEG', quality=90)
        print(OK, '实拍渲染通过：', p)
        res['render_ok'] = True
    except Exception as e:
        print(BAD, '渲染失败：', str(e)[:80])
        res['render_ok'] = False

def check_subprocess():
    """能不能起子进程（跑采集器/脚本会用到）。"""
    try:
        out = subprocess.run([sys.executable, '-c', 'print(1+1)'], capture_output=True, text=True, timeout=15)
        ok = out.returncode == 0 and out.stdout.strip() == '2'
        print(OK if ok else BAD, '子进程调用', '' if ok else out.stderr[:80])
        res['subproc_ok'] = ok
    except Exception as e:
        print(BAD, '不能起子进程：', str(e)[:80])
        res['subproc_ok'] = False

def check_cdp():
    import urllib.request
    port = os.environ.get('CDP_PORT', '9222')
    try:
        with urllib.request.urlopen('http://127.0.0.1:%s/json/version' % port, timeout=4) as r:
            v = json.loads(r.read().decode())
        print(OK, '能连本机浏览器 CDP：', v.get('Browser'))
        res['cdp_ok'] = True
    except Exception as e:
        print(BAD, '连不上 9222（采图需要）：', str(e)[:60])
        res['cdp_ok'] = False

def _bsk_from_config():
    here = os.path.dirname(os.path.abspath(__file__))
    for base in (here, os.path.join(here, '..')):
        f = os.path.join(base, 'bsk.path')
        if os.path.isfile(f):
            for line in open(f, encoding='utf-8'):
                line = line.strip()
                if line and not line.startswith('#'):
                    return line
    return ''

def check_bsk():
    cands = [os.environ.get('BSK_PATH', ''), _bsk_from_config()]
    cands += [
        os.path.join(os.path.expanduser('~'), 'bsk', 'bsk.exe'),
        os.path.join(os.getcwd(), 'bsk.exe'),
    ]
    for c in cands:
        if c and os.path.isfile(c):
            print(OK, 'bsk 可用：', c)
            res['bsk_ok'] = True
            return
    print('[!] 没找到 bsk（有 CDP 就不需要它）')
    res['bsk_ok'] = False

def verdict():
    print()
    can_img = res.get('pillow_ok') and res.get('write_ok') and res.get('render_ok')
    can_grab = res.get('cdp_ok') or res.get('bsk_ok')
    if can_img and can_grab:
        print('结论：[A] 全流程 —— 能采图、能出图、能校验，照 SKILL.md 走完七步。')
    elif can_img:
        print('结论：[B] 半自动 —— 能出图，但采图要人工（用户给图 / 或在有浏览器的机器上采）。')
        print('      做法：让用户提供 7 张原图，或先在另一台机器跑采集器，把图传过来。')
    else:
        print('结论：[C] 纯文案 —— 出不了图。走 AGENT_PROMPT.md 末尾的「纯文案模式」：')
        print('      输出 店名/数据/选图清单/封面三行/文案/10 个标签/入口建议，图让本地跑脚本。')
    print()
    print('提示：判断标准只有「能不能执行 Python + 读写本地文件」，与平台是不是云端无关。')

if __name__ == '__main__':
    print('=== 能力探针 ===')
    check_python()
    check_pillow()
    check_write()
    check_render()
    check_subprocess()
    if '--no-cdp' not in sys.argv:
        check_cdp()
        check_bsk()
    verdict()