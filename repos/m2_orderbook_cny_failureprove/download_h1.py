# -*- coding: utf-8 -*-
"""
重新下载 1 小时 K 线。用法：  py download_h1.py

来源：币安官方数据站 Binance Vision 的 U 本位永续合约月度文件
（https://data.binance.vision/data/futures/um/monthly/klines/<合约>/1h/<合约>-1h-<年-月>.zip）。
许可：Binance Vision Dataset Terms，数据按 CC BY-NC-SA 4.0 提供，见 data/README.md。

要下载哪些合约、哪些月份写在 data/needed_ranges.txt（每个合约在币池里的季度，加上前一个月和后一个月），一共 930 个文件，
其中 LUNAUSDT 的 2022-06、2022-07 已经下架、不存在。每秒不超过 2 个请求，大约 10 分钟；可以中断后重跑，下好的会跳过。
原始的 zip 放在 data/raw/（不进仓库），最后合成 data/h1/<合约>.csv.gz：t（开盘时间，UTC 毫秒）、o、h、l、c、qv（成交额）。

和第十轮到第十三轮（合集第 54–77 条的仓库 h1_price_action_failureprove、h1_levels_divergence_failureprove、h1_patterns_chan_failureprove、h1_position_mgmt_failureprove）用的是同一份数据；
第十八轮只有 FS1 用到它（这个文件和第十四轮仓库里的 download_data.py 相同，只改了说明），日线和资金费见 download_daily.py。
data/universe.json（每个季度的币池）来自第一轮的数据（合集第 14–24 条的仓库 factor_study_failureprove），这里不重新下载；
data/funding_daily.csv（每天的资金费）由 download_daily.py 合成。
"""
import csv
import gzip
import io
import os
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
RAW = os.path.join(DATA, "raw")
URL = "https://data.binance.vision/data/futures/um/monthly/klines/{s}/1h/{s}-1h-{m}.zip"


def months(a, b):
    y, m = map(int, a.split("-"))
    y2, m2 = map(int, b.split("-"))
    while (y, m) <= (y2, m2):
        yield "%04d-%02d" % (y, m)
        m += 1
        if m == 13:
            y, m = y + 1, 1


def todo_list():
    out = []
    for line in open(os.path.join(DATA, "needed_ranges.txt")):
        if line.strip():
            s, rr = line.strip().split(":")
            for r in rr.split(","):
                a, b = r.split("..")
                out += [(s, m) for m in months(a, b)]
    return out


def zpath(s, m):
    return os.path.join(RAW, s, "%s-1h-%s.zip" % (s, m))


def fetch(s, m):
    try:
        b = urllib.request.urlopen(urllib.request.Request(URL.format(s=s, m=m), headers={"User-Agent": "Mozilla/5.0"}), timeout=30).read()
        zipfile.ZipFile(io.BytesIO(b)).testzip()
        os.makedirs(os.path.dirname(zpath(s, m)), exist_ok=True)
        with open(zpath(s, m) + ".part", "wb") as f:
            f.write(b)
        os.replace(zpath(s, m) + ".part", zpath(s, m))
        return "new"
    except urllib.error.HTTPError as e:
        return "404" if e.code == 404 else "HTTP %d" % e.code
    except Exception as e:
        return type(e).__name__


def download():
    todo = [x for x in todo_list() if not os.path.exists(zpath(*x))]
    lock, state, cnt = threading.Lock(), {"last": 0.0}, {}

    def job(sm):
        with lock:                                   # 两个请求的开始时间至少隔 0.5 秒
            w = 0.5 - (time.time() - state["last"])
            if w > 0:
                time.sleep(w)
            state["last"] = time.time()
        r = fetch(*sm)
        with lock:
            cnt[r] = cnt.get(r, 0) + 1
            if r not in ("new", "404"):
                print(r, *sm)
            n = sum(cnt.values())
            if n % 50 == 0:
                print("  %d / %d" % (n, len(todo)), flush=True)

    with ThreadPoolExecutor(2) as ex:
        list(ex.map(job, todo))
    print("下载：%s" % (cnt or "都已经有了"))


def combine():
    os.makedirs(os.path.join(DATA, "h1"), exist_ok=True)
    for s in sorted(os.listdir(RAW)):
        rows = {}
        for f in sorted(os.listdir(os.path.join(RAW, s))):
            if not f.endswith(".zip"):
                continue
            z = zipfile.ZipFile(os.path.join(RAW, s, f))
            for name in z.namelist():
                for r in csv.reader(io.TextIOWrapper(z.open(name), encoding="utf-8")):
                    if not r or not r[0].strip().lstrip("-").isdigit():
                        continue                     # 表头
                    t = int(r[0])
                    if t > 10 ** 14:
                        t //= 1000                   # 微秒换成毫秒
                    rows[t] = (r[1], r[2], r[3], r[4], r[7])
        with gzip.open(os.path.join(DATA, "h1", s + ".csv.gz"), "wt", newline="") as g:
            w = csv.writer(g)
            w.writerow(["t", "o", "h", "l", "c", "qv"])
            for t in sorted(rows):
                w.writerow([t] + list(rows[t]))
        print(s, len(rows), "根")


if __name__ == "__main__":
    download()
    combine()
    sys.exit(0)
