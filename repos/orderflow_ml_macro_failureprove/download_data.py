# -*- coding: utf-8 -*-
"""
第十五轮要用、第十四轮没有的数据。用法：  py download_data.py        全部（可以中断后重跑，下好的会跳过）
                                      py download_data.py fng    只下载恐惧贪婪指数（复现 S1 用；仓库里不放这份数据）
下载完用  py build_data.py  合成 data/ 下的文件（只合成恐惧贪婪指数：py build_data.py fng）。

  1. Binance Vision（CC BY-NC-SA 4.0）
     - BTC 现货日线 2017-08 到 2026-10：data/spot/monthly/klines/BTCUSDT/1d/
     - BTC 现货 1 小时 K 线 2017-08 到 2026-10：data/spot/monthly/klines/BTCUSDT/1h/（M3 用）
     - BTC 期权隐含波动率指数 BVOL：data/option/daily/BVOLIndex/BTCBVOLUSDT/（2023-06-20 起，每天一个文件）
     48 个合约和现货的日线（含主动买入量、成交笔数）和资金费，用 download_daily.py 下载（和第十四轮的仓库相同），放在 data/raw_daily/。
  2. 美国财政部：每日实际收益率曲线（10 年期、5 年期），home.treasury.gov，公有领域。
  3. 美联储理事会：H.10 汇率数据（含名义广义美元指数 JRXWTFB_N.B），federalreserve.gov，公有领域；
     FOMC 会议日期（federalreserve.gov/monetarypolicy/fomccalendars.htm 和 fomchistorical<年>.htm）。
  4. alternative.me 的加密货币恐惧贪婪指数（官方接口 api.alternative.me/fng/）。条款要求署名；没有说可以转载，所以只放下载脚本，不放数据。
  5. Coin Metrics 社区数据（CC BY-NC 4.0）：github.com/coinmetrics/data 每个币的 CapMrktCurUSD（单独的脚本 download_coinmetrics.py）。
原始文件放在 data/raw/（不进仓库）。
"""
import io
import os
import re
import threading
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "data", "raw")
UA = {"User-Agent": "Mozilla/5.0"}
_lock = threading.Lock()
_next = [0.0]


def polite(gap):
    with _lock:
        now = time.time()
        wait = _next[0] - now
        _next[0] = max(now, _next[0]) + gap
    if wait > 0:
        time.sleep(wait)


def get(url, gap=0.25, tries=5):
    err = None
    for k in range(tries):
        polite(gap)
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            err = e
        except Exception as e:
            err = e
        time.sleep(1 + 2 * k)
    raise err


def save(path, b):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".part", "wb") as f:
        f.write(b)
    os.replace(path + ".part", path)


def months(a, b):
    y, m = map(int, a.split("-"))
    y2, m2 = map(int, b.split("-"))
    while (y, m) <= (y2, m2):
        yield "%04d-%02d" % (y, m)
        m += 1
        if m == 13:
            y, m = y + 1, 1


def days(a, b):
    import datetime
    d, e = datetime.date.fromisoformat(a), datetime.date.fromisoformat(b)
    while d <= e:
        yield d.isoformat()
        d += datetime.timedelta(days=1)


def vision(keys, label):
    def one(k):
        p = os.path.join(RAW, "vision", *k.split("/")[1:])
        if os.path.exists(p) or os.path.exists(p + ".404"):
            return "skip"
        b = get("https://data.binance.vision/" + k)
        if b is None:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p + ".404", "w").close()
            return "404"
        zipfile.ZipFile(io.BytesIO(b)).testzip()
        save(p, b)
        return "new"
    out = {}
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(one, keys):
            out[r] = out.get(r, 0) + 1
    print("%s：%s" % (label, out), flush=True)


def fng():
    q = os.path.join(RAW, "alternative_me", "fng.json")
    if not os.path.exists(q):
        save(q, get("https://api.alternative.me/fng/?limit=0&format=json", gap=1.0))
    print("恐惧贪婪指数（alternative.me，使用时请注明来源）", flush=True)


def main():
    import sys
    if sys.argv[1:] == ["fng"]:
        fng()
        return
    vision(["data/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-%s.zip" % m for m in months("2017-08", "2026-10")], "BTC 现货日线")
    vision(["data/spot/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-%s.zip" % m for m in months("2017-08", "2026-10")], "BTC 现货 1 小时")
    vision(["data/option/daily/BVOLIndex/BTCBVOLUSDT/BTCBVOLUSDT-BVOLIndex-%s.zip" % d for d in days("2023-06-01", "2026-10-31")], "BVOL")
    for y in range(2017, 2027):
        p = os.path.join(RAW, "treasury", "real_%d.csv" % y)
        if not os.path.exists(p):
            u = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/%d/all"
                 "?type=daily_treasury_real_yield_curve&field_tdr_date_value=%d&page&_format=csv" % (y, y))
            save(p, get(u, gap=1.0))
    print("财政部实际收益率：2017–2026", flush=True)
    p = os.path.join(RAW, "fed", "H10.zip")
    if not os.path.exists(p):
        save(p, get("https://www.federalreserve.gov/datadownload/Output.aspx?rel=H10&filetype=zip", gap=1.0))
    for name, u in [("fomccalendars.htm", "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm")] + \
                   [("fomchistorical%d.htm" % y, "https://www.federalreserve.gov/monetarypolicy/fomchistorical%d.htm" % y) for y in range(2017, 2021)]:
        q = os.path.join(RAW, "fed", name)
        if not os.path.exists(q):
            save(q, get(u, gap=1.0))
    print("美联储：H.10、FOMC 日历", flush=True)
    fng()


if __name__ == "__main__":
    main()
