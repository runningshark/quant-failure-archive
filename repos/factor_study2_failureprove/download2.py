# -*- coding: utf-8 -*-
"""
本档案在第一轮现货面板之外另外要用的数据：币安 U 本位永续的日线、资金费率（官方归档，含已下架）和 metrics（持仓量、多空比）。
现货面板（data/close.csv.gz 等）由 download_data.py 下载，要先有它。每一步都可以中断后接着跑。用法：
    py download2.py need            # 从现货面板算出要下载哪些（合约, 日期）的 metrics，写到 metrics_need.json
    py download2.py list            # 列出归档里每个永续合约有哪些月份
    py download2.py kl  [秒数]      # 2020 年以后上线的合约：上线后 14 个月的日线
    py download2.py fd  [秒数]      # 同上，资金费率
    py download2.py mt  [秒数]      # metrics：metrics_need.json 里列出的（合约, 日期）
    py download2.py tail            # 归档还没有的当月数据，用接口补
    py download2.py build           # 拼成 data/ 下的几个文件
"""
import csv
import datetime as dt
import gzip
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
RAW = os.environ.get("RAW2_DIR") or os.path.join(HERE, "raw2")     # 下载的原始小文件，很多，可以放到别处
OUT = os.path.join(HERE, "data")
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix="
BASE = "https://data.binance.vision/"
FAPI = "https://fapi.binance.com"
UA = {"User-Agent": "Mozilla/5.0"}
END = "2026-11-25"                 # 和第一轮相同的数据截止日
MONTHS_AFTER_LISTING = 14          # 币龄最多用到 365 天，多取一个月
WORKERS = 64


def get(url, tries=4, timeout=30):
    last = None
    url = urllib.parse.quote(url, safe=":/?&=%")      # 有的合约代码里有中文
    for k in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            last = e
        except Exception as e:          # noqa: BLE001
            last = e
        time.sleep(0.5 * (k + 1))
    raise RuntimeError("%s: %s" % (url[-80:], last))


def s3ls(prefix):
    """返回 (子目录名列表, 文件名列表)。"""
    dirs, keys, marker = [], [], ""
    while True:
        x = get(S3 + urllib.parse.quote(prefix) + ("&marker=" + urllib.parse.quote(marker) if marker else "")).decode()
        dirs += re.findall(r"<Prefix>%s([^/<]+)/</Prefix>" % re.escape(prefix), x)
        keys += [k.split("/")[-1] for k in re.findall(r"<Key>([^<]+)</Key>", x)]
        if "<IsTruncated>true" not in x:
            return dirs, keys
        m = re.findall(r"<NextMarker>([^<]+)</NextMarker>", x)
        marker = m[0] if m else prefix + (keys[-1] if keys else dirs[-1] + "/")


def unzip_rows(b):
    z = zipfile.ZipFile(io.BytesIO(b))
    return list(csv.reader(io.StringIO(z.read(z.namelist()[0]).decode())))


def day(ms):
    ms = float(ms)
    if ms > 1e14:                    # 有的归档文件用微秒
        ms /= 1000.0
    return dt.datetime.utcfromtimestamp(ms / 1000.0).strftime("%Y-%m-%d")


def run_pool(fn, items, budget, label):
    """一批一批提交，超过 budget 秒就不再提交新的一批。返回还没做的个数。"""
    t0, done, bad, i, items = time.time(), 0, 0, 0, list(items)
    with ThreadPoolExecutor(WORKERS) as p:
        while i < len(items) and time.time() - t0 < budget:
            chunk = items[i:i + WORKERS * 6]
            i += len(chunk)
            for f in as_completed([p.submit(fn, x) for x in chunk]):
                try:
                    f.result()
                    done += 1
                except Exception as e:      # noqa: BLE001
                    bad += 1
                    if bad <= 3:
                        print("  失败:", str(e)[:120])
    print("%s：完成 %d，失败 %d，剩下 %d，用时 %.0f 秒" % (label, done, bad, len(items) - i, time.time() - t0))
    return len(items) - i


