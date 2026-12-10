# -*- coding: utf-8 -*-
"""
重新下载第十八轮另外用到的两份数据。用法：  py download_more.py      然后  py build_data.py
  1. BTCUSDT 现货的日 K 线（OB1 用）：Binance Vision 的月度文件，2017-08 到 2026-10
     https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-<年-月>.zip
     （Binance Vision Dataset Terms，数据按 CC BY-NC-SA 4.0 提供），放在 data/raw/vision/spot/monthly/klines/BTCUSDT/1d/。
  2. 美联储理事会 H.6（货币供应量）的数据下载包（M4 用）：
     https://www.federalreserve.gov/datadownload/Output.aspx?rel=H6&filetype=zip
     （公有领域，注明来源：Board of Governors of the Federal Reserve System），放在 data/raw/fed/H6.zip。
     H.6 的历史数据会修订，以后下载的数字可能和归档时的不完全一样（归档时用的是 2026-11-28 下载的那一份）。
原始文件都不进仓库。可以中断后重跑，下好的会跳过。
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
            b = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
            time.sleep(0.3)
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


def months(a, b):
    y, m = int(a[:4]), int(a[5:])
    out = []
    while (y, m) <= (int(b[:4]), int(b[5:])):
        out.append("%04d-%02d" % (y, m))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


if __name__ == "__main__":
    n = 0
    for mo in months("2017-08", "2026-10"):
        k = "data/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-%s.zip" % mo
        p = os.path.join(RAW, "vision", *k.split("/")[1:])
        if not os.path.exists(p):
            save(p, get("https://data.binance.vision/" + k))
            n += 1
    print("BTC 现货日线：新下载", n, "个月度文件")
    p = os.path.join(RAW, "fed", "H6.zip")
    if not os.path.exists(p):
        save(p, get("https://www.federalreserve.gov/datadownload/Output.aspx?rel=H6&filetype=zip"))
    print("H.6：", os.path.getsize(p), "字节")
