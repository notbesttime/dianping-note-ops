#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""轻量搜小红书：只拿笔记标题，不下图。用来确认店名/分店/口碑。

用法： python xhs_search.py "店名 城市"
"""
import sys, json, time, urllib.request, urllib.parse, websocket
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PORT = int(__import__('os').environ.get('CDP_PORT', '9222'))

def new_tab(url):
    q = urllib.parse.quote(url, safe=':/?=&%#')
    req = urllib.request.Request('http://127.0.0.1:%d/json/new?%s' % (PORT, q), method='PUT')
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode('utf-8'))

class P:
    def __init__(self, ws):
        self.ws = websocket.create_connection(ws, timeout=40, suppress_origin=True); self.i = 0
    def ev(self, e):
        self.i += 1
        self.ws.send(json.dumps({'id': self.i, 'method': 'Runtime.evaluate',
                                 'params': {'expression': e, 'returnByValue': True, 'awaitPromise': True}}))
        while True:
            d = json.loads(self.ws.recv())
            if d.get('id') == self.i:
                r = d.get('result', {})
                if 'exceptionDetails' in r: return None
                return r.get('result', {}).get('value')

JS = """(()=>{const out=[];document.querySelectorAll('section.note-item, .note-item, a[href*=\"/explore/\"]').forEach(el=>{const t=(el.innerText||'').replace(/\\s+/g,' ').trim();if(t)out.push(t.slice(0,120));});return JSON.stringify([...new Set(out)].slice(0,40));})()"""

def main():
    if len(sys.argv) < 2:
        print('用法: python xhs_search.py "关键词"'); return 1
    kw = sys.argv[1]
    url = 'https://www.xiaohongshu.com/search_result?keyword=' + urllib.parse.quote(kw) + '&source=web_search_result_notes'
    t = new_tab(url)
    time.sleep(6)
    p = P(t['webSocketDebuggerUrl'])
    try:
        print('TITLE:', p.ev('document.title'))
        v = p.ev(JS)
        try:
            for line in json.loads(v): print(' -', line)
        except Exception:
            print(v)
    finally:
        p.ws.close()
        try: urllib.request.urlopen('http://127.0.0.1:%d/json/close/%s' % (PORT, t['id']), timeout=5).read()
        except Exception: pass
    print()
    print('[提示] 这里只看到标题。门头/分店仍要打开笔记图片确认。')
    return 0

if __name__ == '__main__':
    sys.exit(main())
