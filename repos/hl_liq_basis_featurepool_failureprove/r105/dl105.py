# -*- coding: utf-8 -*-
"""第一百零五轮数据：币安 Vision 现货 BTCUSDT/ETHUSDT 日线、U 本位季度交割合约日线；Ken French 日度 RF（不随研究转发）。
用法：python dl105.py"""
import io, os, re, zipfile, urllib.request, urllib.error
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); os.makedirs(D, exist_ok=True)
V = "https://data.binance.vision/data/"
MONTHS = [str(p) for p in pd.period_range("2020-12", "2026-11", freq="M")]


def get(url):
    try:
        return urllib.request.urlopen(url, timeout=120).read()
    except urllib.error.HTTPError as e:
        if e.code == 404: return None
        raise


def kl(path, sym):
    parts = []
    for m in MONTHS:
        b = get(V + "%s/monthly/klines/%s/1d/%s-1d-%s.zip" % (path, sym, sym, m))
        if b is None: continue
        z = zipfile.ZipFile(io.BytesIO(b)); t = z.read(z.namelist()[0]).decode().strip().splitlines()
        if not t[0][0].isdigit(): t = t[1:]
        parts += [l.split(",")[:5] for l in t]
    x = pd.DataFrame(parts, columns=["t", "o", "h", "l", "c"]); x["t"] = x.t.astype("int64"); x.loc[x.t > 1e14, "t"] //= 1000
    x["date"] = pd.to_datetime(x.t, unit="ms").dt.strftime("%Y-%m-%d"); return x[["date", "c"]].drop_duplicates("date").sort_values("date")


def quarterlies(coin):
    t = get("https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix=data/futures/um/monthly/klines/%sUSDT_&delimiter=/" % coin).decode()
    return sorted(set(re.findall(r"klines/(%sUSDT_\d{6})/</Prefix>" % coin, t)))


def main():
    for coin in ["BTC", "ETH"]:
        if os.path.exists(os.path.join(D, "fut_%s.csv" % coin)): print(coin, "已有，跳过"); continue
        kl("spot", coin + "USDT").to_csv(os.path.join(D, "spot_%s.csv" % coin), index=False); print(coin, "现货", flush=True)
        rows = []
        for s in quarterlies(coin):
            x = kl("futures/um", s); x["contract"] = s; rows.append(x); print(s, len(x), flush=True)
        pd.concat(rows).to_csv(os.path.join(D, "fut_%s.csv" % coin), index=False)
    z = zipfile.ZipFile(io.BytesIO(get("https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip")))
    t = z.read(z.namelist()[0]).decode("latin-1").splitlines(); rows = [l.split(",") for l in t if re.match(r"^\s*\d{8},", l)]
    rf = pd.DataFrame({"date": [pd.Timestamp(r[0].strip()).strftime("%Y-%m-%d") for r in rows], "rf": [float(r[4]) / 100 for r in rows]})
    rf.to_csv(os.path.join(D, "rf_daily.csv"), index=False); print("RF", rf.date.iloc[-1])


if __name__ == "__main__":
    main()
