#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 已写店台账：查 / 记（存在 published.json 里，多 agent 共用）
#
# 用法：
#   python memory.py check --workspace <WS> --store "<店名>" [--days 7]
#   python memory.py add   --workspace <WS> --store "<全名含分店>" \
#                          --area "<详细位置：城市+区+社区+门牌>" \
#                          --title "<标题>" --picks "<选了哪些图>" \
#                          --notes "<补充>" [--status done|dropped]
#   python memory.py list  [--days 7]
#
# 落盘位置：优先 <WS>/published.json，其次本技能目录下的 published.json。
# 格式沿用既有 published.json（name/date/status/notes），
# 详细位置与选图记录写进 notes，避免破坏其他 agent 的读取。
import sys, os, json, re, argparse
from datetime import datetime, timedelta
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

HERE = os.path.dirname(os.path.abspath(__file__))
CAND = [os.path.join(HERE, '..', 'published.json'),
        os.path.join(HERE, 'published.json')]


def load(ws=None):
    paths = list(CAND)
    if ws:
        paths.insert(0, os.path.join(ws, 'published.json'))
    for p in paths:
        if os.path.isfile(p):
            try:
                return json.load(open(p, encoding='utf-8')), p
            except Exception:
                pass
    return None, None


def save(data, path):
    data['last_update'] = datetime.now().strftime('%Y-%m-%d')
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write('\n')


def brand(name):
    # 剥掉括号与分隔符里的分店名，只留品牌
    return re.split(r'[()（）\[\]【】·]', name or '')[0].strip()


def parse_date(s):
    try:
        return datetime.strptime((s or '')[:10], '%Y-%m-%d')
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('add'); a.add_argument('--workspace', required=True)
    a.add_argument('--store', required=True)
    a.add_argument('--area', default='', help='详细位置：城市+区+社区+街道门牌')
    a.add_argument('--title', default='')
    a.add_argument('--picks', default='', help='选了哪些图，几个字')
    a.add_argument('--notes', default='')
    a.add_argument('--status', default='未确认', help='未确认 / 已发布 / 已放弃')
    c = sub.add_parser('check'); c.add_argument('--workspace', required=True)
    c.add_argument('--store', required=True); c.add_argument('--days', type=int, default=7)
    l = sub.add_parser('list'); l.add_argument('--workspace'); l.add_argument('--days', type=int, default=0)
    args = ap.parse_args()

    data, path = load(args.workspace)
    if not data:
        data = {'_说明': '已写店台账（多 agent 共用）：每做完一篇追加一条，name 必须带分店后缀。',
                'last_update': datetime.now().strftime('%Y-%m-%d'), 'stores': []}
        path = (args.workspace or HERE)
        os.makedirs(path, exist_ok=True)
        path = os.path.join(path, 'published.json')

    stores = data.setdefault('stores', [])

    if args.cmd == 'add':
        note = ' / '.join(x for x in [args.area, args.title,
                                       ('选图:' + args.picks) if args.picks else '',
                                       args.notes] if x)
        stores.append({'name': args.store,
                       'date': datetime.now().strftime('%Y-%m-%d'),
                       'status': args.status,
                       'notes': note})
        save(data, path)
        print('[OK] 已记录到 %s' % path)
        print('     %s | %s' % (args.store, note))
        return 0

    if args.cmd == 'check':
        k = args.store.strip()
        kb = brand(k)
        cutoff = datetime.now() - timedelta(days=args.days)
        hits = []
        for s in stores:
            if s.get('status') == '已放弃':
                continue
            n = s.get('name', '')
            nb = brand(n)
            matched = False
            if len(k) >= 4 and (k in n or n in k):
                matched = True
            elif len(kb) >= 3 and len(nb) >= 3 and (kb in nb or nb in kb):
                matched = True
            if not matched:
                continue
            d = parse_date(s.get('date'))
            if args.days and d and d < cutoff:
                continue
            hits.append(s)
        if hits:
            print('[!] 可能撞店（最近 %d 天内）：' % args.days)
            for h in hits:
                print('  %s  %s  [%s]  %s' % (h.get('date'), h.get('name'), h.get('status'), h.get('notes', '')))
            print('')
            print('建议：换一家；或同店换一个完全不同的角度（并隔开一段时间）。')
            return 1
        print('[OK] 没找到「%s」的记录，可以开工。' % args.store)
        return 0

    if args.cmd == 'list':
        cutoff = datetime.now() - timedelta(days=args.days) if args.days else None
        rows = stores
        if cutoff:
            rows = [s for s in stores if (parse_date(s.get('date')) or cutoff) >= cutoff]
        print('台账 %s（%d 条）' % (path, len(stores)))
        for s in rows:
            print('  %s  %s  [%s]  %s' % (s.get('date'), s.get('name'), s.get('status'), s.get('notes', '')))
        return 0
    return 0


sys.exit(main())