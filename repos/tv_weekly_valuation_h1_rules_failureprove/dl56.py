# -*- coding: utf-8 -*-
"""第五十六轮取数：Coinbase Exchange 公开接口的日线（BTC-USD、ETH-USD），每次最多 300 根。用法：py dl56.py"""
import csv, json, os, time, urllib.request, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
def get(prod, a, b):
    u = "https://api.exchange.coinbase.com/products/%s/candles?granularity=86400&start=%sT00:00:00Z&end=%sT00:00:00Z" % (prod, a, b)
    for k in range(5):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research"}), timeout=30))
        except Exception as e:
            time.sleep(2 + 2 * k)
    raise SystemExit("取不到 " + u)
for prod in ("BTC-USD",):
    rows = {}
    d = dt.date(2017, 8, 1)
    while d <= dt.date(2026, 11, 1):
        e = min(d + dt.timedelta(days=299), dt.date(2026, 11, 1))
        for r in get(prod, d.isoformat(), e.isoformat()):
            rows[int(r[0])] = r
        d = e + dt.timedelta(days=1); time.sleep(0.3)
    with open(os.path.join(HERE, "data", "coinbase_%s.csv" % prod.replace("-", "")), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["time", "low", "high", "open", "close", "volume"])
        for k in sorted(rows): w.writerow(rows[k])
    print(prod, len(rows), dt.datetime.utcfromtimestamp(min(rows)).date(), dt.datetime.utcfromtimestamp(max(rows)).date())
