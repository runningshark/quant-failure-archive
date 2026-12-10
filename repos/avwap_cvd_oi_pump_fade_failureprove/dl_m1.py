# -*- coding: utf-8 -*-
"""下载 268 个事件前 2 天到后 7 天的一分钟 K 线（Binance Vision 日度文件，CC BY-NC-SA 4.0），合成 data/m1/<合约>.csv.gz：
t（开盘时间，毫秒）、o、h、l、c、v（成交量）、tbv（主动买入量）。约 2,100 个小文件，几分钟。用法：py dl_m1.py"""
import concurrent.futures as cf, csv, gzip, io, os, time, urllib.parse, urllib.request, zipfile
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = "https://data.binance.vision/data/futures/um/daily/klines/%s/1m/%s-1m-%s.zip"

def get(url, tries=4):
    for k in range(tries):
        try:
            return urllib.request.urlopen(urllib.parse.quote(url, safe=":/"), timeout=60).read()
        except Exception as e:
            if getattr(e, "code", None) == 404: return None
            time.sleep(1 + 2 * k)
    raise RuntimeError(url)

def one(item):
    sym, days = item
    out = os.path.join(HERE, "data", "m1", sym + ".csv.gz")
    if os.path.exists(out): return sym, 0, 0
    R, miss = [], 0
    for d in days:
        raw = get(BASE % (sym, sym, d))
        if raw is None: miss += 1; continue
        z = zipfile.ZipFile(io.BytesIO(raw))
        for name in z.namelist():
            for r in csv.reader(io.TextIOWrapper(z.open(name), encoding="utf-8")):
                if r and r[0].strip().isdigit(): R.append(r)
    R.sort(key=lambda r: int(r[0]))
    with gzip.open(out + ".tmp", "wt", newline="") as f:
        w = csv.writer(f); w.writerow(["t", "o", "h", "l", "c", "v", "tbv"])
        for r in R: w.writerow([r[0], r[1], r[2], r[3], r[4], r[5], r[9]])
    os.replace(out + ".tmp", out)
    return sym, len(R), miss

if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "data", "m1"), exist_ok=True)
    ev = pd.read_csv(os.path.join(HERE, "data", "events24.csv"), parse_dates=["t0"])
    todo = []
    for sym, g in ev.groupby("symbol"):
        days = set()
        for t0 in g.t0:
            for k in range(-2, 8): days.add(str((t0 + pd.Timedelta(days=k)).date()))
        todo.append((sym, sorted(days)))
    with cf.ThreadPoolExecutor(6) as ex:
        for sym, n, miss in ex.map(one, todo):
            print(sym, n, "缺", miss, flush=True)
