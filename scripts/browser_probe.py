#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 浏览器能力探测：判断这台机器现在能走哪条路。
#
# 输出 JSON，四条路各自标记可用/不可用及原因：
#   cdp_chrome / cdp_edge : 9222 端口活着，且是 Chrome / Edge
#   cdp_start             : 9222 没起，但能找到浏览器可执行文件（可拉起）
#   bsk                   : bsk.exe 在 + daemon 活着 + 扩展已连
#   bsk_install           : bsk.exe 在，但 daemon 没起（可 wscript 拉起）
#   bsk_missing           : 找不到 bsk.exe（需用户安装）
#
# 另给 default_read / default_collect 两项建议。
#
# 用法： python browser_probe.py [--json]

import sys, os, json, glob, subprocess, urllib.request, time
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CHROME_CANDS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]
USER_CANDS = [
    r"\AppData\Local\Google\Chrome\Application\chrome.exe",
    r"\AppData\Local\Microsoft\Edge\Application\msedge.exe",
]


def find_exes():
    user = os.environ.get("USERNAME", "")
    home = os.path.expanduser("~")
    found = []
    for c in CHROME_CANDS:
        if os.path.isfile(c):
            found.append(c)
    for rel in USER_CANDS:
        p = home + rel
        if os.path.isfile(p):
            found.append(p)
    return found


def cdp_alive(port=9222):
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/json/version" % port, timeout=3) as r:
            return json.loads(r.read().decode())
    except Exception:
        return None


def find_bsk():
    cands = []
    env = os.environ.get("BSK_EXE")
    if env:
        cands.append(env)
    cands += glob.glob(r"D:\下载游戏\DSH\插件库\**\bsk.exe", recursive=True)
    home = os.path.expanduser("~")
    cands += glob.glob(home + r"\.local\bin\bsk.exe")
    cands += glob.glob(home + r"\bsk\bsk.exe")
    for c in cands:
        if os.path.isfile(c):
            return c
    return None


def bsk_status(exe):
    env = dict(os.environ)
    env["BSK_AUTO_START"] = "0"
    try:
        p = subprocess.run([exe, "status", "--json"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=25, env=env)
        return json.loads(p.stdout)
    except Exception:
        return None


def start_bsk(exe):
    # DSH 命令跑在 Job Object 里，bsk daemon 无法脱离成独立进程，
    # 必须借 wscript 启动器（本机插件目录自带 启动daemon.vbs）。
    home = os.path.expanduser("~")
    cands = glob.glob(r"D:\下载游戏\DSH\插件库\**\启动daemon.vbs", recursive=True)
    cands += glob.glob(os.path.join(os.path.dirname(exe), "启动daemon.vbs"))
    cands += glob.glob(home + r"\**\启动daemon.vbs", recursive=True)
    for vbs in cands:
        try:
            subprocess.Popen(["wscript.exe", vbs], close_fds=True)
            time.sleep(4)
            st = bsk_status(exe)
            if st and st.get("browsers"):
                return True
        except Exception:
            pass
    return False


def start_cdp(exe=None):
    # 拉起带调试端口的浏览器窗口
    target = exe or (find_exes() or [None])[0]
    if not target:
        return False
    profile = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Chrome", "ayi_debug_profile")
    try:
        subprocess.Popen([target, "--remote-debugging-port=9222",
                         "--remote-allow-origins=*", "--user-data-dir=" + profile,
                         "--no-first-run", "--no-default-browser-check",
                         "https://www.xiaohongshu.com"], close_fds=True)
        for _ in range(12):
            time.sleep(1.5)
            if cdp_alive():
                return True
    except Exception:
        pass
    return False

def main():
    as_json = "--json" in sys.argv
    if "--start-bsk" in sys.argv:
        exe = find_bsk()
        ok = start_bsk(exe) if exe else False
        print("bsk daemon started: %s" % ok)
        return 0 if ok else 1
    if "--start-cdp" in sys.argv:
        print("cdp started: %s" % start_cdp())
        return 0
    info = {}
    exes = find_exes()
    info["browsers"] = [os.path.basename(e) for e in exes]
    info["browser_paths"] = exes
    v = cdp_alive()
    info["cdp_alive"] = bool(v)
    info["cdp_browser"] = (v or {}).get("Browser", "")
    info["cdp_chrome"] = bool(v) and "Chrome" in (v or {}).get("Browser", "")
    info["cdp_edge"] = bool(v) and "Edg" in (v or {}).get("Browser", "")
    info["cdp_start"] = bool(exes) and not v

    bsk = find_bsk()
    info["bsk_exe"] = bsk or ""
    st = bsk_status(bsk) if bsk else None
    info["bsk_daemon"] = bool(st and st.get("browsers"))
    info["bsk_browsers"] = [b.get("browser_name") for b in (st or {}).get("browsers", [])]
    info["bsk_install"] = bool(bsk)
    info["bsk_missing"] = not bsk

    collect = []
    read = []
    if info["cdp_chrome"] or (info["cdp_alive"] and not info["cdp_edge"]):
        collect.append("cdp")
    if info["cdp_start"]:
        collect.append("cdp(需先拉起)")
    if info["bsk_daemon"]:
        collect.append("bsk")
        read.append("bsk(带登录态，优先)")
    if info["cdp_alive"]:
        read.append("cdp")
    if info["cdp_start"]:
        read.append("cdp(需拉起+在该窗口登录)")
    info["default_collect"] = collect
    info["default_read"] = read

    if as_json:
        print(json.dumps(info, ensure_ascii=True, indent=1))
    else:
        for k, val in info.items():
            print("%-16s = %s" % (k, val))
    return 0


sys.exit(main())