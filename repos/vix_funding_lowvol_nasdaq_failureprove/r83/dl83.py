# -*- coding: utf-8 -*-
"""从 Coin Metrics 社区数据（github.com/coinmetrics/data，CC BY-NC 4.0）下载每个资产的每日价格和流通市值。用法：py dl83.py"""
import csv, io, os, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "data", "cm"); RAW = "https://raw.githubusercontent.com/coinmetrics/data/master/csv/%s.csv"
def one(a):
    p = os.path.join(OUT, a + ".csv")
    if os.path.exists(p): return a, "skip"
    for k in range(5):
        try:
            t = urllib.request.urlopen(urllib.request.Request(RAW % a, headers={"User-Agent": "research-script/1.0"}), timeout=120).read().decode("utf-8"); break
        except Exception as e: time.sleep(3 + 5 * k)
    else: return a, "fail"
    r = csv.DictReader(io.StringIO(t)); cols = [c for c in ("time", "PriceUSD", "CapMrktCurUSD") if c in r.fieldnames]
    if "PriceUSD" not in cols: return a, "no price"
    with open(p, "w", newline="") as f:
        w = csv.writer(f); w.writerow(cols)
        for row in r: w.writerow([row[c] for c in cols])
    return a, "ok"
A = open(os.path.join(HERE, "assets.txt")).read().split()
with ThreadPoolExecutor(6) as ex:
    res = list(ex.map(one, A))
print({s: sum(1 for _, x in res if x == s) for s in set(x for _, x in res)}, [a for a, x in res if x not in ("ok", "skip")])
