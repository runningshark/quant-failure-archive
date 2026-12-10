# -*- coding: utf-8 -*-
"""
重新下载 Coin Metrics 的 BTC 价格（第十八轮的 M4、CNY 用）。用法：  py download_cm.py
（这个文件和第十六轮仓库里的 download_data.py 相同，只改了说明。）

来源：Coin Metrics 社区数据（Community Data），它公开的数据仓库 https://github.com/coinmetrics/data 里的 csv/btc.csv。
许可：CC BY-NC 4.0（署名、非商业使用），见 data/README.md。
只留价格（PriceUSD）这一列和有价格的日子（2010-07-18 起），写出 data/coinmetrics_btc_price.csv。

注意：那个数据仓库的最后一次更新是 2026-05-24。重新下载得到的仍然是到 2026-05-23 为止的数据（最后一行 2026-05-24 的价格是空的），和仓库里带的这一份相同。
"""
import csv
import io
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data")
URL = "https://raw.githubusercontent.com/coinmetrics/data/master/csv/btc.csv"

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    raw = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read()
    rows = [r for r in csv.DictReader(io.StringIO(raw.decode("utf-8"))) if r.get("PriceUSD")]
    with open(os.path.join(OUT, "coinmetrics_btc_price.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["time", "PriceUSD"])
        for r in rows:
            w.writerow([r["time"][:10], "%.10g" % float(r["PriceUSD"])])
    print("data/coinmetrics_btc_price.csv：%d 行，%s 到 %s" % (len(rows), rows[0]["time"][:10], rows[-1]["time"][:10]))
