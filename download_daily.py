# -*- coding: utf-8 -*-
"""
从 Binance Vision 重新下载日线和资金费，合成 data/daily/perp_close.csv.gz、data/daily/spot_close.csv.gz 和 data/funding_daily.csv。
用法：  py download_daily.py

来源：币安官方数据站 Binance Vision（许可见 data/README.md：Binance Vision Dataset Terms，数据按 CC BY-NC-SA 4.0 提供）
  - U 本位永续合约日线  https://data.binance.vision/data/futures/um/monthly/klines/<合约>/1d/<合约>-1d-<年-月>.zip
  - 现货日线            https://data.binance.vision/data/spot/monthly/klines/<现货>/1d/<现货>-1d-<年-月>.zip
  - 资金费              https://data.binance.vision/data/futures/um/monthly/fundingRate/<合约>/<合约>-fundingRate-<年-月>.zip
  月度文件里偶尔缺几天（比如很多币的 2022-02-26 到 02-28、2022-04-01 到 04-02），缺的日子用同一个目录下 daily/ 里的日度文件补
  （.../daily/klines/<合约>/1d/<合约>-1d-<年-月-日>.zip）。
合约和现货的对应写在 data/daily/spot_map.json（1000FLOKI、1000PEPE、1000SHIB 的合约对应 FLOKI、PEPE、SHIB 的现货，价格差 1000 倍）。
只要 2019-09 到 2026-10 的月份；先列出数据站上有哪些文件，再下载（每秒不超过 4 个请求），原始的 zip 放在 data/raw_daily/（不进仓库）。
可以中断后重跑，下好的会跳过。一共大约 9,700 个文件，40 分钟左右。

合成的规则：
- 日线：每天一个收盘价（UTC 0 点开盘的那根日线）；当天成交额为 0 的当作没有数据（和第一轮一样）。数据站的合约日线从 2020 年 1 月开始。
- 资金费：每次结算按结算时间归到 UTC 的某一天，正好 0 点结算的那一次算在前一天（和第一轮一样），当天的加总；只用到 2026-10 的月度文件，
  所以 2026-10-31 这一天不含 2026-11-01 00:00 那一次结算。
"""
import datetime
import gzip
import io
import json
import os
import re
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
D0, D1 = "2019-09-01", "2026-10-31"
F0 = "2020-02-01"                                 # 资金费文件从这一天开始（和前几轮的文件一样）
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
    """数据站上这个目录里的 zip 文件名。"""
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
    meta = json.load(open(os.path.join(DATA, "daily", "spot_map.json")))
    perps = sorted(meta["spot"])
    prefix = {}
    for p in perps:
        prefix[("perp", p)] = "data/futures/um/%s/klines/" + p + "/1d/"
        prefix[("spot", p)] = "data/spot/%s/klines/" + meta["spot"][p] + "/1d/"
    print("列出数据站上的文件……", flush=True)
    todo = {}
    for kp, pre in prefix.items():
        todo[kp] = [k for k in listing(pre % "monthly") if M0 <= month_of(k) <= M1]
    for p in perps:
        todo[("fund", p)] = [k for k in listing("data/futures/um/monthly/fundingRate/%s/" % p) if M0 <= month_of(k) <= M1]
    fetch_all([k for v in todo.values() for k in v], "月度文件")
    K = {kp: klines(todo[kp]) for kp in prefix}
    extra = {}
    for kp, pre in prefix.items():
        sym = pre.split("/")[-3]
        extra[kp] = [(pre % "daily") + "%s-1d-%s.zip" % (sym, d) for d in gaps(K[kp]) if D0 <= d <= D1]
    fetch_all([k for v in extra.values() for k in v], "补缺的日度文件")
    for kp in prefix:
        for k in extra[kp]:
            for p in rows(k):
                t = int(p[0])
                if t > 10 ** 14:
                    t //= 1000
                K[kp].setdefault(iso_day(t), (p[4], float(p[7])))
    cal = calendar(D0, D1)
    os.makedirs(os.path.join(DATA, "daily"), exist_ok=True)
    for kind, name in (("perp", "perp_close"), ("spot", "spot_close")):
        with gzip.open(os.path.join(DATA, "daily", name + ".csv.gz"), "wt", newline="") as f:
            f.write("date," + ",".join(perps) + "\n")
            for d in cal:
                vals = []
                for p in perps:
                    v = K[(kind, p)].get(d)
                    vals.append(("%.10g" % float(v[0])) if (v is not None and v[1] > 0) else "")
                f.write(d + "," + ",".join(vals) + "\n")
    print("写好 data/daily/perp_close.csv.gz、spot_close.csv.gz（%s 到 %s，%d 个合约）；补缺用了 %d 个日度文件" % (
        D0, D1, len(perps), sum(len(v) for v in extra.values())), flush=True)
    day = {}
    for p in perps:
        ev = {}
        for k in todo[("fund", p)]:
            for r in rows(k):
                ev[int(round(int(r[0]) / 60000.0))] = float(r[2])
        for m in sorted(ev):
            d = iso_day(((m - 1) // 1440) * 86400000)
            day.setdefault(d, {})
            day[d][p] = day[d].get(p, 0.0) + ev[m]
    with open(os.path.join(DATA, "funding_daily.csv"), "w", newline="") as f:
        f.write("," + ",".join(perps) + "\n")
        for d in calendar(F0, D1):
            f.write(d + "," + ",".join(("%.8f" % day[d][p]) if p in day.get(d, {}) else "" for p in perps) + "\n")
    print("写好 data/funding_daily.csv（%s 到 %s）" % (F0, D1), flush=True)


if __name__ == "__main__":
    main()