def is_perp(s):
    return s.endswith("USDT") and "_" not in s


def exinfo(refresh=False):
    fn = os.path.join(RAW, "fut_exchangeInfo.json")
    if refresh or not os.path.exists(fn):
        os.makedirs(RAW, exist_ok=True)
        open(fn, "wb").write(get(FAPI + "/fapi/v1/exchangeInfo"))
    return {x["symbol"]: x for x in json.load(open(fn))["symbols"]}


def is_coin(s, live):
    """接口里还有记录的合约按它标注的类型判断；已经查不到的（早就下架的）按名字判断。"""
    e = live.get(s)
    if e is not None:
        return e.get("contractType") == "PERPETUAL" and e.get("underlyingType") == "COIN"
    return s not in ("BTCDOMUSDT", "DEFIUSDT", "FOOTBALLUSDT", "BLUEBIRDUSDT", "USDCUSDT", "BUSDUSDT")


def step_list():
    os.makedirs(RAW, exist_ok=True)
    live = exinfo(refresh=True)
    syms, _ = s3ls("data/futures/um/monthly/klines/")
    syms = [s for s in syms if is_perp(s) and is_coin(s, live)]
    idx = {}

    def one(s):
        _, keys = s3ls("data/futures/um/monthly/klines/%s/1d/" % s)
        idx[s] = sorted(m.group(1) for m in (re.match(r".*-1d-(\d{4}-\d{2})\.zip$", k) for k in keys) if m)
    run_pool(one, syms, 150, "列月份")
    json.dump(idx, open(os.path.join(RAW, "kl_index.json"), "w"))
    new = [s for s, m in idx.items() if m and m[0] >= "2020-01"]
    print("永续合约 %d 个，其中归档第一个月在 2020-01 及以后的 %d 个" % (len(idx), len(new)))


def targets():
    idx = json.load(open(os.path.join(RAW, "kl_index.json")))
    out = []
    for s, months in sorted(idx.items()):
        if months and months[0] >= "2020-01":
            out += [(s, m) for m in months[:MONTHS_AFTER_LISTING]]
    return out


def step_kl(budget):
    d = os.path.join(RAW, "kl")
    os.makedirs(d, exist_ok=True)

    def one(x):
        s, m = x
        b = get(BASE + "data/futures/um/monthly/klines/%s/1d/%s-1d-%s.zip" % (s, s, m))
        rows = [] if b is None else [(day(r[0]), r[4], r[7]) for r in unzip_rows(b) if r and r[0][:1].isdigit()]
        with open(os.path.join(d, "%s_%s.csv" % (s, m)), "w") as f:
            f.write("".join("%s,%s,%s\n" % r for r in rows))
    todo = [x for x in targets() if not os.path.exists(os.path.join(d, "%s_%s.csv" % x))]
    return run_pool(one, todo, budget, "日线")


def step_fd(budget):
    d = os.path.join(RAW, "fd")
    os.makedirs(d, exist_ok=True)

    def one(x):
        s, m = x
        b = get(BASE + "data/futures/um/monthly/fundingRate/%s/%s-fundingRate-%s.zip" % (s, s, m))
        agg = {}
        if b is not None:
            for r in unzip_rows(b):
                if r and r[0][:1].isdigit():
                    k = day(r[0])
                    agg[k] = agg.get(k, 0.0) + float(r[-1])
        with open(os.path.join(d, "%s_%s.csv" % (s, m)), "w") as f:
            f.write("".join("%s,%.10f\n" % (k, v) for k, v in sorted(agg.items())))
    todo = [x for x in targets() if not os.path.exists(os.path.join(d, "%s_%s.csv" % x))]
    return run_pool(one, todo, budget, "资金费率")


MT_COLS = ["sum_open_interest", "sum_open_interest_value", "count_toptrader_long_short_ratio", "sum_toptrader_long_short_ratio",
           "count_long_short_ratio", "sum_taker_long_short_vol_ratio"]


