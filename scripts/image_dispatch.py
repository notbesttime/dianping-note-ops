# 统一调度层：自动挑一个能用的出图后端执行任务。
#
# 后端优先级（由探测结果决定，不是写死）：
#   1. python-pillow  —— 有 Pillow 就用（封面字体最好：站酷快乐体）
#   2. powershell    —— Windows 自带 .NET System.Drawing，零安装
#   3. node          —— 有 node 时（需 jpeg-js/pngjs）
#   4. none          —— 都不可用 → 退回「施工单模式」
#
# 用法：
#   python image_dispatch.py probe
#   python image_dispatch.py build   <job.json>
#   python image_dispatch.py dedup   <目录> [阈值]
#   python image_dispatch.py sheet   <目录> <输出.jpg> [列数]
#
# job.json 结构与 build_note.py 一致：
#   { "src_files": [...], "out_dir": "...", "cover": 1, "cover_lines": [...],
#     "cover_sub": "...", "singles": [...], "collages": [["tb2",[1,2]], ...] }
#!/usr/bin/env python
# -*- coding: utf-8 -*-
import sys, os, json, subprocess, tempfile, shutil, sysconfig
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

HERE = os.path.dirname(os.path.abspath(__file__))
PS1 = os.path.join(HERE, 'image_ops.ps1')


def _run(cmd, timeout=180, cwd=None):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8',
                           errors='replace', timeout=timeout, cwd=cwd)
        return (p.stdout or '') + (p.stderr or ''), p.returncode
    except Exception as e:
        return str(e), 1


def has_pillow():
    out, rc = _run([sys.executable, '-c', 'import PIL;print(PIL.__version__)'], 40)
    return rc == 0


def has_powershell():
    if os.name != 'nt':
        return False
    out, rc = _run(['powershell.exe', '-NoProfile', '-Command',
                    'Add-Type -AssemblyName System.Drawing; [System.Drawing.Bitmap]::new(4,4).Dispose(); "OK"'], 40)
    return 'OK' in out


def has_node():
    out, rc = _run(['node', '-e', 'process.exit(typeof WebSocket==="function"?0:1)'], 30)
    return rc == 0


def backends():
    b = []
    if has_pillow():
        b.append('python-pillow')
    if has_powershell():
        b.append('powershell')
    if has_node():
        b.append('node')
    return b


def do_probe():
    bs = backends()
    print(json.dumps({
        'backends': bs,
        'primary': bs[0] if bs else None,
        'zero_install': ('powershell' in bs),
        'note': 'powershell 后端零安装（Windows 自带 .NET），其余要装包',
    }, ensure_ascii=False, indent=1))
    return 0 if bs else 1


def do_build(job_path):
    job = json.load(open(job_path, encoding='utf-8'))
    bs = backends()
    if not bs:
        print('[!] 没有任何可用的出图后端，退回施工单模式')
        return 2
    if bs[0] == 'python-pillow':
        return do_build_py(job)
    if bs[0] == 'powershell':
        return do_build_ps(job)
    return do_build_node(job)


def do_build_py(job):
    os.makedirs(job['out_dir'], exist_ok=True)
    cfg = dict(job)
    cfg['output_root'] = os.path.join(tempfile.gettempdir(), 'dp_dispatch')
    cfg['date'] = 'out'
    cfg.setdefault('note_file', os.path.join(tempfile.gettempdir(), 'dp_dispatch_note.txt'))
    cfg.setdefault('keywords_file', os.path.join(tempfile.gettempdir(), 'dp_dispatch_kw.txt'))
    # build_note.py 会读这两个文件；没有就造占位
    for _k in ('note_file', 'keywords_file'):
        if not os.path.isfile(cfg[_k]):
            open(cfg[_k], 'w', encoding='utf-8').write('')
    p = os.path.join(cfg['output_root'], 'out', cfg.get('store', 'store'), '笔记 1')
    cfg['out_dir'] = p
    cpath = os.path.join(tempfile.gettempdir(), 'dp_dispatch_cfg.json')
    json.dump(cfg, open(cpath, 'w', encoding='utf-8'), ensure_ascii=False)
    out, rc = _run([sys.executable, os.path.join(HERE, 'build_note.py'), cpath], 300)
    print(out.strip())
    if os.path.isdir(p):
        for f in os.listdir(p):
            if f.endswith('.jpg'):
                shutil.copy2(os.path.join(p, f), os.path.join(job['out_dir'], f))
    return rc


