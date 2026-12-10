# -*- coding: utf-8 -*-
"""第一百零九轮数据：币安 Vision 现货和 U 本位永续 1 小时 K 线（含成交额、主动买入成交额），2020-01 到 2026-10。用法：python dl109.py"""
import io, os, zipfile, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); os.makedirs(D, exist_ok=True)
COINS = ["BTC", "ETH", "BNB", "XRP", "ADA", "DOGE", "LINK", "LTC", "SOL", "AVAX"]
MONTHS = [str(p) for p in pd.period_range("2020-01", "2026-10", freq="M")]
COLS = ["t", "o", "h", "l", "c", "v", "ct", "qv", "n", "tbv", "tbq", "ig"]


def month(a):
    path, s, m = a
    try:
        b = urllib.request.urlopen("https://data.binance.vision/data/%s/monthly/klines/%s/1h/%s-1h-%s.zip" % (path, s, s, m), timeout=120).read()
    except urllib.error.HTTPError as e:
        if e.code == 404: return []
        raise
    z = zipfile.ZipFile(io.BytesIO(b)); t = z.read(z.namelist()[0]).decode().strip().splitlines()
    if not t[0][0].isdigit(): t = t[1:]
    return [l.split(",") for l in t]


def main():
    for c in COINS:
        for mk, path in [("spot", "spot"), ("perp", "futures/um")]:
            s = c + "USDT"; out = os.path.join(D, "%s_%s.csv.gz" % (mk, s))
            if os.path.exists(out): print(mk, s, "已有"); continue
            with ThreadPoolExecutor(8) as ex: rows = [r for part in ex.map(month, [(path, s, m) for m in MONTHS]) for r in part]
            x = pd.DataFrame(rows, columns=COLS)[["t", "o", "c", "qv", "tbq"]]; x["t"] = x.t.astype("int64"); x.loc[x.t > 1e14, "t"] //= 1000   # 2025 年起现货文件是微秒
            x = x.drop_duplicates("t").sort_values("t"); x.to_csv(out, index=False); print(mk, s, len(x), flush=True)


if __name__ == "__main__":
    main()
