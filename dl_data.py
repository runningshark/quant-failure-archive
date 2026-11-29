# -*- coding: utf-8 -*-
"""第五十四、五十五轮的数据（只下载）：币本位季度合约日线（Binance Vision）、PAXGUSDT 现货日线（Binance Vision）、纳斯达克综合指数（FRED）。"""
import concurrent.futures as cf, csv, io, os, re, sys, time, urllib.request, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "data")
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix="
BASE = "https://data.binance.vision/"
def get(url, tries=5):
    for k in range(tries):
        try: return urllib.request.urlopen(url, timeout=60).read()
        except Exception as e:
            if getattr(e, "code", None) == 404: return None
            time.sleep(1 + 2 * k)
    raise RuntimeError(url)
def keys(prefix):
    out, marker = [], ""
    while True:
        x = get(S3 + prefix + ("&marker=" + marker if marker else "")).decode()
        ks = re.findall(r"<Key>([^<]+\.zip)</Key>", x); out += ks
        if "<IsTruncated>true" not in x or not ks: break
        marker = ks[-1]
    return out
def klines(prefix, out, subs=("monthly", "daily")):
    """现货只用月度文件（到 2026-10），日度文件有几千个，没有必要。"""
    if os.path.exists(out): return 0
    rows = {}
    for sub in subs:
        for k in keys(prefix.replace("{}", sub)):
            raw = get(BASE + k)
            z = zipfile.ZipFile(io.BytesIO(raw))
            for name in z.namelist():
                for r in csv.reader(io.TextIOWrapper(z.open(name), encoding="utf-8")):
                    if r and r[0].strip().isdigit():
                        t = int(r[0]); t = t // 1000 if t > 10 ** 14 else t
                        rows.setdefault(t, [t] + r[1:6])
    with open(out, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["open_time", "open", "high", "low", "close", "volume"])
        for t in sorted(rows): w.writerow(rows[t])
    return len(rows)
if __name__ == "__main__":
    os.makedirs(os.path.join(OUT, "cm"), exist_ok=True)
    x = get(S3 + "data/futures/cm/monthly/klines/").decode()
    syms = sorted(set(re.findall(r"((?:BTC|ETH)USD_\d{6})", x)))
    jobs = [("data/futures/cm/{}/klines/%s/1d/" % s, os.path.join(OUT, "cm", s + ".csv")) for s in syms]
    jobs.append(("data/spot/{}/klines/PAXGUSDT/1d/", os.path.join(OUT, "spot_PAXGUSDT.csv")))
    for s in ("BTCUSDT", "ETHUSDT"): jobs.append(("data/spot/{}/klines/%s/1d/" % s, os.path.join(OUT, "spot_%s.csv" % s)))
    with cf.ThreadPoolExecutor(6) as ex:
        for (p, o), n in zip(jobs, ex.map(lambda j: klines(j[0], j[1], ("monthly",) if "/spot/" in j[0] else ("monthly", "daily")), jobs)): print(os.path.basename(o), n, flush=True)
    for sid in ("NASDAQCOM", "DTB3"):
        open(os.path.join(OUT, sid + ".csv"), "wb").write(get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + sid))
        print(sid, "ok")
