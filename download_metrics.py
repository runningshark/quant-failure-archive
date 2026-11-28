# -*- coding: utf-8 -*-
"""
从 Binance Vision 下载 BTCUSDT、ETHUSDT 永续合约的交易数据指标（metrics，每天一个文件，每 5 分钟一行），取每天最后一个持仓量，写出 data/oi_daily.csv。
用法：  py download_metrics.py            （先下载，再合成；可以中断后重跑，下好的会跳过）
        py download_metrics.py build      （只合成）

来源：币安官方数据站 Binance Vision（Binance Vision Dataset Terms，数据按 CC BY-NC-SA 4.0 提供）
  https://data.binance.vision/data/futures/um/daily/metrics/<合约>/<合约>-metrics-<年-月-日>.zip
  每个文件是当天每 5 分钟一行：create_time、symbol、sum_open_interest（持仓量，币的个数）、sum_open_interest_value（持仓价值，USDT）、多空比等。
  数据站上从 2020-09-01 开始有。原始 zip 放在 data/raw/metrics/<合约>/（不进仓库）。

合成的规则：每个合约每个 UTC 日一行：当天的行数 n_rows，当天最后一行的时刻 last_time，那一行的 sum_open_interest（oi）和 sum_open_interest_value（oi_value）。
"""
import csv
import io
import math
import os
import re
import sys
import threading
import time
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "data", "raw", "metrics")
OUT = os.path.join(HERE, "data", "oi_daily.csv")
SYMS = ["BTCUSDT", "ETHUSDT"]
FIRST, LAST = "2020-09-01", "2026-10-31"
UA = {"User-Agent": "Mozilla/5.0"}
_lock = threading.Lock()
_next = [0.0]


def polite(gap=0.25):
    with _lock:
        now = time.time()
        w = _next[0] - now
        _next[0] = max(now, _next[0]) + gap
    if w > 0:
        time.sleep(w)


def get(url, tries=5):
    err = None
    for k in range(tries):
        polite()
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
        except Exception as e:      # noqa: BLE001
            err = e
            time.sleep(2 + 3 * k)
    raise err


def listing(sym):
    keys, marker = [], ""
    prefix = "data/futures/um/daily/metrics/%s/" % sym
    while True:
        x = get("https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=%s&marker=%s" % (prefix, marker)).decode()
        ks = re.findall(r"<Key>([^<]+)</Key>", x)
        keys += [k for k in ks if k.endswith(".zip")]
        if "<IsTruncated>true</IsTruncated>" not in x or not ks:
            break
        marker = ks[-1]
    return sorted(keys)


def day_of(key):
    return re.search(r"(\d{4}-\d{2}-\d{2})\.zip$", key).group(1)


def download():
    jobs = []
    for s in SYMS:
        ks = [k for k in listing(s) if FIRST <= day_of(k) <= LAST]
        print(s, "数据站上有", len(ks), "个文件", flush=True)
        for k in ks:
            p = os.path.join(RAW, s, os.path.basename(k))
            if not os.path.exists(p):
                jobs.append((k, p))
    print("要下载", len(jobs), "个", flush=True)
    done = [0]

    def job(kp):
        k, p = kp
        b = get("https://data.binance.vision/" + k)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + ".part", "wb") as f:
            f.write(b)
        os.replace(p + ".part", p)
        with _lock:
            done[0] += 1
            if done[0] % 200 == 0:
                print("  下好", done[0], flush=True)

    with ThreadPoolExecutor(4) as ex:
        list(ex.map(job, jobs))


def build():
    rows = []
    for s in SYMS:
        d = os.path.join(RAW, s)
        for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if not fn.endswith(".zip"):
                continue
            day = fn[-14:-4]
            z = zipfile.ZipFile(os.path.join(d, fn))
            last, n = None, 0
            for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8")):
                if len(r) < 4 or r[0][:10] != day:
                    continue
                try:
                    oi, ov = float(r[2]), float(r[3])
                except ValueError:
                    continue
                n += 1
                if last is None or r[0] >= last[0]:
                    last = (r[0], oi, ov)
            if last is None:
                continue
            rows.append([day, s, n, last[0], "%.10g" % last[1], "%.10g" % last[2]])
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "sym", "n_rows", "last_time", "oi", "oi_value"])
        w.writerows(rows)
    print("oi_daily.csv", len(rows), "行", flush=True)


if __name__ == "__main__":
    if sys.argv[1:] != ["build"]:
        download()
    build()
