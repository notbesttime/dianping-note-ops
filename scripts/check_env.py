#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""环境自检：依赖 / ayi 技能 / Chrome 9222 / bsk / 内存。全绿才算能开工。"""
import os, sys, json, glob, ctypes, urllib.request
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

OK, BAD, WARN = '[OK]', '[NG]', '[!]'

def mem_gb():
    class MS(ctypes.Structure):
        _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong),
                    ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                    ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                    ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong),
                    ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]
    m = MS(); m.dwLength = ctypes.sizeof(MS)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys / 1024**3, m.ullTotalPhys / 1024**3

def find_ayi():
    cands = []
    env = os.environ.get('AYI_SKILL_DIR')
    if env: cands.append(env)
    home = os.path.expanduser('~')
    cands += [
        os.path.join(home, '.agents', 'skills', 'ayi-tandian-skill'),
        os.path.join(os.getcwd(), 'ayi-tandian-skill'),
        os.path.join(os.getcwd(), 'ayi-tandian-skill-workspace', 'ayi-tandian-skill'),
    ]
    cands += glob.glob(os.path.join(os.getcwd(), '**', 'xhs_downloader_v4.py'), recursive=False)
    for c in cands:
        if c and os.path.exists(os.path.join(c, 'xhs_downloader_v4.py')):
            return c
    return None

def _from_config(name):
    """本地配置：scripts/ 或仓库根下放一个 bsk.path，第一行写 bsk 绝对路径。
    该文件已在 .gitignore 里，不会被提交。"""
    here = os.path.dirname(os.path.abspath(__file__))
    for base in (here, os.path.join(here, '..')):
        f = os.path.join(base, name)
        if os.path.isfile(f):
            for line in open(f, encoding='utf-8'):
                line = line.strip()
                if line and not line.startswith('#'):
                    return line
    return None

def find_bsk():
    env = os.environ.get('BSK_PATH')
    if env and os.path.isfile(env): return env
    cfg = _from_config('bsk.path')
    if cfg and os.path.isfile(cfg): return cfg
    home = os.path.expanduser('~')
    for pat in [os.path.join(home, 'bsk', 'bsk.exe'),
                os.path.join(home, '.bsk', 'bsk.exe'),
                os.path.join(os.getcwd(), 'bsk.exe')]:
        if os.path.isfile(pat): return pat
    return None

def main():
    fails = 0
    print('=== Python ===')
    print('  ', OK, sys.version.split()[0], sys.executable)

    print('=== 依赖 ===')
    # 必需（出图 + CDP 采集）
    need = ['PIL', 'numpy', 'requests', 'websocket', 'cv2']
    # 可选：装了才有"自动质检网关"（人脸检测 + 文字/水印过滤）；没装则采集器会跳过这部分
    optional = ['rapidocr_onnxruntime', 'ultralytics']
    try:
        import importlib.util
        for m in need:
            ok = importlib.util.find_spec(m) is not None
            print('  ', OK if ok else BAD, m, '(必需)')
            if not ok: fails += 1
        for m in optional:
            ok = importlib.util.find_spec(m) is not None
            print('  ', OK if ok else WARN, m, '(可选：自动质检网关)')
        if not all(importlib.util.find_spec(m) is not None for m in optional):
            print('     ^ 未安装时自动质检关闭：人脸/文字/海报不会被自动拦，**必须人工逐张筛图**（references/04 的 12 类）')
    except Exception as e:
        print('  ', BAD, e); fails += 1

    print('=== ayi-tandian-skill ===')
    ayi = find_ayi()
    print('  ', OK if ayi else BAD, ayi or '未找到（需要 clone 仓库，见 SKILL.md）')
    if not ayi: fails += 1

    print('=== Chrome 9222 ===')
    try:
        with urllib.request.urlopen('http://127.0.0.1:9222/json/version', timeout=4) as r:
            v = json.loads(r.read().decode())
        print('  ', OK, v.get('Browser'))
    except Exception as e:
        print('  ', BAD, '连不上（先跑 scripts/xhs_env.ps1）:', str(e)[:60]); fails += 1

    print('=== bsk ===')
    bsk = find_bsk()
    print('  ', OK if bsk else WARN, bsk or '未找到（可选依赖；用环境变量 BSK_PATH 指定，或装好放 ~/bsk/）')

    print('=== 内存 ===')
    free, total = mem_gb()
    msg = '可用 %.2fGB / 共 %.2fGB' % (free, total)
    if free < 1.5:
        print('  ', BAD, msg, '→ 建议关掉多余 Chrome 标签，采集串行跑'); fails += 1
    elif free < 2.5:
        print('  ', WARN, msg, '→ 够用但紧，别并行采集')
    else:
        print('  ', OK, msg)

    print()
    if fails:
        print('结论：还有 %d 项没过，先修再开工。' % fails)
    else:
        print('结论：全绿，可以开工。')
    return 0 if fails == 0 else 1

if __name__ == '__main__':
    sys.exit(main())