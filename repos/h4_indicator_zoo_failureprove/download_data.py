# -*- coding: utf-8 -*-
"""
从 Binance Vision 下载第 122 条用的 1 小时 K 线（BTCUSDT 现货），合成 4 小时 K 线。
用法：  py download_data.py         下载到 data/raw_1h/（不进仓库），再合成 data/btcusdt_4h.csv
        py download_data.py --offline   不下载，只用 data/raw_1h/ 里已有的文件合成
来源：https://data.binance.vision/data/spot/monthly/klines/<现货>/1h/<现货>-1h-<年-月>.zip，2017-08 到 2026-10；
月度文件里整天缺的日子，用 .../daily/klines/<现货>/1h/<现货>-1h-<年-月-日>.zip 补（数据站上有的话）。
许可：Binance Vision Dataset Terms，数据按 CC BY-NC-SA 4.0 提供。
4 小时 K 线：UTC 0、4、8、12、16、20 点开盘；开 = 第一根的开，高 = 最高，低 = 最低，收 = 最后一根的收，成交额相加；
成交额为 0 的 1 小时 K 线当作没有数据；4 个小时都没有数据的那一根记空。最后一列 hours 是这一根由几根 1 小时 K 线合成。
"""
import datetime
import gzip
import io
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
RAW = os.path.join(DATA, "raw_1h")
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
WEB = "https://data.binance.vision/"
UA = {"User-Agent": "Mozilla/5.0"}
M0, M1 = "2017-08", "2026-10"
D0, D1 = "2017-08-01", "2026-10-31"
OFFLINE = "--offline" in sys.argv
SYMS = ["BTCUSDT"]
_lock = threading.Lock()
_next = [0.0]


def polite():
    """两个请求的开始时间至少隔 0.25 秒（每秒不超过 4 个）。"""
    with _lock:
        now = time.time()
        wait = _next[0] - now
        _next[0] = max(now, _next[0]) + 0.25
    if wait > 0:
        time.sleep(wait)


def get(url, tries=5):
    err = None
    for k in range(tries):
        polite()
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            err = e
        except Exception as e:
            err = e
        time.sleep(1 + 2 * k)
    raise err


def listing(prefix):
    """数据站上这个目录里的 zip 文件名（--offline 时是 data/raw_daily/ 里已有的）。"""
    if OFFLINE:
        d = local(prefix + "x")[:-1]
        return sorted(prefix + f for f in os.listdir(d) if f.endswith(".zip")) if os.path.isdir(d) else []
    keys, marker = [], ""
    while True:
        x = get(S3 + "?delimiter=/&prefix=" + urllib.parse.quote(prefix) + ("&marker=" + urllib.parse.quote(marker) if marker else "")).decode()
        keys += re.findall(r"<Key>([^<]+\.zip)</Key>", x)
        nm = re.search(r"<NextMarker>([^<]+)</NextMarker>", x)
        if "<IsTruncated>true</IsTruncated>" not in x:
            break
        marker = nm.group(1) if nm else keys[-1]
    return keys


def month_of(key):
    m = re.search(r"-(\d{4}-\d{2})\.zip$", key)
    return m.group(1) if m else None


def local(key):
    return os.path.join(RAW, *key.split("/")[1:])


def fetch(key):
    fn = local(key)
    if os.path.exists(fn):
        return "skip"
    b = get(WEB + key)
    if b is None:
        return "404"
    zipfile.ZipFile(io.BytesIO(b)).testzip()
    os.makedirs(os.path.dirname(fn), exist_ok=True)
    with open(fn + ".part", "wb") as f:
        f.write(b)
    os.replace(fn + ".part", fn)
    return "new"


def fetch_all(keys, label):
    keys = sorted(set(keys))
    if OFFLINE:
        print("%s：%d 个（--offline，不下载；本地有 %d 个）" % (label, len(keys), sum(os.path.exists(local(k)) for k in keys)), flush=True)
        return
    done = {"new": 0, "skip": 0, "404": 0}
    t0 = time.time()

    def job(k):
        r = fetch(k)
        with _lock:
            done[r] += 1
            n = sum(done.values())
            if n % 500 == 0:
                print("   %d / %d（%.0f 秒）" % (n, len(keys), time.time() - t0), flush=True)

    with ThreadPoolExecutor(4) as ex:
        list(ex.map(job, keys))
    print("%s：%d 个文件，新下载 %d 个，跳过 %d 个，不存在 %d 个" % (label, len(keys), done["new"], done["skip"], done["404"]), flush=True)


