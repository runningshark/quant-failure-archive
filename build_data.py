# -*- coding: utf-8 -*-
"""
把 data/raw_daily/ 里 download_daily.py 下载的原始日 K 线合成第十七轮用的两个数据文件（data/daily/ 下面）。用法：  py build_data.py [perp_flow spot_flow]
  data/daily/perp_flow.csv.gz    48 个合约每天的收盘价、成交额、成交笔数、主动买入成交额（Binance Vision 日线；成交额为 0 的日子当作没有）
  data/daily/spot_flow.csv.gz    对应现货每天的成交额、成交笔数、主动买入成交额（同上）
和第十五轮的 build_data.py 里的 perp_flow 是同一段代码；spot_flow 是这一轮加的，规则相同。
"""
import csv
import datetime
import gzip
import json
import os
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
RAWD = os.path.join(DATA, "raw_daily")


def iso(ms):
    return datetime.datetime.fromtimestamp(ms / 1000.0, datetime.timezone.utc).date().isoformat()


def zrows(path):
    z = zipfile.ZipFile(path)
    for line in z.read(z.namelist()[0]).decode().splitlines():
        p = line.strip().split(",")
        if p and p[0].strip().isdigit():
            yield p


def klines_dir(d):
    """一个合约（或现货）目录下所有月度、日度 1d 文件 → {日期: (收盘价字符串, 成交额, 成交笔数, 主动买入成交额)}，月度优先。"""
    out = {}
    if not os.path.isdir(d):
        return out
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(".zip"):
            continue
        for p in zrows(os.path.join(d, fn)):
            t = int(p[0])
            if t > 10 ** 14:
                t //= 1000
            out.setdefault(iso(t), (p[4], float(p[7]), int(p[8]), float(p[10])))
    return out


def perp_flow():
    meta = json.load(open(os.path.join(DATA, "daily", "spot_map.json")))
    rows = []
    for p in sorted(meta["spot"]):
        m = klines_dir(os.path.join(RAWD, "futures", "um", "monthly", "klines", p, "1d"))
        dd = klines_dir(os.path.join(RAWD, "futures", "um", "daily", "klines", p, "1d"))
        for k, v in dd.items():
            m.setdefault(k, v)
        for d in sorted(m):
            if "2019-09-01" <= d <= "2026-10-31" and m[d][1] > 0:
                c, qv, n, tq = m[d]
                rows.append((d, p, "%.10g" % float(c), "%.10g" % qv, n, "%.10g" % tq))
    with gzip.open(os.path.join(DATA, "daily", "perp_flow.csv.gz"), "wt", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "sym", "close", "qv", "n_trades", "taker_qv"])
        w.writerows(rows)
    print("perp_flow:", len(rows), "行")


def spot_flow():
    meta = json.load(open(os.path.join(DATA, "daily", "spot_map.json")))
    rows = []
    for p in sorted(meta["spot"]):
        sp = meta["spot"][p]
        m = klines_dir(os.path.join(RAWD, "spot", "monthly", "klines", sp, "1d"))
        dd = klines_dir(os.path.join(RAWD, "spot", "daily", "klines", sp, "1d"))
        for k, v in dd.items():
            m.setdefault(k, v)
        for d in sorted(m):
            if "2019-09-01" <= d <= "2026-10-31" and m[d][1] > 0:
                c, qv, n, tq = m[d]
                rows.append((d, p, "%.10g" % qv, n, "%.10g" % tq))
    with gzip.open(os.path.join(DATA, "daily", "spot_flow.csv.gz"), "wt", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "sym", "spot_qv", "spot_n_trades", "spot_taker_qv"])
        w.writerows(rows)
    print("spot_flow:", len(rows), "行")


if __name__ == "__main__":
    import sys
    want = sys.argv[1:] or ["perp_flow", "spot_flow"]
    for k in want:
        {"perp_flow": perp_flow, "spot_flow": spot_flow}[k]()
