"""第二十四轮 · 取数第二步：日线里先筛出“可能触发”的日子（当天最高价 ≥ 前一天最低价的 2 倍，
这是“1 小时收盘价 ≥ 24 小时前收盘价的 2 倍”的必要条件），再下载这些日子前 31 天到后 7 天的
1 小时 K 线、15 分钟 K 线和资金费（币安 Vision 月度文件）。"""
import concurrent.futures as cf, csv, io, os, sys, time, urllib.parse, urllib.request, zipfile
import pandas as pd
BASE = "https://data.binance.vision/"
HERE = os.path.dirname(os.path.abspath(__file__))
D1 = os.path.join(HERE, "data", "d1")
START, END = pd.Timestamp("2020-01-01"), pd.Timestamp("2026-10-24 23:00")

def get(url, tries=4):
    for k in range(tries):
        try:
            return urllib.request.urlopen(url, timeout=60).read()
        except Exception as e:
            if getattr(e, "code", None) == 404: return None
            time.sleep(1 + 2 * k)
    raise RuntimeError(url)

def parse(raw, ncol):
    z = zipfile.ZipFile(io.BytesIO(raw)); rows = []
    for name in z.namelist():
        for r in csv.reader(io.TextIOWrapper(z.open(name), encoding="utf-8")):
            if not r or not r[0].strip().lstrip("-").isdigit(): continue
            rows.append(r[:ncol])
    return rows

def candidates():
    out = {}
    for f in sorted(os.listdir(D1)):
        d = pd.read_csv(os.path.join(D1, f))
        if len(d) < 31: continue
        day = pd.to_datetime(d.open_time, unit="ms")
        ratio = d.high.values[1:] / d.low.values[:-1]
        first = day.iloc[0]
        days = [day.iloc[i + 1] for i in range(len(ratio)) if ratio[i] >= 2]
        days = [x for x in days if START <= x <= END.normalize() and (x - first).days >= 29]
        if days: out[f[:-4]] = days
    return out

def months_for(days):
    ms = set()
    for x in days:
        for m in pd.period_range((x - pd.Timedelta(days=31)).to_period("M"), (x + pd.Timedelta(days=7)).to_period("M"), freq="M"):
            ms.add(str(m))
    return sorted(ms)

COLS = ["open_time", "open", "high", "low", "close", "volume", "close_time", "qvol", "trades", "taker_buy_vol", "taker_buy_qvol"]
def one(item):
    sym, days = item
    ms = months_for(days); res = {}
    for kind, path, ncol, cols in (("h1", "klines/{s}/1h/{s}-1h-{m}.zip", 11, COLS), ("m15", "klines/{s}/15m/{s}-15m-{m}.zip", 11, COLS),
                                   ("funding", "fundingRate/{s}/{s}-fundingRate-{m}.zip", 3, ["calc_time", "funding_interval_hours", "last_funding_rate"])):
        rows = []
        for m in ms:
            raw = get(BASE + urllib.parse.quote("data/futures/um/monthly/" + path.format(s=sym, m=m)))
            if raw: rows += parse(raw, ncol)
        df = pd.DataFrame(rows, columns=cols).drop_duplicates(subset=cols[0]).sort_values(cols[0], key=lambda c: c.astype("int64"))
        os.makedirs(os.path.join(HERE, "data", kind), exist_ok=True)
        df.to_csv(os.path.join(HERE, "data", kind, sym + ".csv"), index=False)
        res[kind] = len(df)
    return sym, len(ms), res

if __name__ == "__main__":
    cand = candidates()
    pd.Series({k: ";".join(str(x.date()) for x in v) for k, v in cand.items()}).to_csv(os.path.join(HERE, "data", "candidate_days.csv"), header=["days"])
    print("候选合约", len(cand), "候选日", sum(len(v) for v in cand.values()), "需要的月份", sum(len(months_for(v)) for v in cand.values()), flush=True)
    t0 = time.time(); n = 0
    with cf.ThreadPoolExecutor(24) as ex:
        for sym, nm, res in ex.map(one, sorted(cand.items())):
            n += 1
            if n % 50 == 0: print(n, round(time.time() - t0), flush=True)
    print("完成", n, round(time.time() - t0), "秒", flush=True)
