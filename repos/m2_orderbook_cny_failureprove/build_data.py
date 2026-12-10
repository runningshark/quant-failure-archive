# -*- coding: utf-8 -*-
"""
把下载的原始文件合成第十八轮用的三个数据文件（data/ 下面）。用法：  py build_data.py [funding_events btc_spot m2]
  data/funding_events.csv.gz   48 个合约每次资金费结算：sym、calc_time（毫秒）、interval_h（结算间隔，小时）、rate
                               （Binance Vision 的月度 fundingRate 文件，download_daily.py 下载到 data/raw_daily/）
  data/btc_spot_daily.csv      BTCUSDT 现货的日收盘价（Binance Vision 的月度日 K 线，download_more.py 下载）
  data/m2_monthly.csv          M2（季节调整，月度，十亿美元；H.6 的序列 M2.M），只取状态为 A 的观测（download_more.py 下载）
订单簿的 data/bookdepth_daily.csv 由 download_bookdepth.py 合成；1 小时 K 线 data/h1/ 由 download_h1.py 合成；
data/daily/perp_close.csv.gz、data/funding_daily.csv 由 download_daily.py 合成；data/coinmetrics_btc_price.csv 由 download_cm.py 合成；
data/cny_dates.csv（春节日期）是写死的。
"""
import csv
import datetime
import gzip
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
RAW = os.path.join(DATA, "raw")
RAWD = os.path.join(DATA, "raw_daily")


def zrows(path):
    z = zipfile.ZipFile(path)
    for line in z.read(z.namelist()[0]).decode().splitlines():
        p = line.strip().split(",")
        if p and p[0].strip().isdigit():
            yield p


def funding_events():
    d = os.path.join(RAWD, "futures", "um", "monthly", "fundingRate")
    out = []
    for sym in sorted(os.listdir(d)):
        for fn in sorted(os.listdir(os.path.join(d, sym))):
            if not fn.endswith(".zip"):
                continue
            for p in zrows(os.path.join(d, sym, fn)):
                t = int(p[0])
                t = t // 1000 if t > 10 ** 14 else t
                out.append((sym, t, p[1], p[2]) if len(p) == 3 else (sym, t, "", p[-1]))
    out.sort()
    with gzip.open(os.path.join(DATA, "funding_events.csv.gz"), "wt", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["sym", "calc_time", "interval_h", "rate"])
        w.writerows(out)
    print("funding_events:", len(out), "行")


def btc_spot():
    d = os.path.join(RAW, "vision", "spot", "monthly", "klines", "BTCUSDT", "1d")
    m = {}
    for fn in sorted(os.listdir(d)):
        for p in zrows(os.path.join(d, fn)):
            t = int(p[0])
            t = t // 1000 if t > 10 ** 14 else t
            day = datetime.datetime.fromtimestamp(t / 1000.0, datetime.timezone.utc).date().isoformat()
            m.setdefault(day, (p[4], float(p[7])))
    ds = [x for x in sorted(m) if x <= "2026-10-31" and m[x][1] > 0]
    with open(os.path.join(DATA, "btc_spot_daily.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "close"])
        for x in ds:
            w.writerow([x, "%.10g" % float(m[x][0])])
    print("btc_spot_daily:", ds[0], ds[-1], len(ds), "天")


def m2():
    s = zipfile.ZipFile(os.path.join(RAW, "fed", "H6.zip")).read("H6_data.xml").decode("utf-8")
    i = s.index('SERIES_NAME="M2.M"')
    j = s.index("</kf:Series>", i)
    rows = []
    for o in re.findall(r"<frb:Obs ([^>]*)/>", s[i:j]):
        d = dict(re.findall(r'(\w+)="([^"]*)"', o))
        if d.get("OBS_STATUS") == "A":
            rows.append((d["TIME_PERIOD"], d["OBS_VALUE"]))
    with open(os.path.join(DATA, "m2_monthly.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["month_end", "m2"])
        w.writerows(rows)
    print("m2_monthly:", rows[0][0], rows[-1][0], len(rows), "个月")


if __name__ == "__main__":
    for k in sys.argv[1:] or ["funding_events", "btc_spot", "m2"]:
        {"funding_events": funding_events, "btc_spot": btc_spot, "m2": m2}[k]()
