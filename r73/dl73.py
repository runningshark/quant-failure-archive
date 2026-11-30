# -*- coding: utf-8 -*-
"""下载 Upbit 的 KRW-BTC、KRW-ETH 日线（公开接口，每天 00:00 UTC 收盘）和 FRED 的韩元汇率 DEXKOUS。原始数据不随研究公开。用法：py dl73.py"""
import csv, json, os, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
def get(u):
    for k in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"Accept": "application/json"}), timeout=60).read()
        except Exception: time.sleep(2 + 3 * k)
    raise RuntimeError(u)
for m in ("KRW-BTC", "KRW-ETH"):
    rows, to = {}, "2026-11-01T00:00:00Z"
    while True:
        d = json.loads(get("https://api.upbit.com/v1/candles/days?market=%s&count=200&to=%s" % (m, to)))
        if not d: break
        for r in d: rows[r["candle_date_time_utc"][:10]] = r["trade_price"]
        to = min(r["candle_date_time_utc"] for r in d) + "Z"; time.sleep(0.25)
        if len(d) < 200: break
    with open(os.path.join(HERE, "data", "upbit_%s.csv" % m), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["date", "close_krw"]); [w.writerow([k, rows[k]]) for k in sorted(rows)]
    print(m, len(rows), min(rows), max(rows))
open(os.path.join(HERE, "data", "DEXKOUS.csv"), "wb").write(get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXKOUS")); print("DEXKOUS ok")
