# -*- coding: utf-8 -*-
"""
第六轮用的行情：事件涉及的永续合约（含已下架的）的日线收盘价、成交额和资金费率。
来自币安合约的公开接口；接口里已经查不到的合约（下架已久），日线改用官方归档 data.binance.vision 的月文件。
可以中断后接着跑。用法：
    py download_data.py px [秒数]     # 每个合约一个文件
    py download_data.py build         # 拼成 data/ 下的 ev_close / ev_qvol / ev_funding / ev_meta
要下载哪些合约由 data/needed_perps.txt 决定（py events.py needed 生成）。
原始文件放在环境变量 RAW6_DIR 指的目录里（默认是脚本旁边的 raw_px/）。
"""
import csv
import datetime as dt
import io
import json
import os
import re
import sys
import threading
import time
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.environ.get("RAW6_DIR") or os.path.join(HERE, "raw_px")
OUT = os.path.join(HERE, "data")
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix="
BASE = "https://data.binance.vision/"
FAPI = "https://fapi.binance.com"
UA = {"User-Agent": "Mozilla/5.0"}
START = "2019-09-01"
END = "2026-11-25"                 # 和前几轮相同的数据截止日
_lock, _last = threading.Lock(), [0.0]


def ms(d):
    return int(dt.datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp() * 1000)


def day(x):
    x = float(x)
    if x > 1e14:                     # 有的归档文件用微秒
        x /= 1000.0
    return dt.datetime.fromtimestamp(x / 1000.0, dt.timezone.utc).strftime("%Y-%m-%d")


def get(url, tries=5, timeout=30):
    """返回 (状态码, 内容)。404 和 400 不重试；被限速（429 / 418）等一会儿再试。"""
    last = None
    url = urllib.parse.quote(url, safe=":/?&=%")
    for k in range(tries):
        try:
            return 200, urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()
        except urllib.error.HTTPError as e:
            if e.code in (400, 404):
                return e.code, e.read()
            if e.code in (418, 429):
                time.sleep(20)
            last = e
        except Exception as e:          # noqa: BLE001
            last = e
        time.sleep(0.8 * (k + 1))
    raise RuntimeError("%s: %s" % (url[-70:], last))


def throttle(gap=0.62):
    """资金费率接口限制 500 次 / 5 分钟，所有线程合起来隔开一点。"""
    with _lock:
        w = _last[0] + gap - time.time()
        if w > 0:
            time.sleep(w)
        _last[0] = time.time()


def klines_api(s):
    rows, t = {}, ms(START)
    while True:
        code, b = get(FAPI + "/fapi/v1/klines?symbol=%s&interval=1d&startTime=%d&limit=1500" % (s, t))
        if code != 200:
            return None
        r = json.loads(b)
        for k in r:
            rows[day(k[0])] = (float(k[4]), float(k[7]))
        if len(r) < 1500:
            return rows
        t = int(r[-1][0]) + 86400000


def klines_archive(s):
    code, b = get(S3 + urllib.parse.quote("data/futures/um/monthly/klines/%s/1d/" % s))
    rows = {}
    for key in re.findall(r"<Key>([^<]+\.zip)</Key>", b.decode() if code == 200 else ""):
        code, z = get(BASE + key)
        if code != 200:
            continue
        zf = zipfile.ZipFile(io.BytesIO(z))
        for r in csv.reader(io.StringIO(zf.read(zf.namelist()[0]).decode())):
            if r and r[0][:1].isdigit():
                rows[day(r[0])] = (float(r[4]), float(r[7]))
    return rows


def funding_api(s, first, last):
    f, t = {}, ms(first)
    while True:
        throttle()
        code, b = get(FAPI + "/fapi/v1/fundingRate?symbol=%s&startTime=%d&limit=1000" % (s, t))
        r = json.loads(b) if code == 200 else []
        for x in r:
            d = day(x["fundingTime"])
            f[d] = f.get(d, 0.0) + float(x["fundingRate"])
        if len(r) < 1000 or day(r[-1]["fundingTime"]) > last:
            return f
        t = int(r[-1]["fundingTime"]) + 1


def one(s):
    src = "api"
    rows = klines_api(s)
    if not rows:
        src, rows = "archive", klines_archive(s)
    rows = {d: v for d, v in rows.items() if d <= END}
    ds = sorted(rows)
    while ds and rows[ds[-1]][1] <= 0:          # 下架以后接口还会给出没有成交的日线，去掉
        ds.pop()
    f = funding_api(s, ds[0], ds[-1]) if ds else {}
    fn = os.path.join(RAW, "px", s + ".csv")
    with open(fn + ".part", "w") as o:
        o.write("# %s\n" % src)
        for d in ds:
            o.write("%s,%.10g,%.10g,%s\n" % (d, rows[d][0], rows[d][1], ("%.10f" % f[d]) if d in f else ""))
    os.replace(fn + ".part", fn)


def needed():
    return [x for x in open(os.path.join(OUT, "needed_perps.txt"), encoding="utf-8").read().split() if x]


def step_px(budget):
    os.makedirs(os.path.join(RAW, "px"), exist_ok=True)
    todo = [s for s in needed() if not os.path.exists(os.path.join(RAW, "px", s + ".csv"))]
    t0, done, bad, i = time.time(), 0, 0, 0
    with ThreadPoolExecutor(4) as p:
        while i < len(todo) and time.time() - t0 < budget:
            chunk = todo[i:i + 4]
            i += len(chunk)
            for fu in as_completed([p.submit(one, s) for s in chunk]):
                try:
                    fu.result()
                    done += 1
                except Exception as e:      # noqa: BLE001
                    bad += 1
                    print("  失败:", str(e)[:110])
    print("行情：这次 %d 个，失败 %d 个，还剩 %d 个（共 %d 个），用时 %.0f 秒" % (done, bad, len(todo) - i, len(needed()), time.time() - t0))


def step_build():
    import pandas as pd
    close, qv, fund, meta = {}, {}, {}, []
    for s in needed():
        fn = os.path.join(RAW, "px", s + ".csv")
        if not os.path.exists(fn):
            print("  缺", s)
            continue
        lines = open(fn).read().split("\n")
        rows = [x.split(",") for x in lines[1:] if x]
        if not rows:
            continue
        close[s] = pd.Series({r[0]: float(r[1]) for r in rows})
        qv[s] = pd.Series({r[0]: float(r[2]) for r in rows})
        fund[s] = pd.Series({r[0]: float(r[3]) for r in rows if r[3] != ""}, dtype=float)
        meta.append(dict(symbol=s, first=rows[0][0], last=rows[-1][0], days=len(rows), source=lines[0][2:]))
    for name, obj in (("ev_close", close), ("ev_qvol", qv), ("ev_funding", fund)):
        df = pd.DataFrame(obj).sort_index()
        df.index.name = "date"
        df.to_csv(os.path.join(OUT, name + ".csv.gz"), compression="gzip", float_format="%.10g")
        print(name, df.shape)
    pd.DataFrame(meta).to_csv(os.path.join(OUT, "ev_meta.csv"), index=False)


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    budget = float(sys.argv[2]) if len(sys.argv) > 2 else 120
    {"px": lambda: step_px(budget), "build": step_build}[step]()
