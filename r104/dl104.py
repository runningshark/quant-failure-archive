# -*- coding: utf-8 -*-
"""第一百零四轮数据：
1. 爆仓：metpie/hyperliquid-liquidation-events（CC BY 4.0）的 liquidation_events.csv.gz；
2. 币安 U 本位永续 1 分钟 K 线（币安 Vision 月文件 2025-03/04/05），只下爆仓里出现过、币安有的币。
用法：python dl104.py"""
import io, os, sys, zipfile, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); os.makedirs(os.path.join(D, "k1m"), exist_ok=True)
LIQ = os.path.join(D, "liquidation_events.csv.gz")
K_MAP = {"kPEPE": "1000PEPE", "kBONK": "1000BONK", "kSHIB": "1000SHIB", "kFLOKI": "1000FLOKI", "kLUNC": "1000LUNC", "kDOGS": "1000DOGS", "kNEIRO": "1000NEIRO"}
MONTHS = ["2025-03", "2025-04", "2025-05"]


def sym(coin):
    return K_MAP.get(coin, coin) + "USDT"


def get(url):
    try:
        return urllib.request.urlopen(url, timeout=120).read()
    except urllib.error.HTTPError as e:
        if e.code == 404: return None
        raise


def one(s):
    out = os.path.join(D, "k1m", s + ".csv.gz")
    if os.path.exists(out): return s, "有了"
    parts = []
    for m in MONTHS:
        b = get("https://data.binance.vision/data/futures/um/monthly/klines/%s/1m/%s-1m-%s.zip" % (s, s, m))
        if b is None: continue
        z = zipfile.ZipFile(io.BytesIO(b)); t = z.read(z.namelist()[0]).decode().strip().splitlines()
        if not t[0][0].isdigit(): t = t[1:]
        parts.append(pd.DataFrame([l.split(",")[:5] for l in t], columns=["t", "o", "h", "l", "c"]))
    if not parts: return s, "币安没有"
    x = pd.concat(parts); x["t"] = x.t.astype("int64"); x.sort_values("t").to_csv(out, index=False); return s, "%d 根" % len(x)


def main():
    if not os.path.exists(LIQ):
        open(LIQ, "wb").write(get("https://raw.githubusercontent.com/metpie/hyperliquid-liquidation-events/main/liquidation_events.csv.gz"))
    coins = sorted(pd.read_csv(LIQ, usecols=["coin"]).coin.unique())
    with ThreadPoolExecutor(8) as ex:
        for s, msg in ex.map(one, sorted({sym(c) for c in coins})):
            print(s, msg, flush=True)


if __name__ == "__main__":
    main()
