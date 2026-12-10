# -*- coding: utf-8 -*-
"""第六十一轮取数：Coinbase Exchange 的小时线（BTC-USD、ETH-USD，公开接口，每次 300 根），币安现货小时线（Binance Vision 的月度文件）。用法：py dl61.py"""
import csv, io, json, os, time, urllib.request, zipfile, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "data")
def get(u, tries=6):
    for k in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research"}), timeout=60).read()
        except Exception as e:
            if getattr(e, "code", None) == 404: return None
            time.sleep(2 + 2 * k)
    raise SystemExit("取不到 " + u)
for coin in ("BTC", "ETH"):
    fn = os.path.join(OUT, "spot1h_%sUSDT.csv" % coin)
    if not os.path.exists(fn):
        rows = {}; y, m = 2017, 8
        while (y, m) <= (2026, 10):
            raw = get("https://data.binance.vision/data/spot/monthly/klines/%sUSDT/1h/%sUSDT-1h-%d-%02d.zip" % (coin, coin, y, m))
            if raw:
                z = zipfile.ZipFile(io.BytesIO(raw))
                for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
                    if r[0].isdigit():
                        t = int(r[0]); t = t // 1000 if t > 10 ** 14 else t      # 2025 年起的文件用微秒
                        rows[t] = (r[1], r[4])
            y, m = (y, m + 1) if m < 12 else (y + 1, 1)
        with open(fn, "w", newline="") as f:
            w = csv.writer(f); w.writerow(["open_time", "open", "close"]); [w.writerow([k, *rows[k]]) for k in sorted(rows)]
        print(coin, "币安现货小时线", len(rows), flush=True)
    fn = os.path.join(OUT, "coinbase1h_%sUSD.csv" % coin)
    if not os.path.exists(fn):
        rows = {}; d = dt.datetime(2017, 8, 1); end = dt.datetime(2026, 11, 1)
        while d < end:
            e = min(d + dt.timedelta(hours=299), end)
            for r in json.loads(get("https://api.exchange.coinbase.com/products/%s-USD/candles?granularity=3600&start=%sZ&end=%sZ" % (coin, d.isoformat(), e.isoformat()))):
                rows[int(r[0])] = (r[3], r[4])
            d = e + dt.timedelta(hours=1); time.sleep(0.25)
        with open(fn, "w", newline="") as f:
            w = csv.writer(f); w.writerow(["time", "open", "close"]); [w.writerow([k, *rows[k]]) for k in sorted(rows)]
        print(coin, "Coinbase 小时线", len(rows), flush=True)
