# -*- coding: utf-8 -*-
"""第六十七轮取数（只下载，不算收益）。数据来自 data.binance.vision（CC BY-NC-SA 4.0）。用法：py dl67.py funding | m1
funding：所有 U 本位 USDT 永续每次结算的资金费（月度文件），2020-01 到 2026-10，已有的不重下。
m1：资金费 ≤ −0.5% 的每次结算，下载这个合约从结算前 1 天到结算后 4 天所在月份的 1 分钟线（月度文件；当月没有就按天下）。"""
import concurrent.futures as cf, csv, io, os, sys, time, urllib.parse, urllib.request, zipfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
V = "https://data.binance.vision/data/futures/um/"
def get(u, tries=5):
    u = urllib.parse.quote(u, safe=":/?=&%")
    for k in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research"}), timeout=90).read()
        except Exception as e:
            if getattr(e, "code", None) == 404: return None
            time.sleep(1 + 2 * k)
    return b"ERR"
MONTHS = [(y, m) for y in range(2020, 2027) for m in range(1, 13) if (y, m) <= (2026, 10)]
def funding(sym):
    fn = os.path.join(D, "funding", sym + ".csv")
    if os.path.exists(fn): return sym, "have"
    rows, err = [], 0
    for y, m in MONTHS:
        raw = get(V + "monthly/fundingRate/%s/%s-fundingRate-%d-%02d.zip" % (sym, sym, y, m))
        if raw == b"ERR": err += 1; continue
        if not raw: continue
        z = zipfile.ZipFile(io.BytesIO(raw))
        for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
            if r and r[0].isdigit(): rows.append(r[:3])
    if err: return sym, "ERR %d" % err
    with open(fn, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["calc_time", "funding_interval_hours", "last_funding_rate"]); w.writerows(rows)
    return sym, len(rows)
def events():
    out = []
    for f in sorted(os.listdir(os.path.join(D, "funding"))):
        with open(os.path.join(D, "funding", f)) as fh:
            for r in csv.DictReader(fh):
                if r["last_funding_rate"] and float(r["last_funding_rate"]) <= -0.005: out.append((f[:-4], int(r["calc_time"])))
    return out
def m1(job):
    sym, ym = job; fn = os.path.join(D, "m1", "%s_%s.npz" % (sym, ym))
    if os.path.exists(fn): return job, "have"
    raw = get(V + "monthly/klines/%s/1m/%s-1m-%s.zip" % (sym, sym, ym)); parts = []
    if raw and raw != b"ERR": parts = [raw]
    else:                                          # 当月的月度文件还没有（或下架当月），按天下
        y, m = map(int, ym.split("-"))
        for d in range(1, 32):
            r = get(V + "daily/klines/%s/1m/%s-1m-%s-%02d.zip" % (sym, sym, ym, d))
            if r and r != b"ERR": parts.append(r)
    T, O, H, L, C, Q = [], [], [], [], [], []
    for raw in parts:
        z = zipfile.ZipFile(io.BytesIO(raw))
        for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
            if r and r[0].isdigit():
                t = int(r[0]); t = t // 1000 if t > 10 ** 14 else t
                T.append(t); O.append(float(r[1])); H.append(float(r[2])); L.append(float(r[3])); C.append(float(r[4])); Q.append(float(r[7]))
    if not T: return job, 0
    o = np.argsort(T); np.savez_compressed(fn, t=np.array(T, np.int64)[o], o=np.array(O)[o], h=np.array(H)[o], l=np.array(L)[o], c=np.array(C)[o], qv=np.array(Q)[o])
    return job, len(T)
if __name__ == "__main__":
    if sys.argv[1] == "funding":
        syms = [s.strip() for s in open(os.path.join(D, "symbols_all.txt")) if s.strip().endswith("USDT")]
        with cf.ThreadPoolExecutor(12) as ex:
            for i, (s, n) in enumerate(ex.map(funding, syms)):
                if n != "have": print(i, s, n, flush=True)
    else:
        import datetime as dt
        jobs = set()
        for s, t in events():
            for k in (-1, 0, 1, 2, 3, 4):
                d = dt.datetime.utcfromtimestamp(t / 1000 + k * 86400); jobs.add((s, "%d-%02d" % (d.year, d.month)))
        jobs = sorted(jobs); print("要下的合约·月", len(jobs), flush=True)
        with cf.ThreadPoolExecutor(10) as ex:
            for i, (j, n) in enumerate(ex.map(m1, jobs)):
                if i % 50 == 0 or n == 0: print(i, j, n, flush=True)
