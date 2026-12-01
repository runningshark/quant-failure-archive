# -*- coding: utf-8 -*-
"""第一百零二轮的数据：币安 Vision 上 U 本位永续、现货 USDT 交易对的上线日，以及事件前后的永续日线和资金费。用法：python3 dl102.py"""
import io, json, os, re, sys, time, urllib.request, urllib.parse, zipfile
from concurrent.futures import ThreadPoolExecutor
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); os.makedirs(os.path.join(D, "um1d"), exist_ok=True); os.makedirs(os.path.join(D, "fund"), exist_ok=True)
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
V = "https://data.binance.vision/"


def http(url, tries=8):
    url = url if "?" in url else urllib.parse.quote(url, safe=":/")
    for k in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 * (k + 1))
        except Exception:
            time.sleep(2 * (k + 1))
    return None


def listing(prefix, dirs=True):
    out, marker = [], ""
    while True:
        b = None
        for k in range(5):
            b = http(S3 + "?delimiter=/&prefix=" + urllib.parse.quote(prefix) + ("&marker=" + urllib.parse.quote(marker) if marker else ""))
            if b: break
            time.sleep(10)
        if b is None: raise RuntimeError("列表取不到：" + prefix)
        x = b.decode()
        out += re.findall(r"<Prefix>%s([^/]+)/</Prefix>" % re.escape(prefix), x) if dirs else re.findall(r"<Key>([^<]+\.zip)</Key>", x)
        m = re.search(r"<NextMarker>(.*?)</NextMarker>", x) or (re.search(r"<IsTruncated>true", x) and re.findall(r"<Key>([^<]+)</Key>", x)[-1:])
        if not m: break
        marker = m.group(1) if hasattr(m, "group") else m[0]
    return out


def read_zip_csv(b, names):
    z = zipfile.ZipFile(io.BytesIO(b)); t = z.read(z.namelist()[0]).decode().strip().splitlines()
    if t and not t[0][0].isdigit(): t = t[1:]
    return pd.DataFrame([l.split(",") for l in t]).iloc[:, :len(names)].set_axis(names, axis=1)


def months(sym, kind):
    pre = {"um": "data/futures/um/monthly/klines/%s/1d/" % sym, "spot": "data/spot/monthly/klines/%s/1d/" % sym, "fund": "data/futures/um/monthly/fundingRate/%s/" % sym}[kind]
    return sorted(re.findall(r"(\d{4}-\d{2})\.zip$", k)[0] for k in listing(pre, dirs=False))


def main():
    um = sorted(s for s in listing("data/futures/um/monthly/klines/") if s.endswith("USDT"))
    spot = set(s for s in listing("data/spot/monthly/klines/") if s.endswith("USDT"))
    print("永续", len(um), "现货 USDT", len(spot), flush=True)
    with ThreadPoolExecutor(8) as ex:
        um_m = dict(zip(um, ex.map(lambda s: months(s, "um"), um)))
        both = [s for s in um if s in spot]
        sp_m = dict(zip(both, ex.map(lambda s: months(s, "spot"), both)))
        fd_m = dict(zip(um, ex.map(lambda s: months(s, "fund"), um)))
    json.dump(dict(um=um_m, spot=sp_m, fund=fd_m), open(os.path.join(D, "months.json"), "w"))
    print("月份列表好了", flush=True)

    # 现货上线日：最早一个月的日线文件里的第一根
    def first_spot(s):
        if not sp_m.get(s): return s, None
        b = http(V + "data/spot/monthly/klines/%s/1d/%s-1d-%s.zip" % (s, s, sp_m[s][0]))
        if not b: return s, None
        x = read_zip_csv(b, ["t"]); t = int(x.t.iloc[0]); t = t // 1000 if t > 1e14 else t      # 2025 年起现货是微秒
        return s, str(pd.to_datetime(t, unit="ms").date())
    with ThreadPoolExecutor(8) as ex:
        spot_first = dict(ex.map(first_spot, both))

    # 需要的永续月份：上线头两个月（376），现货上线日前后（375）
    need = {}
    for s, ms in um_m.items():
        if not ms: continue
        want = set(ms[:2])
        d = spot_first.get(s)
        if d:
            p = pd.Period(d[:7], "M"); want |= {str(p - 1), str(p), str(p + 1)}
        need[s] = sorted(m for m in want if m in ms)
    jobs = [(s, m) for s, ms in need.items() for m in ms]
    print("永续日线文件", len(jobs), flush=True)

    def get_k(job):
        s, m = job; p = os.path.join(D, "um1d", "%s_%s.csv" % (s, m))
        if os.path.exists(p): return
        b = http(V + "data/futures/um/monthly/klines/%s/1d/%s-1d-%s.zip" % (s, s, m))
        if b: read_zip_csv(b, ["t", "o", "h", "l", "c"]).to_csv(p, index=False)

    def get_f(job):
        s, m = job; p = os.path.join(D, "fund", "%s_%s.csv" % (s, m))
        if os.path.exists(p) or m not in fd_m.get(s, []): return
        b = http(V + "data/futures/um/monthly/fundingRate/%s/%s-fundingRate-%s.zip" % (s, s, m))
        if b: read_zip_csv(b, ["t", "interval", "rate"]).to_csv(p, index=False)
    fjobs = [(s, m) for s, ms in need.items() for m in set(ms) | {str(pd.Period(x, "M") + 1) for x in ms}]
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(get_k, jobs)); list(ex.map(get_f, fjobs))
    json.dump(dict(spot_first=spot_first, perp_first={s: ms[0] for s, ms in um_m.items() if ms}), open(os.path.join(D, "firsts.json"), "w"))
    print("完成", len(os.listdir(os.path.join(D, "um1d"))), len(os.listdir(os.path.join(D, "fund"))))


if __name__ == "__main__":
    main()