def do_build_ps(job):
    os.makedirs(job['out_dir'], exist_ok=True)
    psjob = dict(job)
    psjob['cmd'] = 'build'
    psjob['out_dir'] = job['out_dir']
    jpath = os.path.join(tempfile.gettempdir(), 'dp_dispatch_job.json')
    json.dump(psjob, open(jpath, 'w', encoding='utf-8'), ensure_ascii=False)
    out, rc = _run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass',
                    '-File', PS1, '-Job', jpath], 300)
    print(out.strip())
    return rc


def node_modules_ok():
    # image_ops.js 需要 jpeg-js + pngjs（sharp 可选，用于封面中文）
    for m in ('jpeg-js', 'pngjs'):
        if not os.path.isdir(os.path.join(HERE, 'node_modules', m)):
            return False
    return True


def npm_install():
    # npm.cmd 在部分环境里是坏的，直接调 node npm-cli.js
    node = shutil.which('node')
    if not node:
        return False
    nodedir = os.path.dirname(node)
    cli = os.path.join(nodedir, 'node_modules', 'npm', 'bin', 'npm-cli.js')
    if os.path.isfile(cli):
        out, rc = _run([node, cli, 'install', 'jpeg-js', 'pngjs', '--no-audit', '--no-fund'], 300, cwd=HERE)
        if rc == 0:
            return True
    out, rc = _run(['npm', 'install', 'jpeg-js', 'pngjs', '--no-audit', '--no-fund'], 300, cwd=HERE)
    return rc == 0


def do_build_node(job):
    os.makedirs(job['out_dir'], exist_ok=True)
    if not node_modules_ok():
        print('[i] node 后端缺依赖，正在安装 jpeg-js/pngjs ...')
        if not npm_install():
            print('[!] node 依赖安装失败')
            return 3
    out, rc = _run(['node', os.path.join(HERE, 'image_ops.js'), job['out_dir'],
                    json.dumps(job, ensure_ascii=False)], 300)
    print(out.strip())
    return rc


def do_dedup(folder, thr):
    bs = backends()
    if bs and bs[0] == 'python-pillow':
        out, rc = _run([sys.executable, os.path.join(HERE, 'check_dedup.py'), folder, str(thr)], 180)
    elif 'powershell' in bs:
        j = {'cmd': 'dedup', 'dir': folder, 'min': thr}
        jp = os.path.join(tempfile.gettempdir(), 'dp_dispatch_dedup.json')
        json.dump(j, open(jp, 'w', encoding='utf-8'))
        out, rc = _run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass',
                        '-File', PS1, '-Job', jp], 180)
    else:
        print('[!] 无可用查重后端')
        return 2
    print(out.strip())
    return rc


def do_sheet(folder, out, cols):
    bs = backends()
    if bs and bs[0] == 'python-pillow':
        out_s, rc = _run([sys.executable, os.path.join(HERE, 'contact_sheet.py'), folder, out, str(cols)], 180)
    elif 'powershell' in bs:
        j = {'cmd': 'contact_sheet', 'dir': folder, 'out': out, 'cols': cols}
        jp = os.path.join(tempfile.gettempdir(), 'dp_dispatch_sheet.json')
        json.dump(j, open(jp, 'w', encoding='utf-8'))
        out_s, rc = _run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass',
                          '-File', PS1, '-Job', jp], 180)
    else:
        print('[!] 无可用总览图后端')
        return 2
    print(out_s.strip())
    return rc


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    mode = sys.argv[1]
    if mode == 'probe':
        return do_probe()
    if mode == 'build':
        return do_build(sys.argv[2])
    if mode == 'dedup':
        thr = int(sys.argv[3]) if len(sys.argv) > 3 else 40
        return do_dedup(sys.argv[2], thr)
    if mode == 'sheet':
        cols = int(sys.argv[4]) if len(sys.argv) > 4 else 5
        return do_sheet(sys.argv[2], sys.argv[3], cols)
    print(__doc__)
    return 1


sys.exit(main())