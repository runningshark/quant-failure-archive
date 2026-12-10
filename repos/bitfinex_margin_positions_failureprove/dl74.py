# -*- coding: utf-8 -*-
"""下载 Bitfinex 公开接口里 BTC/USD 保证金多头、空头的总仓位（stats1 pos.size，1 分钟一个点），只留每天 00:00 UTC 那一分钟。原始数据不随研究公开。用法：py dl74.py"""
import csv, json, os, sys, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); END = 1793491200000   # 2026-11-01
for side in (sys.argv[1:] or ["long", "short"]):
    out = os.path.join(HERE, "data", "bfx_pos_%s.csv" % side); keep = {}; start = 1478400000000; n = 0
    while start < END:
        u = "https://api-pub.bitfinex.com/v2/stats1/pos.size:1m:tBTCUSD:%s/hist?limit=10000&sort=1&start=%d" % (side, start)
        for k in range(8):
            try: d = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research-script/1.0", "Accept": "application/json"}), timeout=60).read()); break
            except Exception as e: time.sleep(5 + 10 * k)
        else: raise RuntimeError(u)
        if not d: break
        for t, v in d:
            if t % 86400000 == 0 and t < END: keep[t] = v
        nxt = d[-1][0] + 60000
        if nxt <= start: break
        start = nxt; n += 1; time.sleep(1.2)
        if n % 50 == 0: print(side, n, time.strftime("%Y-%m-%d", time.gmtime(start / 1000)), len(keep), flush=True)
    with open(out, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["t", "pos"]); [w.writerow([t, keep[t]]) for t in sorted(keep)]
    print(side, "done", len(keep), flush=True)
