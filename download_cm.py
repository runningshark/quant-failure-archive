# -*- coding: utf-8 -*-
"""
重新下载 Coin Metrics 的 BTC、ETH 每日价格。用法：  py download_cm.py

来源：Coin Metrics 社区数据（Community Data），它公开的数据仓库 https://github.com/coinmetrics/data 里的 csv/btc.csv、csv/eth.csv。
许可：CC BY-NC 4.0（署名、非商业使用），见 data/README.md。原始文件放在 data/raw/coinmetrics/（不进仓库）。
- data/coinmetrics_btc_price.csv：有价格的日子（2010-07-18 起），价格按 10 位有效数字写（和第十六、十八、十九轮仓库里的相同）。
- data/coinmetrics_eth_price.csv：有价格的日子（2015-08-08 起），价格原样照抄（和第十九轮的 cm_fees.csv 里的 eth_price 相同）。

注意：那个数据仓库的最后一次更新是 2026-05-24。重新下载得到的仍然是到 2026-05-23 为止的数据，和仓库里带的这一份相同。
"""
import csv
import io
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "data")
RAW = os.path.join(OUT, "raw", "coinmetrics")
URL = "https://raw.githubusercontent.com/coinmetrics/data/master/csv/%s.csv"


def fetch(a):
    p = os.path.join(RAW, a + ".csv")
    if not os.path.exists(p) or "--download" in sys.argv:
        os.makedirs(RAW, exist_ok=True)
        b = urllib.request.urlopen(urllib.request.Request(URL % a, headers={"User-Agent": "Mozilla/5.0"}), timeout=300).read()
        with open(p + ".part", "wb") as f:
            f.write(b)
        os.replace(p + ".part", p)
    return [r for r in csv.DictReader(io.StringIO(open(p, encoding="utf-8").read())) if r.get("PriceUSD")]


if __name__ == "__main__":
    b = fetch("btc")
    with open(os.path.join(OUT, "coinmetrics_btc_price.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["time", "PriceUSD"])
        for r in b:
            w.writerow([r["time"][:10], "%.10g" % float(r["PriceUSD"])])
    e = fetch("eth")
    with open(os.path.join(OUT, "coinmetrics_eth_price.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "PriceUSD"])
        for r in e:
            w.writerow([r["time"][:10], r["PriceUSD"]])
    print("data/coinmetrics_btc_price.csv：%d 行，%s 到 %s；data/coinmetrics_eth_price.csv：%d 行，%s 到 %s" % (
        len(b), b[0]["time"][:10], b[-1]["time"][:10], len(e), e[0]["time"][:10], e[-1]["time"][:10]))
