#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 清理原始下载图：只保留「笔记 1 + 原图 + 两个 txt」
#
# 采集器会把每篇笔记的图都存进店铺目录（还多一份 P_ 去重版），
# 一家店动辄 50+ 张，其中 90% 是筛图时被剔掉的。
# 发布只需要「笔记 1」里那 6-9 张，原图留着是为了改动时不用重下。
#
# 用法：
#   python cleanup_raw.py <工作区>            # 清理所有日期目录
#   python cleanup_raw.py <工作区> --dry-run  # 只看会删多少
import os, sys, glob
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

KEEP_DIRS = {"原图", "笔记 1"}


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    ws = sys.argv[1]
    dry = "--dry-run" in sys.argv
    total_del = 0
    total_mb = 0.0
    for date in sorted(os.listdir(ws)):
        dp = os.path.join(ws, date)
        if not os.path.isdir(dp) or not date[:4].isdigit():
            continue
        for store in sorted(os.listdir(dp)):
            sp = os.path.join(dp, store)
            if not os.path.isdir(sp):
                continue
            killed = 0
            mb = 0.0
            for f in os.listdir(sp):
                fp = os.path.join(sp, f)
                if os.path.isdir(fp):
                    continue
                # 只删图片，留着 txt（关键词/口碑）
                if not f.lower().endswith((".jpg", ".jpeg", ".png")):
                    continue
                sz = os.path.getsize(fp) / 1024 / 1024
                if not dry:
                    os.remove(fp)
                killed += 1
                mb += sz
            if killed:
                total_del += killed
                total_mb += mb
                print("  %s / %s : 删 %d 张，%.1f MB" % (date, store, killed, mb))
    print()
    print(("【预演】" if dry else "【已删】") + "共 %d 张，%.1f MB" % (total_del, total_mb))
    return 0


if __name__ == "__main__":
    sys.exit(main())