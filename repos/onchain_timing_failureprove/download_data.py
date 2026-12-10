# -*- coding: utf-8 -*-
"""
重新下载数据。用法：  py download_data.py

来源：Coin Metrics 社区数据（Community Data），它公开的数据仓库 https://github.com/coinmetrics/data 里的 csv/btc.csv。
许可：CC BY-NC 4.0（署名、非商业使用），见 data/README.md。
只留用得到的 10 列，写出 data/coinmetrics_btc.csv。

注意：那个数据仓库的最后一次更新是 2026-05-24。重新下载得到的仍然是到 2026-05-23 为止的数据，和仓库里带的这一份相同。
"""
import csv
import io
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data")
URL = "https://raw.githubusercontent.com/coinmetrics/data/master/csv/btc.csv"
COLS = ["PriceUSD", "CapMVRVCur", "SplyExNtv", "FlowInExNtv", "FlowOutExNtv", "AdrActCnt", "TxCnt", "HashRate", "IssTotUSD", "SplyCur"]

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    raw = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read()
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
    n = 0
    with open(os.path.join(OUT, "coinmetrics_btc.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time"] + COLS)
        for r in rows:
            if r.get("PriceUSD") or r.get("AdrActCnt"):
                w.writerow([r["time"]] + [r.get(c, "") for c in COLS])
                n += 1
    print("data/coinmetrics_btc.csv：%d 行，%s 到 %s" % (n, rows[0]["time"], rows[-1]["time"]))
