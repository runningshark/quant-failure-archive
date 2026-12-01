# -*- coding: utf-8 -*-
"""币安 Vision：BTCUSDT、ETHUSDT 永续 1 小时线，2019-09 到 2026-10。"""
import io, os, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"); os.makedirs(D, exist_ok=True)
def get(job):
    s, m = job
    for k in range(6):
        try:
            b = urllib.request.urlopen("https://data.binance.vision/data/futures/um/monthly/klines/%s/1h/%s-1h-%s.zip" % (s, s, m), timeout=60).read(); break
        except Exception: b = None
    if not b: return None
    z = zipfile.ZipFile(io.BytesIO(b)); t = z.read(z.namelist()[0]).decode().strip().splitlines()
    if not t[0][0].isdigit(): t = t[1:]
    return pd.DataFrame([l.split(",")[:5] for l in t], columns=["t", "o", "h", "l", "c"]).assign(sym=s)
ms = [str(p) for p in pd.period_range("2019-09", "2026-10", freq="M")]
for s in ("BTCUSDT", "ETHUSDT"):
    with ThreadPoolExecutor(8) as ex: parts = [x for x in ex.map(get, [(s, m) for m in ms]) if x is not None]
    x = pd.concat(parts); x.to_csv(os.path.join(D, "%s_1h.csv" % s), index=False); print(s, len(x), len(parts), "个月")
