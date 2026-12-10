# -*- coding: utf-8 -*-
"""
从 Coin Metrics 社区数据（github.com/coinmetrics/data，CC BY-NC 4.0）下载 USDT 的流通量，给 E1 用。用法：  py download_coinmetrics.py
只留 time 和 SplyCur（各条链合计的流通量）两列，写出 data/coinmetrics_stable.csv（列名 usdt_SplyCur，和第九轮的文件同一列）。
这个数据仓库 2026-05-24 之后没有再更新，所以数据到 2026-05-23。
"""
import csv
import io
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "https://raw.githubusercontent.com/coinmetrics/data/master/csv/usdt.csv"

if __name__ == "__main__":
    b = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read()
    rows = [r for r in csv.DictReader(io.StringIO(b.decode("utf-8"))) if r.get("SplyCur")]
    with open(os.path.join(HERE, "data", "coinmetrics_stable.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["time", "usdt_SplyCur"])
        for r in rows:
            w.writerow([r["time"], r["SplyCur"]])
    print("coinmetrics_stable.csv", len(rows), "行，", rows[0]["time"], "到", rows[-1]["time"])
