# -*- coding: utf-8 -*-
"""BTCUSDT、ETHUSDT 永续合约的 30 分钟 K 线（Binance Vision 月度文件，2020-03 到 2026-10）。只下载。"""
import csv, gzip, io, os, time, urllib.request, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
def get(url):
    for k in range(5):
        try: return urllib.request.urlopen(url, timeout=60).read()
        except Exception as e:
            if getattr(e, "code", None) == 404: return None
            time.sleep(1 + 2 * k)
    raise RuntimeError(url)
for sym in ("BTCUSDT", "ETHUSDT"):
    out = os.path.join(HERE, "data", "m30_%s.csv.gz" % sym)
    if os.path.exists(out): continue
    R = {}
    y, m = 2020, 3
    while (y, m) <= (2026, 10):
        raw = get("https://data.binance.vision/data/futures/um/monthly/klines/%s/30m/%s-30m-%04d-%02d.zip" % (sym, sym, y, m))
        if raw:
            z = zipfile.ZipFile(io.BytesIO(raw))
            for name in z.namelist():
                for r in csv.reader(io.TextIOWrapper(z.open(name), encoding="utf-8")):
                    if r and r[0].strip().isdigit(): R[int(r[0])] = r[:5]
        else: print("缺", sym, y, m)
        m += 1
        if m == 13: y, m = y + 1, 1
    with gzip.open(out, "wt", newline="") as f:
        w = csv.writer(f); w.writerow(["t", "o", "h", "l", "c"])
        for t in sorted(R): w.writerow(R[t])
    print(sym, len(R), flush=True)
