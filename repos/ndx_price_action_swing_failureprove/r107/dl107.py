# -*- coding: utf-8 -*-
"""第一百零七轮数据：Nasdaq 官网的纳指100 名单 + Yahoo Finance 日线（复权开高低收）。数据不转发，只给这个脚本。
用法：python dl107.py"""
import json, os, time, urllib.request
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); os.makedirs(D, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0"}


def get(url):
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read())


def members():
    p = os.path.join(D, "ndx_members.json")
    if not os.path.exists(p):
        rows = get("https://api.nasdaq.com/api/quote/list-type/nasdaq100")["data"]["data"]["rows"]
        json.dump(sorted(r["symbol"] for r in rows), open(p, "w"))
    return json.load(open(p))


def one(sym):
    out = os.path.join(D, sym + ".csv")
    if os.path.exists(out): return "有了"
    y = get("https://query1.finance.yahoo.com/v8/finance/chart/%s?period1=0&period2=1796169600&interval=1d&events=div%%2Csplit" % sym.replace(".", "-"))["chart"]["result"][0]
    q = y["indicators"]["quote"][0]; adj = y["indicators"]["adjclose"][0]["adjclose"]
    x = pd.DataFrame({"date": pd.to_datetime(y["timestamp"], unit="s").strftime("%Y-%m-%d"), "o": q["open"], "h": q["high"], "l": q["low"], "c": q["close"], "ac": adj, "v": q["volume"]}).dropna()
    f = x.ac / x.c
    for k in "ohlc": x[k] = x[k] * f
    x[["date", "o", "h", "l", "c", "v"]].drop_duplicates("date").to_csv(out, index=False); return "%d 天，%s 起" % (len(x), x.date.iloc[0])


def main():
    for s in ["QQQ", "SPY"] + members():
        try:
            print(s, one(s), flush=True)
        except Exception as e:
            print(s, "失败", e, flush=True)
        time.sleep(1.5)


if __name__ == "__main__":
    main()
