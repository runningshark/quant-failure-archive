# -*- coding: utf-8 -*-
"""
把 Binance Vision 的日 K 线原始文件合成第二十一轮用的数据。用法：  py build_data.py <原始文件的根目录>（download_data.py 下载完会自动调用，根目录是 data/raw_daily）
原始文件的目录结构和数据站相同：
  <根>/futures/um/monthly/klines/<合约>/1d/<合约>-1d-<年-月>.zip     U 本位永续合约的月度日线（48 个合约）
  <根>/futures/um/daily/klines/<合约>/1d/<合约>-1d-<年-月-日>.zip    月度文件里缺的日子用日度文件补
  <根>/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-<年-月>.zip           BTCUSDT 现货的月度日线（2017-08 起）
写出：
  data/perp_<字段>.csv.gz   48 个合约每天的 open、high、low、close、qvol（成交额，USDT），2019-09-01 到 2026-10-31，没有数据记空
  data/btc_spot_ohlcv.csv   BTCUSDT 现货每天的 open、high、low、close、qvol，2017-08-17 到 2026-10-31
当天成交额为 0 的当作没有数据（和第一轮一样）。开盘时间是微秒的（2025 年起）先换成毫秒。价格原样照抄（字符串）。
"""
import csv
import datetime
import gzip
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
D0, D1 = "2019-09-01", "2026-10-31"
FIELDS = ("open", "high", "low", "close", "qvol")


def rows(fn):
    z = zipfile.ZipFile(fn)
    for line in z.read(z.namelist()[0]).decode().splitlines():
        p = line.strip().split(",")
        if p and p[0].strip().isdigit():
            yield p


def day(ms):
    t = int(ms)
    if t > 10 ** 14:
        t //= 1000
    return datetime.datetime.fromtimestamp(t / 1000.0, datetime.timezone.utc).date().isoformat()


def read_sym(root, kind, sym):
    out = {}
    for sub in ("monthly", "daily"):
        d = os.path.join(root, kind, sub, "klines", sym, "1d") if kind == "spot" else os.path.join(root, "futures", "um", sub, "klines", sym, "1d")
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if not fn.endswith(".zip"):
                continue
            for p in rows(os.path.join(d, fn)):
                k = day(p[0])
                if sub == "daily" and k in out:
                    continue
                if float(p[7]) == 0.0:
                    continue
                out[k] = (p[1], p[2], p[3], p[4], p[7])
    return out


def calendar(a, b):
    a, b = datetime.date.fromisoformat(a), datetime.date.fromisoformat(b)
    out = []
    while a <= b:
        out.append(a.isoformat())
        a += datetime.timedelta(days=1)
    return out


if __name__ == "__main__":
    root = sys.argv[1]
    syms = sorted(os.listdir(os.path.join(root, "futures", "um", "monthly", "klines")))
    days = calendar(D0, D1)
    have = {s: read_sym(root, "futures", s) for s in syms}
    for i, f in enumerate(FIELDS):
        with gzip.open(os.path.join(DATA, "perp_%s.csv.gz" % f), "wt", newline="") as g:
            w = csv.writer(g, lineterminator="\n")
            w.writerow(["date"] + syms)
            for d in days:
                w.writerow([d] + [have[s][d][i] if d in have[s] else "" for s in syms])
    b = read_sym(root, "spot", "BTCUSDT")
    ds = sorted(k for k in b if k <= D1)
    with open(os.path.join(DATA, "btc_spot_ohlcv.csv"), "w", newline="") as g:
        w = csv.writer(g, lineterminator="\n")
        w.writerow(["date"] + list(FIELDS))
        for d in ds:
            w.writerow([d] + list(b[d]))
    miss = [d for d in calendar(ds[0], ds[-1]) if d not in b]
    print("合约 %d 个；BTC 现货 %s 到 %s，%d 天，缺 %d 天 %s" % (len(syms), ds[0], ds[-1], len(ds), len(miss), miss[:5]))
