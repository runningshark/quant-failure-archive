# -*- coding: utf-8 -*-
"""
从 Binance Vision 重新下载第二十一轮用的日线和资金费，再合成 data/ 里的文件。
用法：  py download_data.py             下载到 data/raw_daily/（不进仓库），再合成
        py download_data.py --offline   不下载，只用 data/raw_daily/ 里已有的文件合成

来源：币安官方数据站 Binance Vision（许可见 data/README.md：Binance Vision Dataset Terms，数据按 CC BY-NC-SA 4.0 提供）
  - U 本位永续合约日线  https://data.binance.vision/data/futures/um/monthly/klines/<合约>/1d/<合约>-1d-<年-月>.zip    48 个合约，2019-09 到 2026-10
  - BTCUSDT 现货日线    https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1d/BTCUSDT-1d-<年-月>.zip      2017-08 到 2026-10
  - 资金费              https://data.binance.vision/data/futures/um/monthly/fundingRate/<合约>/<合约>-fundingRate-<年-月>.zip   2019-09 到 2026-10
  月度文件里偶尔缺几天（比如很多合约的 2022-02-26 到 02-28），缺的日子用同一个目录下 daily/ 里的日度文件补
  （.../daily/klines/<合约>/1d/<合约>-1d-<年-月-日>.zip）。
先列出数据站上有哪些文件，再下载（每秒不超过 4 个请求）；可以中断后重跑，下好的会跳过。一共大约 7,000 个文件。

合成：
- build_data.py 写 data/perp_<字段>.csv.gz（48 个合约的 open、high、low、close、qvol）和 data/btc_spot_ohlcv.csv（BTCUSDT 现货）。
- 这里写 data/funding_daily.csv：每次结算按结算时间归到 UTC 的某一天，正好 0 点结算的那一次算在前一天，当天的加总（和第十四到二十轮相同）。
- data/universe.json（每个季度第一天选出的 10 个合约）不在这里重算，和第十到二十轮相同。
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
RAW = os.path.join(DATA, "raw_daily")
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
WEB = "https://data.binance.vision/"
UA = {"User-Agent": "Mozilla/5.0"}
M0, M1 = "2019-09", "2026-10"
S0 = "2017-08"                                    # BTCUSDT 现货从这个月开始
D0, D1 = "2019-09-01", "2026-10-31"
F0 = "2020-02-01"                                 # 资金费文件从这一天开始（和前几轮的文件一样）
OFFLINE = "--offline" in sys.argv
PERPS = ['1000FLOKIUSDT', '1000PEPEUSDT', '1000SATSUSDT', '1000SHIBUSDT', 'ADAUSDT', 'ARBUSDT', 'ATOMUSDT', 'AVAXUSDT', 'BCHUSDT', 'BNBUSDT', 'BTCUSDT', 'CFXUSDT', 'CHZUSDT', 'DOGEUSDT', 'DOTUSDT', 'ENAUSDT', 'ENJUSDT', 'EOSUSDT', 'ETCUSDT', 'ETHUSDT', 'FETUSDT', 'FILUSDT', 'FTMUSDT', 'GALAUSDT', 'GMTUSDT', 'LINKUSDT', 'LTCUSDT', 'LUNAUSDT', 'MATICUSDT', 'NEARUSDT', 'OPUSDT', 'PEOPLEUSDT', 'SANDUSDT', 'SOLUSDT', 'SUIUSDT', 'TAOUSDT', 'THETAUSDT', 'TRBUSDT', 'TRXUSDT', 'UNIUSDT', 'VETUSDT', 'WIFUSDT', 'WLDUSDT', 'XLMUSDT', 'XRPUSDT', 'XTZUSDT', 'YFIUSDT', 'ZECUSDT']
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


def main():
    prefix = {("perp", p): ("data/futures/um/%s/klines/" + p + "/1d/", M0) for p in PERPS}
    prefix[("spot", "BTCUSDT")] = ("data/spot/%s/klines/BTCUSDT/1d/", S0)
    print("列出数据站上的文件……" if not OFFLINE else "列出 data/raw_daily/ 里的文件……", flush=True)
    todo = {}
    for kp, (pre, m0) in prefix.items():
        todo[kp] = [k for k in listing(pre % "monthly") if m0 <= month_of(k) <= M1]
    for p in PERPS:
        todo[("fund", p)] = [k for k in listing("data/futures/um/monthly/fundingRate/%s/" % p) if M0 <= month_of(k) <= M1]
    fetch_all([k for v in todo.values() for k in v], "月度文件")
    K = {kp: klines(todo[kp]) for kp in prefix}
    extra = []
    for kp, (pre, m0) in prefix.items():
        sym = pre.split("/")[-3]
        lo = D0 if kp[0] == "perp" else S0 + "-01"
        extra += [(pre % "daily") + "%s-1d-%s.zip" % (sym, d) for d in gaps(K[kp]) if lo <= d <= D1]
    fetch_all(extra, "补缺的日度文件")
    subprocess.run([sys.executable, os.path.join(HERE, "build_data.py"), RAW], check=True)
    day = {}
    for p in PERPS:
        ev = {}
        for k in todo[("fund", p)]:
            for r in rows(k):
                ev[int(round(int(r[0]) / 60000.0))] = float(r[2])
        for m in sorted(ev):
            d = iso_day(((m - 1) // 1440) * 86400000)
            day.setdefault(d, {})
            day[d][p] = day[d].get(p, 0.0) + ev[m]
    with open(os.path.join(DATA, "funding_daily.csv"), "w", newline="") as f:
        f.write("," + ",".join(PERPS) + "\n")
        for d in calendar(F0, D1):
            f.write(d + "," + ",".join(("%.8f" % day[d][p]) if p in day.get(d, {}) else "" for p in PERPS) + "\n")
    print("写好 data/funding_daily.csv（%s 到 %s）" % (F0, D1), flush=True)


if __name__ == "__main__":
    main()
