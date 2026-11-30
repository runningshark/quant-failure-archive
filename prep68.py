# -*- coding: utf-8 -*-
"""第六十八轮取数：Bybit 公开的逐笔成交（public.bybit.com/trading）和盘口历史（quote-saver.bycsi.com，200 档的推送记录）。
盘口按推送重建，每条推送之后记下：最优买价、最优卖价、前 10 档买量合计、前 10 档卖量合计。只下载、整理，不算收益。用法：py prep68.py"""
import concurrent.futures as cf, gzip, io, os, sys, time, urllib.request, zipfile
import numpy as np, orjson
from sortedcontainers import SortedDict
HERE = os.path.dirname(os.path.abspath(__file__)); RAW = os.path.join(HERE, "data", "raw"); NPZ = os.path.join(HERE, "data", "npz")
SYMS = ("BTCUSDT", "ETHUSDT")
DAYS = ["%s-10" % m for m in ("2025-11", "2025-12", "2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06", "2026-07", "2026-08", "2026-09", "2026-10")]
def nxt(d):
    import datetime as dt; return (dt.date.fromisoformat(d) + dt.timedelta(days=1)).isoformat()
def get(u, fn):
    if os.path.exists(fn): return fn
    for k in range(5):
        try:
            urllib.request.urlretrieve(u, fn + ".part"); os.replace(fn + ".part", fn); return fn
        except Exception as e:
            time.sleep(3 + 3 * k)
    raise SystemExit("取不到 " + u)
def trades(sym, d):
    out = os.path.join(NPZ, "tr_%s_%s.npz" % (sym, d))
    if os.path.exists(out): return out
    fn = get("https://public.bybit.com/trading/%s/%s%s.csv.gz" % (sym, sym, d), os.path.join(RAW, "%s%s.csv.gz" % (sym, d)))
    T, P, Q, S = [], [], [], []
    with gzip.open(fn, "rt") as f:
        next(f)
        for line in f:
            a = line.split(",")
            T.append(int(round(float(a[0]) * 1000))); S.append(1 if a[2] == "Buy" else -1); Q.append(float(a[3])); P.append(float(a[4]))
    T = np.array(T, np.int64); o = np.argsort(T, kind="stable")
    np.savez_compressed(out, t=T[o], p=np.array(P)[o], q=np.array(Q)[o], s=np.array(S, np.int8)[o]); os.remove(fn); return out
def book(sym, d):
    out = os.path.join(NPZ, "ob_%s_%s.npz" % (sym, d))
    if os.path.exists(out): return out
    fn = get("https://quote-saver.bycsi.com/orderbook/linear/%s/%s_%s_ob200.data.zip" % (sym, d, sym), os.path.join(RAW, "%s_%s_ob200.zip" % (d, sym)))
    z = zipfile.ZipFile(fn); B, A = SortedDict(), SortedDict(); rows = []
    with z.open(z.namelist()[0]) as f:
        for line in f:
            m = orjson.loads(line); dd = m["data"]
            if m["type"] == "snapshot": B.clear(); A.clear()
            for px, q in dd.get("b", []):
                p, v = float(px), float(q)
                if v == 0: B.pop(p, None)
                else: B[p] = v
            for px, q in dd.get("a", []):
                p, v = float(px), float(q)
                if v == 0: A.pop(p, None)
                else: A[p] = v
            if not B or not A: continue
            nb = len(B); bk = B.keys(); ak = A.keys()
            bv = sum(B[bk[nb - 1 - i]] for i in range(min(10, nb))); av = sum(A[ak[i]] for i in range(min(10, len(A))))
            rows.append((m.get("cts", m["ts"]), bk[nb - 1], ak[0], bv, av))
    r = np.array(rows, dtype=float); np.savez_compressed(out, t=r[:, 0].astype(np.int64), bid=r[:, 1], ask=r[:, 2], bv=r[:, 3], av=r[:, 4]); os.remove(fn); return out
if __name__ == "__main__":
    jobs = [(trades, s, d) for s in SYMS for d in DAYS] + [(trades, s, nxt(d)) for s in SYMS for d in DAYS] + [(book, s, d) for s in SYMS for d in DAYS]
    with cf.ProcessPoolExecutor(min(8, os.cpu_count())) as ex:
        futs = {ex.submit(f, s, d): (f.__name__, s, d) for f, s, d in jobs}
        for fu in cf.as_completed(futs):
            try: print(futs[fu], "ok", flush=True)
            except BaseException as e: print(futs[fu], "失败", e, flush=True)