def rows(key):
    if not os.path.exists(local(key)):
        return
    z = zipfile.ZipFile(local(key))
    for line in z.read(z.namelist()[0]).decode().splitlines():
        p = line.strip().split(",")
        if p and p[0].strip().isdigit():
            yield p


def iso_day(ms):
    return datetime.datetime.fromtimestamp(ms / 1000.0, datetime.timezone.utc).date().isoformat()


def calendar(a, b):
    a, b = datetime.date.fromisoformat(a), datetime.date.fromisoformat(b)
    out = []
    while a <= b:
        out.append(a.isoformat())
        a += datetime.timedelta(days=1)
    return out


def klines(keys):
    """每天的 (收盘价, 成交额)。开盘时间是微秒的（现货 2025 年起）先换成毫秒。"""
    out = {}
    for k in keys:
        for p in rows(k):
            t = int(p[0])
            if t > 10 ** 14:
                t //= 1000
            out[iso_day(t)] = (p[4], float(p[7]))
    return out


def gaps(have):
    """月度文件中间缺的日子（连续缺 31 天以内的；更长的是停牌或下架，不补）。"""
    if not have:
        return []
    ds = sorted(have)
    cal = calendar(ds[0], ds[-1])
    miss, run = [], []
    for d in cal:
        if d in have:
            if 0 < len(run) <= 31:
                miss += run
            run = []
        else:
            run.append(d)
    return miss


def hours(keys):
    """每个小时的 K 线（开盘时间，毫秒 → 那一行），开盘时间是微秒的先换成毫秒。"""
    out = {}
    for k in keys:
        for p in rows(k):
            t = int(p[0])
            if t > 10 ** 14:
                t //= 1000
            out[t] = p
    return out


def build_4h(sym, H):
    bars = {}
    for t in sorted(H):
        p = H[t]
        if float(p[7]) == 0.0:
            continue
        b = t - t % (4 * 3600 * 1000)
        o, h, l, c, q = float(p[1]), float(p[2]), float(p[3]), float(p[4]), float(p[7])
        if b not in bars:
            bars[b] = [o, h, l, c, q, 1]
        else:
            x = bars[b]
            x[1], x[2], x[3], x[4], x[5] = max(x[1], h), min(x[2], l), c, x[4] + q, x[5] + 1
    ts = sorted(bars)
    first, last = ts[0], max(t for t in ts if iso_day(t) <= D1)
    with open(os.path.join(DATA, "%s_4h.csv" % sym.lower()), "w", newline="") as f:
        f.write("time,open,high,low,close,qvol,hours\n")
        t = first
        while t <= last:
            x = bars.get(t)
            stamp = datetime.datetime.fromtimestamp(t / 1000.0, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")
            f.write(stamp + "," + (",".join("%.10g" % v for v in x[:5]) + ",%d" % x[5] if x else ",,,,,0") + "\n")
            t += 4 * 3600 * 1000
    print("写好 data/%s_4h.csv（%s 到 %s）" % (sym.lower(), iso_day(first), iso_day(last)), flush=True)


def main():
    todo, K = {}, {}
    for s in SYMS:
        todo[s] = [k for k in listing("data/spot/monthly/klines/%s/1h/" % s) if M0 <= month_of(k) <= M1]
    fetch_all([k for v in todo.values() for k in v], "月度文件")
    extra = []
    for s in SYMS:
        K[s] = hours(todo[s])
        have = {iso_day(t) for t in K[s]}
        extra += ["data/spot/daily/klines/%s/1h/%s-1h-%s.zip" % (s, s, d) for d in gaps(have) if D0 <= d <= D1]
    fetch_all(extra, "补缺的日度文件")
    for s in SYMS:
        n0 = len(K[s])
        for k in extra:
            if "/%s/" % s in k:
                for t, p in hours([k]).items():
                    K[s].setdefault(t, p)
        print("%s：1 小时 K 线 %d 根（日度文件补了 %d 根）" % (s, len(K[s]), len(K[s]) - n0), flush=True)
        build_4h(s, K[s])


if __name__ == "__main__":
    main()
