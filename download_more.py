# -*- coding: utf-8 -*-
"""
重新下载第十九轮另外用到的数据。用法：  py download_more.py      然后  py build_data.py
  1. 美联储理事会 H.4.1（美联储资产负债表）的数据下载包（NL1 用）：
     https://www.federalreserve.gov/datadownload/Output.aspx?rel=H41&filetype=zip
     （公有领域，注明来源：Board of Governors of the Federal Reserve System），放在 data/raw/fed/H41.zip（约 9 MB）。
  2. Coin Metrics 社区数据（github.com/coinmetrics/data，CC BY-NC 4.0）的 csv/btc.csv、eth.csv、usdt.csv、usdc.csv，
     放在 data/raw/coinmetrics/。这个数据仓库 2026-05-24 之后没有再更新，所以数据到 2026-05-23。
UD1 还要用第十五轮的全部资产市值合计（data/raw/coinmetrics/dominance_daily.csv），它由第十五轮仓库
orderflow_ml_macro_failureprove 的 download_coinmetrics.py 和 build_data.py dominance 合成（136 个资产，下载慢），这里不重新下载；
复现 UD1 用仓库里带的 data/usdt_dominance.csv 就行。
原始文件都不进仓库。
"""
import os
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "data", "raw")
UA = {"User-Agent": "Mozilla/5.0"}


def get(url, tries=5):
    err = None
    for k in range(tries):
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300).read()
            time.sleep(0.5)
            return b
        except Exception as e:      # noqa: BLE001
            err = e
            time.sleep(2 + 3 * k)
    raise err


def save(path, b):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".part", "wb") as f:
        f.write(b)
    os.replace(path + ".part", path)


if __name__ == "__main__":
    save(os.path.join(RAW, "fed", "H41.zip"), get("https://www.federalreserve.gov/datadownload/Output.aspx?rel=H41&filetype=zip"))
    for a in ("btc", "eth", "usdt", "usdc"):
        save(os.path.join(RAW, "coinmetrics", a + ".csv"), get("https://raw.githubusercontent.com/coinmetrics/data/master/csv/%s.csv" % a))
    print("下载好了：data/raw/fed/H41.zip、data/raw/coinmetrics/btc.csv、eth.csv、usdt.csv、usdc.csv")
