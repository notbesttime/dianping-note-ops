#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""CDP 直连读页面 innerText。不依赖 bsk，最省事。

用法：
  python cdp_read.py --ping
  python cdp_read.py <url> [等待秒数] [可选的 JS 表达式]
"""
import sys, json, time, urllib.request, urllib.parse
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PORT = int(__import__('os').environ.get('CDP_PORT', '9222'))
import websocket

def ping():
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/json/version' % PORT, timeout=4) as r:
            v = json.loads(r.read().decode())
        print('[OK] Chrome %s  port=%d' % (v.get('Browser'), PORT))
        return 0
    except Exception as e:
        print('[NG] 连不上 9222：%s' % str(e)[:80])
        print('     先跑 scripts/xhs_env.ps1')
        return 1

def new_tab(url):
    q = urllib.parse.quote(url, safe=':/?=&%#')
    req = urllib.request.Request('http://127.0.0.1:%d/json/new?%s' % (PORT, q), method='PUT')
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode('utf-8'))

def close_tab(tid):
    try:
        urllib.request.urlopen('http://127.0.0.1:%d/json/close/%s' % (PORT, tid), timeout=5).read()
    except Exception:
        pass

class Page:
    def __init__(self, ws_url):
        self.ws = websocket.create_connection(ws_url, timeout=45, suppress_origin=True)
        self.i = 0
    def ev(self, expr):
        self.i += 1
        self.ws.send(json.dumps({'id': self.i, 'method': 'Runtime.evaluate',
                                 'params': {'expression': expr, 'returnByValue': True, 'awaitPromise': True}}))
        while True:
            d = json.loads(self.ws.recv())
            if d.get('id') == self.i:
                r = d.get('result', {})
                if 'exceptionDetails' in r:
                    return '[EVAL_ERR] ' + json.dumps(r['exceptionDetails'], ensure_ascii=False)[:300]
                return r.get('result', {}).get('value')
    def close(self):
        try: self.ws.close()
        except Exception: pass

def main():
    args = sys.argv[1:]
    if not args or args[0] == '--ping':
        return ping()
    url = args[0]
    wait = float(args[1]) if len(args) > 1 else 8.0
    expr = args[2] if len(args) > 2 else 'document.body.innerText'
    t = new_tab(url)
    time.sleep(wait)
    p = Page(t['webSocketDebuggerUrl'])
    try:
        print('TITLE:', p.ev('document.title'))
        print('URL  :', p.ev('location.href'))
        print('=' * 60)
        v = p.ev(expr)
        print(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False))
    finally:
        p.close(); close_tab(t['id'])
    return 0

if __name__ == '__main__':
    sys.exit(main())
