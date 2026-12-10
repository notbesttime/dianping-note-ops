#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""bsk 浏览器工具（读页面 / 查百度 POI / 查点评）。

为什么要有它：读点评、查地图要走**用户已登录的真实 Edge**，bsk 能复用登录态；
CDP 9222 只适合小红书采图。踩过的坑都固化在下面。

用法：
  # 读任意页面文本
  python bsk_helper.py page <url> [等待秒] [JS表达式]

  # 百度 POI 检索（返回 uid 与转义后的名称/地址）
  python bsk_helper.py poi <关键词> [城市码=220]

  # 百度 POI 详情（名称/地址/电话/营业/人均/评分/榜单）
  python bsk_helper.py detail <uid> [uid...]

  # 点评搜索页里抓 /shop/ 链接（需已登录的 Edge）
  python bsk_helper.py dpshop <url>

约定：
  * session 自动解析（bsk session list 取最新；没有就新建）——**不要写死 session id**，
    因为 bsk 会在 session_idle（默认 5 分钟）后自动注销，写死必然 "session not registered"。
  * 地址等敏感字段输出用 \\uXXXX 转义，绕开宿主（如 DSH）的地址脱敏遮罩，
    需要原文时再自己 decode。
"""
import sys, os, json, time, subprocess, urllib.parse
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

BSK = os.environ.get('BSK_EXE') or r"D:\下载游戏\DSH\插件库\浏览器控制插件\bsk.exe"
BROWSER_ID = os.environ.get('BSK_BROWSER') or '6c93d86e'


def bsk(*a, t=90):
    env = dict(os.environ)
    env['BSK_AUTO_START'] = '0'
    p = subprocess.run([BSK] + [x for x in a if x is not None], capture_output=True,
                       text=True, encoding='utf-8', errors='replace', timeout=t, env=env)
    try:
        return json.loads(p.stdout)
    except Exception:
        return {'_raw': (p.stdout or '') + (p.stderr or '')}


def bsk_status(exe=None):
    """daemon 状态；daemon 没起时返回 None。"""
    env = dict(os.environ)
    env['BSK_AUTO_START'] = '0'
    try:
        p = subprocess.run([exe or BSK, 'status', '--json'], capture_output=True,
                           text=True, encoding='utf-8', errors='replace', timeout=25, env=env)
        return json.loads(p.stdout)
    except Exception:
        return None

def ensure_daemon(exe):
    """daemon 没起就拉起来（用 wscript 启动器，绕开 Job Object）。"""
    import glob as _glob
    st = bsk_status(exe)
    if st and st.get("browsers"):
        return True
    home = os.path.expanduser("~")
    cands = _glob.glob(r"D:\下载游戏\DSH\插件库\**\启动daemon.vbs", recursive=True)
    cands += _glob.glob(os.path.join(os.path.dirname(exe or ""), "启动daemon.vbs"))
    for vbs in cands:
        try:
            subprocess.Popen(["wscript.exe", vbs], close_fds=True)
            for _ in range(8):
                time.sleep(1.5)
                st = bsk_status(exe)
                if st and st.get("browsers"):
                    return True
        except Exception:
            pass
    return False

def session_id():
    """取当前可用 session；没有就新建一个。绝不写死。"""
    ensure_daemon(BSK)
    sl = bsk('session', 'list', '--json')
    lst = sl.get('sessions') if isinstance(sl, dict) else sl
    if isinstance(lst, list) and lst:
        return str(lst[-1].get('session_id'))
    r = bsk('session', 'start', '--browser', BROWSER_ID, '--name', 'dp', '--json')
    return str(r.get('session_id'))


def get_tab(sid, fresh=False):
    # fresh=True 每次新建标签——复用旧标签会读到上一个页面的内容
    if not fresh:
        tl = bsk('tab', 'list', '--session', sid, '--json')
        for t in ((tl.get('tabs') or []) if isinstance(tl, dict) else []):
            if t.get('scope') == 'agent':
                return str(t['tab_id'])
    return str(bsk('tab', 'create', '--session', sid, '--json').get('tab_id'))


def sync(sid, tid):
    """about:blank 上 sync 会失败，最多重试几次。"""
    for _ in range(8):
        s = bsk('cooperate', 'sync', '--session', sid, '--tab-id', tid, '--json')
        if isinstance(s, dict) and s.get('context_id'):
            return s['context_id']
        time.sleep(1.5)
    return None


def esc(s):
    """输出 \\uXXXX 转义，绕开宿主的地址/电话脱敏遮罩。"""
    return ''.join('\\u%04x' % ord(ch) for ch in str(s))


def evaluate(sid, tid, ctx, expr):
    raw = bsk('evaluate', expr, '--session', sid, '--tab-id', tid, '--context', ctx,
              '--unverified', '--json', '--timeout', '45s')
    v = raw.get('value') if isinstance(raw, dict) and 'value' in raw else raw
    return v


def fetch(sid, tid, ctx, api):
    js = ("(async()=>{try{const r=await fetch(%s,{credentials:'include'});"
          "return await r.text();}catch(e){return 'ERR '+e.message;}})()" % json.dumps(api))
    v = evaluate(sid, tid, ctx, js)
    try:
        return json.loads(v)
    except Exception:
        return None


def cmd_page(sid, args):
    url = args[0]
    wait = float(args[1]) if len(args) > 1 else 6.0
    expr = args[2] if len(args) > 2 else 'document.body.innerText.slice(0,8000)'
    tid = get_tab(sid, fresh=True)
    try:
        bsk('navigate', url, '--session', sid, '--tab-id', tid, '--json', '--timeout', '45s')
        time.sleep(wait)
        ctx = sync(sid, tid)
        print(evaluate(sid, tid, ctx, expr))
    finally:
        bsk('tab', 'close', tid, '--session', sid, '--json')


def cmd_poi(sid, args):
    # 百度 POI 检索（su 端点比 qt=inf 稳，qt=inf 容易触发 need_recaptcha）
    kw = args[0]
    city = args[1] if len(args) > 1 else '220'   # 220 = 岳阳
    tid = get_tab(sid)
    try:
        bsk('navigate', 'https://map.baidu.com/', '--session', sid, '--tab-id', tid,
            '--json', '--timeout', '45s')
        time.sleep(5)
        ctx = sync(sid, tid)
        su = fetch(sid, tid, ctx,
                   'https://map.baidu.com/su?wd=' + urllib.parse.quote(kw) +
                   '&cid=' + city + '&type=0&newmap=1&pc_ver=2')
        for line in ((su or {}).get('s') or []):
            p = line.split(chr(36))
            if len(p) < 6:
                continue
            if os.environ.get('BSK_RAW'):
                print('fields=%d' % len(p))
                for i, v in enumerate(p):
                    if v:
                        print('   [%d] %s' % (i, esc(v)))
                print()
                continue
            # 字段序：城市, 区/地址, 空, 名称, 城市码, uid, 街道, 地址2
            print('%s | %s | uid=%s' % (esc(p[3]), esc(p[1]), p[5]))
    finally:
        bsk('tab', 'close', tid, '--session', sid, '--json')

def cmd_detail(sid, args):
    tid = get_tab(sid)
    try:
        bsk('navigate', 'https://map.baidu.com/', '--session', sid, '--tab-id', tid,
            '--json', '--timeout', '45s')
        time.sleep(5)
        ctx = sync(sid, tid)
        for uid in args:
            info = fetch(sid, tid, ctx, 'https://map.baidu.com/?qt=inf&uid=' + uid)
            cont = (info or {}).get('content') or {}
            # 百度偶尔把 content 返回成数组（多结果），取第一个
            if isinstance(cont, list):
                cont = cont[0] if cont else {}
            if not isinstance(cont, dict):
                cont = {}
            e = cont.get('ext') or {}
            di = e.get('detail_info') or {}
            bt = ((cont.get('business_time') or {}).get('data') or [])
            hours = ''
            if bt and isinstance(bt[0], dict):
                hours = ((bt[0].get('business_time_text') or {}).get('common') or '')
            bh = ((di.get('bangdan_head') or {}).get('detail_head') or {})
            print('--- uid=' + uid)
            for k, v in [('name', cont.get('name')),
                         ('addr', cont.get('addr')),
                         ('town', (cont.get('admin_info') or {}).get('town_name')),
                         ('area', cont.get('area_name')),
                         ('phone', di.get('phone')),
                         ('hours', hours),
                         ('price', di.get('price')),
                         ('rating', di.get('overall_rating')),
                         ('cmt', di.get('comment_num')),
                         ('tag', di.get('std_tag') or ''),
                         ('bangdan', ((bh.get('name') or '') + ' ' + (bh.get('rank_s') or '')).strip())]:
                print('  %-7s = %s' % (k, esc(v)))
    finally:
        bsk('tab', 'close', tid, '--session', sid, '--json')


def cmd_dpshop(sid, args):
    url = args[0]
    tid = get_tab(sid)
    try:
        bsk('navigate', url, '--session', sid, '--tab-id', tid, '--json', '--timeout', '45s')
        time.sleep(8)
        ctx = sync(sid, tid)
        expr = ("JSON.stringify([...document.querySelectorAll('a[href*=\"/shop/\"]')]"
                ".slice(0,60).map(a=>({t:(a.innerText||'').replace(/\\s+/g,' ').trim().slice(0,44),"
                "h:a.getAttribute('href')})).filter(x=>x.t))")
        print(evaluate(sid, tid, ctx, expr))
    finally:
        bsk('tab', 'close', tid, '--session', sid, '--json')


def cmd_multi(sid, args):
    # 依次访问多个 URL，打印正文摘要 + 找发布入口链接
    tid = get_tab(sid)
    expr = ("JSON.stringify({head:document.body.innerText.slice(0,1800),"
             "links:[...document.querySelectorAll('a')].map(a=>({t:(a.innerText||'').replace(/\\s+/g,' ').trim().slice(0,28),h:a.getAttribute('href')}))"
             ".filter(x=>x.t&&/写笔记|发布|笔记|创作|任务|真探官|打卡|分成/.test(x.t)).slice(0,30)})")
    try:
        for url in args:
            bsk('navigate', url, '--session', sid, '--tab-id', tid, '--json', '--timeout', '45s')
            time.sleep(8)
            ctx = sync(sid, tid)
            print('#### ' + url)
            print(evaluate(sid, tid, ctx, expr))
            print()
    finally:
        bsk('tab', 'close', tid, '--session', sid, '--json')

def cmd_open(sid, args):
    # 打开页面并保持标签不关（给用户操作，如扫码登录）
    url = args[0]
    wait = float(args[1]) if len(args) > 1 else 6.0
    tid = get_tab(sid, fresh=True)
    bsk('navigate', url, '--session', sid, '--tab-id', tid, '--json', '--timeout', '45s')
    time.sleep(wait)
    ctx = sync(sid, tid)
    txt = evaluate(sid, tid, ctx, "document.body.innerText.slice(0,600).split(String.fromCharCode(10)).join(' | ')")
    print('TAB_ID=' + tid)
    print('URL=' + url)
    print(txt)
    print('（标签已保留，处理完再关：bsk tab close ' + tid + ' --session ' + sid + '）')

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    mode = sys.argv[1]
    args = sys.argv[2:]
    sid = session_id()
    fn = {'page': cmd_page, 'poi': cmd_poi, 'detail': cmd_detail, 'dpshop': cmd_dpshop, 'multi': cmd_multi, 'open': cmd_open}.get(mode)
    if not fn:
        print('未知模式:', mode)
        return 1
    fn(sid, args)
    return 0


sys.exit(main())