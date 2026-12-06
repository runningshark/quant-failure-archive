# -*- coding: utf-8 -*-
"""第一百一十轮数据：币安 Vision 全部 USDT 本位永续（含已下架）的日线和资金费，2020-01 到 2026-12-01。
输出 data/close.csv.gz、data/qvol.csv.gz（日期 × 合约）、data/funding_daily.csv.gz（按天加总；00:00 结算的那一笔算在前一天）。
用法：python dl110.py"""
import io, json, os, re, sys, time, zipfile, urllib.request, urllib.parse, urllib.error
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); RAW = os.path.join(D, "raw"); os.makedirs(RAW, exist_ok=True)
V = "https://data.binance.vision/"; S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
LAST_DAYS = ["2026-12-01"]          # 月度文件只到 11 月，12 月 1 日用日度文件


def http(url, tries=8):
    url = url if "?" in url else urllib.parse.quote(url, safe=":/")
    for k in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 * (k + 1))
        except Exception:
            time.sleep(2 * (k + 1))
    return None


def listing(prefix, dirs=True):
    out, marker = [], ""
    while True:
        b = http(S3 + "?delimiter=/&prefix=" + urllib.parse.quote(prefix) + ("&marker=" + urllib.parse.quote(marker) if marker else ""))
        if b is None: raise RuntimeError("列表取不到：" + prefix)
        x = b.decode()
        out += re.findall(r"<Prefix>%s([^/]+)/</Prefix>" % re.escape(prefix), x) if dirs else re.findall(r"<Key>([^<]+\.zip)</Key>", x)
        m = re.search(r"<NextMarker>(.*?)</NextMarker>", x) or (re.search(r"<IsTruncated>true", x) and re.findall(r"<Key>([^<]+)</Key>", x)[-1:])
        if not m: break
        marker = m.group(1) if hasattr(m, "group") else m[0]
    return out


def rows(b):
    z = zipfile.ZipFile(io.BytesIO(b)); t = z.read(z.namelist()[0]).decode().strip().splitlines()
    if t and not t[0][0].isdigit(): t = t[1:]
    return [l.split(",") for l in t]


def one(sym):
    out = os.path.join(RAW, sym + ".json")
    if os.path.exists(out): return sym, "有了"
    k, f = [], []
    for key in listing("data/futures/um/monthly/klines/%s/1d/" % sym, dirs=False):
        b = http(V + key)
        if b: k += [[int(r[0]), float(r[4]), float(r[7])] for r in rows(b)]
    for d in LAST_DAYS:
        b = http(V + "data/futures/um/daily/klines/%s/1d/%s-1d-%s.zip" % (sym, sym, d))
        if b: k += [[int(r[0]), float(r[4]), float(r[7])] for r in rows(b)]
    for key in listing("data/futures/um/monthly/fundingRate/%s/" % sym, dirs=False):
        b = http(V + key)
        if b: f += [[int(r[0]), float(r[2])] for r in rows(b) if len(r) >= 3]
    json.dump(dict(k=k, f=f), open(out, "w")); return sym, "%d 天，%d 次资金费" % (len(k), len(f))


def main():
    syms = sorted(s for s in listing("data/futures/um/monthly/klines/") if s.endswith("USDT") and "_" not in s)
    print(len(syms), "个合约", flush=True)
    with ThreadPoolExecutor(16) as ex:
        for i, (s, msg) in enumerate(ex.map(one, syms)):
            if i % 100 == 0: print(i, s, msg, flush=True)
    C, Q, F = {}, {}, {}
    for s in syms:
        j = json.load(open(os.path.join(RAW, s + ".json")))
        if not j["k"]: continue
        t = pd.to_datetime([r[0] if r[0] < 1e14 else r[0] // 1000 for r in j["k"]], unit="ms").normalize()
        c = pd.Series([r[1] for r in j["k"]], index=t); q = pd.Series([r[2] for r in j["k"]], index=t)
        C[s] = c[~c.index.duplicated()]; Q[s] = q[~q.index.duplicated()]
        if j["f"]:
            mins = pd.Series({int(round(r[0] / 60000.0)): r[1] for r in j["f"]}).sort_index()
            day = pd.to_datetime(((mins.index.values - 1) // 1440) * 86400, unit="s"); F[s] = mins.groupby(day).sum()
    C, Q, F = pd.DataFrame(C).sort_index(), pd.DataFrame(Q).sort_index(), pd.DataFrame(F).sort_index()
    C.to_csv(os.path.join(D, "close.csv.gz"), float_format="%.10g"); Q.to_csv(os.path.join(D, "qvol.csv.gz"), float_format="%.8g"); F.to_csv(os.path.join(D, "funding_daily.csv.gz"), float_format="%.8g")
    print("日线", C.shape, C.index[0].date(), C.index[-1].date(), "资金费", F.shape, F.index[-1].date())


if __name__ == "__main__":
    main()