def step_mt(budget):
    d = os.path.join(RAW, "mt")
    os.makedirs(d, exist_ok=True)
    need = [tuple(x) for x in json.load(open(os.path.join(HERE, "metrics_need.json")))]
    have = set()
    for fn in os.listdir(d):
        for line in open(os.path.join(d, fn)):
            p = line.split(",", 2)
            have.add((p[0], p[1]))
    todo = [x for x in need if x not in have]
    out = open(os.path.join(d, "part_%d.csv" % int(time.time())), "w")
    lock = threading.Lock()

    def one(x):
        s, day_ = x
        b = get(BASE + "data/futures/um/daily/metrics/%s/%s-metrics-%s.zip" % (s, s, day_))
        vals = [""] * len(MT_COLS)
        n = 0
        if b is not None:
            rows = unzip_rows(b)
            head = rows[0]
            col = {c: head.index(c) for c in MT_COLS if c in head}
            body = [r for r in rows[1:] if r and (day(r[0]) if r[0].isdigit() else r[0][:10]) == day_]
            n = len(body)
            for j, c in enumerate(MT_COLS):
                xs = []
                for r in body:
                    try:
                        xs.append(float(r[col[c]]))
                    except (KeyError, ValueError, IndexError):
                        pass
                if xs:
                    vals[j] = "%.8g" % (sum(xs) / len(xs))
        with lock:
            out.write("%s,%s,%d,%s\n" % (s, day_, n, ",".join(vals)))
    left = run_pool(one, todo, budget, "metrics")
    out.close()
    return left


