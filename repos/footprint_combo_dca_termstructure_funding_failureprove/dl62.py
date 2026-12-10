# -*- coding: utf-8 -*-
"""第六十二到六十六轮取数（只下载）：BTC、ETH 永续的 1 分钟线（Binance Vision，含主动买入成交额）；Deribit 永续的每小时资金费、DVOL 波动率指数（公开接口）。用法：py dl62.py"""
import csv, io, json, os, time, urllib.request, zipfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "data")
def get(u, tries=6):
    for k in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research"}), timeout=90).read()
        except Exception as e:
            if getattr(e, "code", None) == 404: return None
            time.sleep(2 + 2 * k)
    raise SystemExit("取不到 " + u)
MS = lambda y, m, d=1: int(time.mktime((y, m, d, 0, 0, 0, 0, 0, 0)) - time.timezone) * 1000
for cur in ("BTC", "ETH"):
    fn = os.path.join(OUT, "deribit_funding_%s.csv" % cur)
    if not os.path.exists(fn):
        rows = {}; a = MS(2019, 9); end = MS(2026, 11)
        while a < end:
            b = min(a + 25 * 86400000, end)
            for r in json.loads(get("https://www.deribit.com/api/v2/public/get_funding_rate_history?instrument_name=%s-PERPETUAL&start_timestamp=%d&end_timestamp=%d" % (cur, a, b)))["result"]:
                rows[r["timestamp"]] = (r["interest_1h"], r["index_price"])
            a = b; time.sleep(0.15)
        with open(fn, "w", newline="") as f:
            w = csv.writer(f); w.writerow(["time_ms", "interest_1h", "index_price"]); [w.writerow([k, *rows[k]]) for k in sorted(rows)]
        print(cur, "Deribit 资金费", len(rows), flush=True)
    fn = os.path.join(OUT, "dvol_%s.csv" % cur)
    if not os.path.exists(fn):
        rows = {}; a = MS(2021, 3); end = MS(2026, 11)
        while a < end:
            b = min(a + 300 * 86400000, end)
            for r in json.loads(get("https://www.deribit.com/api/v2/public/get_volatility_index_data?currency=%s&start_timestamp=%d&end_timestamp=%d&resolution=43200" % (cur, a, b)))["result"]["data"]:
                rows[r[0]] = r[1:5]
            a = b; time.sleep(0.15)
        with open(fn, "w", newline="") as f:
            w = csv.writer(f); w.writerow(["time_ms", "open", "high", "low", "close"]); [w.writerow([k, *rows[k]]) for k in sorted(rows)]
        print(cur, "DVOL", len(rows), flush=True)
for sym in ("BTCUSDT", "ETHUSDT"):
    fn = os.path.join(OUT, "m1_%s.npz" % sym)
    if os.path.exists(fn): continue
    T, C, Q, B = [], [], [], []; y, m = 2020, 3
    while (y, m) <= (2026, 10):
        raw = get("https://data.binance.vision/data/futures/um/monthly/klines/%s/1m/%s-1m-%d-%02d.zip" % (sym, sym, y, m))
        if raw:
            z = zipfile.ZipFile(io.BytesIO(raw))
            for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
                if r[0].isdigit():
                    t = int(r[0]); t = t // 1000 if t > 10 ** 14 else t
                    T.append(t // 60000); C.append(float(r[4])); Q.append(float(r[7])); B.append(float(r[10]))
        y, m = (y, m + 1) if m < 12 else (y + 1, 1)
    o = np.argsort(T); np.savez_compressed(fn, t=np.array(T, np.int64)[o], c=np.array(C)[o], qv=np.array(Q)[o], tb=np.array(B)[o])
    print(sym, "1 分钟线", len(T), flush=True)
