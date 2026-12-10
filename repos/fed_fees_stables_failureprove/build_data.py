# -*- coding: utf-8 -*-
"""
把下载的原始文件合成第十九轮用的数据文件（data/ 下面）。用法：  py build_data.py [fed fees ssr ud]
  data/fed_liquidity_weekly.csv  每周三：total_assets（总资产，扣除合并抵消后，RESPPMA_N.WW）、tga（财政部一般账户，RESPPLLDT_N.WW）、
                                 rrp（逆回购合计，含外国官方账户，RESPPLLR_N.WW），百万美元；只取状态为 A、三个都有的周三
  data/cm_fees.csv               每天 BTC、ETH 的手续费（FeeTotNtv，币的个数）和价格（PriceUSD），原样照抄（Coin Metrics）
  data/ssr_daily.csv             每天 BTC、USDT、USDC 的流通市值（CapMrktCurUSD），BTC 和 USDT 都有的日子（Coin Metrics）
  data/usdt_dominance.csv        每天 USDT 的流通市值和全部资产市值合计（total_cap，来自第十五轮的 dominance_daily.csv），两者都有的日子
"""
import csv
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
RAW = os.path.join(DATA, "raw")


def fed():
    s = zipfile.ZipFile(os.path.join(RAW, "fed", "H41.zip")).read("H41_data.xml").decode("utf-8")

    def series(name):
        i = s.index('SERIES_NAME="%s"' % name)
        j = s.index("</kf:Series>", i)
        out = {}
        for o in re.findall(r"<frb:Obs ([^>]*)/>", s[i:j]):
            d = dict(re.findall(r'(\w+)="([^"]*)"', o))
            if d.get("OBS_STATUS") == "A":
                out[d["TIME_PERIOD"]] = d["OBS_VALUE"]
        return out
    ta, tga, rrp = series("RESPPMA_N.WW"), series("RESPPLLDT_N.WW"), series("RESPPLLR_N.WW")
    days = sorted(set(ta) & set(tga) & set(rrp))
    with open(os.path.join(DATA, "fed_liquidity_weekly.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["wednesday", "total_assets", "tga", "rrp"])
        for d in days:
            w.writerow([d, ta[d], tga[d], rrp[d]])
    print("fed_liquidity_weekly:", days[0], days[-1], len(days), "周")


def cm(a, cols):
    out = {}
    for r in csv.DictReader(open(os.path.join(RAW, "coinmetrics", a + ".csv"))):
        out[r["time"][:10]] = tuple(r.get(c, "") for c in cols)
    return out


def fees():
    b, e = cm("btc", ["FeeTotNtv", "PriceUSD"]), cm("eth", ["FeeTotNtv", "PriceUSD"])
    n = 0
    with open(os.path.join(DATA, "cm_fees.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "btc_fee_ntv", "btc_price", "eth_fee_ntv", "eth_price"])
        for d in sorted(set(b) | set(e)):
            x, y = b.get(d, ("", "")), e.get(d, ("", ""))
            if any(x) or any(y):
                w.writerow([d, x[0], x[1], y[0], y[1]])
                n += 1
    print("cm_fees:", n, "天")


def caps(a):
    return {d: v[0] for d, v in cm(a, ["CapMrktCurUSD"]).items() if v[0]}


def ssr():
    b, u, c = caps("btc"), caps("usdt"), caps("usdc")
    ds = sorted(set(b) & set(u))
    with open(os.path.join(DATA, "ssr_daily.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "btc_cap", "usdt_cap", "usdc_cap"])
        for d in ds:
            w.writerow([d, b[d], u[d], c.get(d, "")])
    print("ssr_daily:", ds[0], ds[-1], len(ds), "天")


def ud():
    u = caps("usdt")
    tot = {r["date"]: r["total_cap"] for r in csv.DictReader(open(os.path.join(RAW, "coinmetrics", "dominance_daily.csv")))}
    ds = sorted(set(u) & set(tot))
    with open(os.path.join(DATA, "usdt_dominance.csv"), "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "usdt_cap", "total_cap"])
        for d in ds:
            w.writerow([d, u[d], tot[d]])
    print("usdt_dominance:", ds[0], ds[-1], len(ds), "天")


if __name__ == "__main__":
    for k in sys.argv[1:] or ["fed", "fees", "ssr", "ud"]:
        {"fed": fed, "fees": fees, "ssr": ssr, "ud": ud}[k]()