def step_tail(budget):
    """归档的月文件到上个月为止；本月（到 END）用接口补。只补上线不到 14 个月的合约。可以接着跑。"""
    idx = json.load(open(os.path.join(RAW, "kl_index.json")))
    month = END[:7]
    start = int(dt.datetime.strptime(month + "-01", "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
    stop = int(dt.datetime.strptime(END, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp() * 1000) + 86400000 - 1
    cut = (dt.datetime.strptime(month + "-01", "%Y-%m-%d") - dt.timedelta(days=31 * MONTHS_AFTER_LISTING)).strftime("%Y-%m")
    live = exinfo()
    kd, fd = os.path.join(RAW, "kl"), os.path.join(RAW, "fd")
    os.makedirs(kd, exist_ok=True)
    os.makedirs(fd, exist_ok=True)
    want = sorted(s for s in live if is_perp(s) and is_coin(s, live) and (not idx.get(s) or idx[s][0] >= cut))
    todo = [s for s in want if not os.path.exists(os.path.join(fd, "%s_%s.csv" % (s, month)))]
    t0, n = time.time(), 0
    for s in todo:
        if time.time() - t0 > budget:
            break
        try:
            k = json.loads(get(FAPI + "/fapi/v1/klines?symbol=%s&interval=1d&startTime=%d&endTime=%d&limit=40" % (s, start, stop)) or b"[]")
            with open(os.path.join(kd, "%s_%s.csv" % (s, month)), "w") as f:
                f.write("".join("%s,%s,%s\n" % (day(r[0]), r[4], r[7]) for r in k))
            fr = json.loads(get(FAPI + "/fapi/v1/fundingRate?symbol=%s&startTime=%d&endTime=%d&limit=1000" % (s, start, stop)) or b"[]")
            agg = {}
            for r in fr:
                agg[day(r["fundingTime"])] = agg.get(day(r["fundingTime"]), 0.0) + float(r["fundingRate"])
            with open(os.path.join(fd, "%s_%s.csv" % (s, month)), "w") as f:
                f.write("".join("%s,%.10f\n" % kv for kv in sorted(agg.items())))
            n += 1
        except Exception as e:          # noqa: BLE001
            print("  ", s, str(e)[:80])
        time.sleep(0.62)                # 资金费率接口限制 500 次 / 5 分钟
    print("本月数据：这次补了 %d 个，还剩 %d 个（共 %d 个）" % (n, len(todo) - n, len(want)))


def step_need():
    """币池（成交额最高的 30 个有永续合约的币）每个周日的成员，各自当天和 7 天前的 metrics。"""
    import pandas as pd
    import study as S
    P = S.load()
    U = S.universe(P, N=30, need_perp=True, min_hist=90)
    mp = json.load(open(os.path.join(OUT, "spot2perp.json"), encoding="utf-8"))
    need = set()
    for d in U.index[(U.index.dayofweek == 6) & (U.index >= pd.Timestamp("2020-09-27"))]:
        for c in U.columns[U.loc[d].values.astype(bool)]:
            for pp in mp.get(c, []):
                need.add((pp, d.strftime("%Y-%m-%d")))
                need.add((pp, (d - pd.Timedelta(days=7)).strftime("%Y-%m-%d")))
    json.dump(sorted(need), open(os.path.join(HERE, "metrics_need.json"), "w"))
    print("要下载的 metrics：%d 个（合约, 日期），%d 个合约" % (len(need), len({x[0] for x in need})))


def step_build():
    import pandas as pd
    os.makedirs(OUT, exist_ok=True)
    idx = json.load(open(os.path.join(RAW, "kl_index.json")))
    live = exinfo()
    close, qv, fund, meta = {}, {}, {}, []
    kd, fd = os.path.join(RAW, "kl"), os.path.join(RAW, "fd")
    by, byf = {}, {}
    for fn in os.listdir(kd):
        by.setdefault(fn.rsplit("_", 1)[0], []).append(fn)
    for fn in os.listdir(fd):
        byf.setdefault(fn.rsplit("_", 1)[0], []).append(fn)
    for s, fns in sorted(by.items()):
        rows = {}
        for fn in sorted(fns):
            for line in open(os.path.join(kd, fn)):
                d_, c, q = line.strip().split(",")
                if d_ <= END:
                    rows[d_] = (float(c), float(q))
        if not rows:
            continue
        ds = sorted(rows)
        close[s] = pd.Series({d_: rows[d_][0] for d_ in ds})
        qv[s] = pd.Series({d_: rows[d_][1] for d_ in ds})
        f = {}
        for fn in byf.get(s, []):
            for line in open(os.path.join(fd, fn)):
                d_, v = line.strip().split(",")
                if d_ <= END:
                    f[d_] = f.get(d_, 0.0) + float(v)
        fund[s] = pd.Series(f, dtype=float)
        e = live.get(s, {})
        meta.append(dict(symbol=s, first=ds[0], last=ds[-1], days=len(ds), archive_first_month=(idx.get(s) or [""])[0],
                         onboard=day(e["onboardDate"]) if e.get("onboardDate") else "", status=e.get("status", "")))
    for name, obj in (("perp2_close", close), ("perp2_qvol", qv), ("perp2_funding", fund)):
        df = pd.DataFrame(obj).sort_index()
        df.index.name = "date"
        df.to_csv(os.path.join(OUT, name + ".csv.gz"), compression="gzip", float_format="%.10g")
        print(name, df.shape)
    pd.DataFrame(meta).to_csv(os.path.join(OUT, "perp2_meta.csv"), index=False)
    md = os.path.join(RAW, "mt")
    if os.path.isdir(md):
        rows = {}
        for fn in sorted(os.listdir(md)):
            for line in open(os.path.join(md, fn)):
                p = line.rstrip("\n").split(",")
                if len(p) == 3 + len(MT_COLS):
                    rows[(p[0], p[1])] = p
        with gzip.open(os.path.join(OUT, "metrics_weekly.csv.gz"), "wt") as f:
            f.write("symbol,date,n," + ",".join(MT_COLS) + "\n")
            for k in sorted(rows):
                f.write(",".join(rows[k]) + "\n")
        print("metrics_weekly", len(rows), "行，其中有数据的", sum(1 for r in rows.values() if r[2] != "0"))


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else ""
    budget = float(sys.argv[2]) if len(sys.argv) > 2 else 140
    {"need": step_need, "list": step_list, "kl": lambda: step_kl(budget), "fd": lambda: step_fd(budget), "mt": lambda: step_mt(budget),
     "tail": lambda: step_tail(budget), "build": step_build}[step]()
