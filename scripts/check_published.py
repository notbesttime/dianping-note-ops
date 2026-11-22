#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""查这家店是否已经做过（多 agent 共用 published.json，避免撞店）。

用法：
  python check_published.py "店名关键词"
  python check_published.py --list

匹配规则：先整体互含；再做「品牌名」互含（剥掉括号里的分店名），
避免「老王砂锅粥(南湖店)」被「行山咖啡(南湖店)」误判。
状态为「已放弃」的不算撞店（可以重做）。
"""
import sys, json, os, re
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

HERE = os.path.dirname(os.path.abspath(__file__))
CAND = [
    os.path.join(HERE, '..', 'published.json'),
    os.path.join(HERE, 'published.json'),
]

def load():
    for p in CAND:
        if os.path.isfile(p):
            return json.load(open(p, encoding='utf-8')), p
    return None, None

def brand(name):
    """剥掉括号与分隔符里的分店名，只留品牌"""
    b = re.split(r'[()（）\[\]【】·]', name or '')[0].strip()
    return b

def main():
    data, path = load()
    if not data:
        print('[!] 找不到 published.json，跳过查重（记得建一份）')
        return 0
    stores = [s for s in data.get('stores', []) if s.get('status') != '已放弃']

    if '--list' in sys.argv or len(sys.argv) < 2:
        print('共 %d 家（不含已放弃）：' % len(stores))
        for s in stores:
            print('  %s  %s  [%s]  %s' % (s.get('date'), s.get('name'), s.get('status'), s.get('notes', '')))
        return 0

    kw = sys.argv[1]
    k = kw.strip()
    kb = brand(k)

    hits = []
    for s in stores:
        n = s.get('name', '')
        nb = brand(n)
        # 1) 整体互含（只对完整店名，避免短词误命中）
        if len(k) >= 4 and (k in n or n in k):
            hits.append(s); continue
        # 2) 品牌名互含（品牌至少 3 字）
        if len(kb) >= 3 and len(nb) >= 3 and (kb in nb or nb in kb):
            hits.append(s)

    if hits:
        print('[!] 可能撞店：')
        for s in hits:
            print('  %s  %s  [%s]' % (s.get('date'), s.get('name'), s.get('status')))
        print()
        print('建议：换一家；或同店换一个完全不同的角度（并隔开一段时间）。')
        return 1

    print('[OK] 没找到这家的记录，可以开工：%s' % kw)
    return 0

if __name__ == '__main__':
    sys.exit(main())
