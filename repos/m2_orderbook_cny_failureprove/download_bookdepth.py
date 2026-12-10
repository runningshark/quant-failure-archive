# -*- coding: utf-8 -*-
"""
从 Binance Vision 下载 BTCUSDT、ETHUSDT 永续合约的订单簿深度快照（bookDepth，每天一个文件），合成每天的合计，写出 data/bookdepth_daily.csv。
用法：  py download_bookdepth.py            （先下载，再合成；可以中断后重跑，下好的会跳过）
        py download_bookdepth.py build      （只合成）

来源：币安官方数据站 Binance Vision（Binance Vision Dataset Terms，数据按 CC BY-NC-SA 4.0 提供）
  https://data.binance.vision/data/futures/um/daily/bookDepth/<合约>/<合约>-bookDepth-<年-月-日>.zip
  每个文件是当天大约每分钟一次的快照：timestamp、percentage（−5 到 −1 是买盘、1 到 5 是卖盘，离中间价 1% 到 5% 以内）、depth（币的数量）、notional（USDT）。
  数据站上从 2023-01-01 开始有。原始 zip 放在 data/raw/bookDepth/<合约>/（不进仓库），一共大约 2,800 个文件、1.3 GB。

合成的规则：每个合约每个 UTC 日一行：快照个数 n_snap，以及每一档（买盘 b1–b5、卖盘 a1–a5）当天所有快照的 notional 之和。
每天的快照时间不完全整齐（大约每 60 秒一次，偶尔缺几分钟），所以只用和，不用快照的具体时刻。
2026-01-14 起，percentage 一列写成 -5.00 这样的小数，按数值读。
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
RAW = os.path.join(HERE, "data", "raw", "bookDepth")
OUT = os.path.join(HERE, "data", "bookdepth_daily.csv")
SYMS = ["BTCUSDT", "ETHUSDT"]
FIRST, LAST = "2023-01-01", "2026-10-31"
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
    prefix = "data/futures/um/daily/bookDepth/%s/" % sym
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


LEVELS = [-1, -2, -3, -4, -5, 1, 2, 3, 4, 5]
NAMES = ["b1", "b2", "b3", "b4", "b5", "a1", "a2", "a3", "a4", "a5"]


def build():
    rows = []
    for s in SYMS:
        d = os.path.join(RAW, s)
        for fn in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if not fn.endswith(".zip"):
                continue
            day = fn[-14:-4]
            z = zipfile.ZipFile(os.path.join(d, fn))
            sums = {k: [] for k in LEVELS}
            stamps = set()
            for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]), encoding="utf-8")):
                if len(r) < 4 or r[0][:10] != day:
                    continue
                try:
                    pv = float(r[1])
                except ValueError:          # 表头
                    continue
                lv = int(round(pv))
                if lv != pv:
                    continue
                if lv in sums:
                    sums[lv].append(float(r[3]))
                    stamps.add(r[0])
            if not stamps:
                continue
            rows.append([day, s, len(stamps)] + ["%.10g" % math.fsum(sums[k]) for k in LEVELS])
    with open(OUT, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "sym", "n_snap"] + NAMES)
        w.writerows(rows)
    print("bookdepth_daily.csv", len(rows), "行", flush=True)


if __name__ == "__main__":
    if sys.argv[1:] != ["build"]:
        download()
    build()
