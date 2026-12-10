# -*- coding: utf-8 -*-
"""
第七轮用的行情：BTCUSDT、ETHUSDT 永续合约的 1 小时 K 线（开高低收、成交额）和资金费率，来自币安合约的公开接口。
用法：  py download_data.py
写出 data/h1_BTCUSDT.csv.gz、data/funding_BTCUSDT.csv（ETHUSDT 同理）。时间都是 UTC，K 线的时间是这一小时开始的时刻。
"""
import csv
import datetime as dt
import gzip
import json
import os
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data")
FAPI = "https://fapi.binance.com"
START, END = "2019-09-01", "2026-11-25"          # 含 END 当天的 24 根小时线


def ms(d):
    return int(dt.datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp() * 1000)


def iso(x):
    return dt.datetime.fromtimestamp(int(x) / 1000.0, dt.timezone.utc).strftime("%Y-%m-%d %H:%M")


def get(url, tries=5):
    last = None
    for k in range(tries):
        try:
            return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read())
        except Exception as e:          # noqa: BLE001
            last = e
            time.sleep(2.0 * (k + 1))
    raise RuntimeError("%s: %s" % (url[-60:], last))


def klines(s):
    rows, t, stop = {}, ms(START), ms(END) + 86400000
    while t < stop:
        r = get(FAPI + "/fapi/v1/klines?symbol=%s&interval=1h&startTime=%d&limit=1500" % (s, t))
        if not r:
            break
        for k in r:
            if int(k[0]) < stop:
                rows[int(k[0])] = (k[1], k[2], k[3], k[4], k[7])
        t = int(r[-1][0]) + 3600000
        time.sleep(0.4)
    with gzip.open(os.path.join(OUT, "h1_%s.csv.gz" % s), "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time", "open", "high", "low", "close", "qvol"])
        for k in sorted(rows):
            w.writerow([iso(k)] + list(rows[k]))
    return len(rows), iso(min(rows)), iso(max(rows))


def funding(s):
    rows, t, stop = {}, ms(START), ms(END) + 86400000
    while t < stop:
        r = get(FAPI + "/fapi/v1/fundingRate?symbol=%s&startTime=%d&limit=1000" % (s, t))
        if not r:
            break
        for x in r:
            if int(x["fundingTime"]) < stop:
                rows[int(x["fundingTime"])] = x["fundingRate"]
        if len(r) < 1000:
            break
        t = int(r[-1]["fundingTime"]) + 1
        time.sleep(0.7)
    with open(os.path.join(OUT, "funding_%s.csv" % s), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time", "rate"])
        for k in sorted(rows):
            w.writerow([iso(k), rows[k]])
    return len(rows)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for s in ("BTCUSDT", "ETHUSDT"):
        print(s, "小时线", klines(s), "资金费", funding(s), flush=True)
