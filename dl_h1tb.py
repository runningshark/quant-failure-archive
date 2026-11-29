# -*- coding: utf-8 -*-
"""重新下载主动买入成交额。用法：py dl_h1tb.py
来源和 download_data.py 相同（Binance Vision 的 U 本位永续 1 小时月度文件，CC BY-NC-SA 4.0），这里多留一列：
data/h1tb/<合约>.csv.gz：t、o、h、l、c、qv（成交额）、tbq（主动买入成交额）。要下载的月份在 data/needed_ranges.txt。"""
import concurrent.futures as cf, csv, gzip, io, os, time, urllib.request, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
URL = "https://data.binance.vision/data/futures/um/monthly/klines/%s/1h/%s-1h-%s.zip"

def months(a, b):
    y, m = map(int, a.split("-")); y2, m2 = map(int, b.split("-")); out = []
    while (y, m) <= (y2, m2):
        out.append("%04d-%02d" % (y, m)); m += 1
        if m == 13: y, m = y + 1, 1
    return out

def get(url, tries=4):
    for k in range(tries):
        try:
            return urllib.request.urlopen(url, timeout=60).read()
        except Exception as e:
            if getattr(e, "code", None) == 404: return None
            time.sleep(1 + 2 * k)
    raise RuntimeError(url)

def one(item):
    sym, ms = item
    out = os.path.join(HERE, "data", "h1tb", sym + ".csv.gz")
    if os.path.exists(out): return sym, 0
    R = []
    for m in ms:
        raw = get(URL % (sym, sym, m))
        if raw is None: continue
        z = zipfile.ZipFile(io.BytesIO(raw))
        for name in z.namelist():
            for r in csv.reader(io.TextIOWrapper(z.open(name), encoding="utf-8")):
                if r and r[0].strip().isdigit(): R.append(r)
    R.sort(key=lambda r: int(r[0]))
    with gzip.open(out + ".tmp", "wt", newline="") as f:
        w = csv.writer(f); w.writerow(["t", "o", "h", "l", "c", "qv", "tbq"])
        for r in R: w.writerow([r[0], r[1], r[2], r[3], r[4], r[7], r[10]])
    os.replace(out + ".tmp", out)
    return sym, len(R)

if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "data", "h1tb"), exist_ok=True)
    todo = []
    for line in open(os.path.join(HERE, "data", "needed_ranges.txt")):
        if line.strip():
            s, rr = line.strip().split(":"); ms = []
            for r in rr.split(","):
                a, b = r.split(".."); ms += months(a, b)
            todo.append((s, ms))
    with cf.ThreadPoolExecutor(4) as ex:
        for sym, n in ex.map(one, todo): print(sym, n, flush=True)
