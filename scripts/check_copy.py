#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""文案校验：字数 / 标题长度 / 标签 / 时间词 / 禁词 / 平台名。

用法： python check_copy.py <商铺点评笔记.txt>
"""
import sys, re
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

MUST = ['#大众点评真探官', '#笔记任务中心', '#每日成长任务']

TIME_WORDS = ['星期', '周一', '周二', '周三', '周四', '周五', '周六', '周日', '周末',
              '今天', '昨天', '明天', '早上', '上午', '中午', '下午', '傍晚', '晚上',
              '夜里', '夜宵', '饭点', '下班', '上班', '季节', '夏天', '冬天', '春天',
              '秋天', '天冷', '天热', '降温', '节假日', '假期', '点钟', '点半',
              '年初', '年底', '上个月', '下个月', '去年', '今年']

BANNED = ['天花板', '绝了', '绝绝子', '必吃', '必点', '首选', '闭眼冲', '冲就完了',
          '无敌', '完美', '顶级', '顶尖', '极致', '极品', '独一无二', '数一数二',
          '断层', '吊打', '碾压', '全网', '全城最', '夯实', '值得打卡',
          '门市价', '原价', '现价', '立省', '共省', '秒杀', '几折', '赶紧囤',
          '男朋友', '女朋友', '🥢', '▫️', '▪️']

PLATFORM = ['小红书', '抖音', '快手', '美团', '大众点评']

def main():
    if len(sys.argv) < 2:
        print('用法: python check_copy.py <笔记txt>'); return 1
    txt = open(sys.argv[1], encoding='utf-8').read()
    lines = [l for l in txt.splitlines()]
    title = lines[0].strip() if lines else ''
    tags = []
    for l in lines:
        if l.strip().startswith('#'):
            tags = [t for t in re.split(r'\s+', l.strip()) if t.startswith('#')]
            break
    body_lines = [l for l in lines if not l.startswith('🏠') and not l.startswith('📍')
                  and not l.strip().startswith('#') and l.strip() != title]
    body = ''.join(body_lines)
    body_n = len(re.sub(r'\s', '', body))

    problems = []
    print('标题: %s  (%d 字)' % (title, len(title)))
    print('正文: %d 字' % body_n)
    print('标签: %d 个' % len(tags))
    print()

    if len(title) > 20:
        problems.append('标题超过 20 字（%d）' % len(title))
    if not (260 <= body_n <= 340):
        problems.append('正文不在 260-340 字区间（%d）' % body_n)
    if len(tags) != 10:
        problems.append('标签必须恰好 10 个（当前 %d）' % len(tags))
    for m in MUST:
        if m not in tags:
            problems.append('缺少必带标签 %s' % m)

    hit_t = sorted({w for w in TIME_WORDS if w in txt})
    if hit_t:
        problems.append('出现时间词：%s' % '、'.join(hit_t))

    hit_b = sorted({w for w in BANNED if w in txt})
    if hit_b:
        problems.append('出现禁词：%s' % '、'.join(hit_b))

    # 「最」单独查（允许出现在必带标签里，但正文里不该有）
    if '最' in body:
        problems.append('正文出现「最」，改写')

    hit_p = sorted({w for w in PLATFORM if w in body})
    if hit_p:
        problems.append('正文出现平台名：%s' % '、'.join(hit_p))

    if not any(l.startswith('🏠') for l in lines):
        problems.append('缺少 🏠【店铺名称】行')
    if not any(l.startswith('📍') for l in lines):
        problems.append('缺少 📍【店铺地址】行（未确认地址时也要写商圈级）')

    if problems:
        print('[NG] %d 个问题：' % len(problems))
        for p in problems:
            print('  -', p)
        return 1

    print('[OK] 全部通过：标题/字数/标签/时间词/禁词/平台名/门店信息 均合规。')
    return 0

if __name__ == '__main__':
    sys.exit(main())
