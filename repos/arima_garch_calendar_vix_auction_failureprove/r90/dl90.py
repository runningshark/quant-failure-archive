# -*- coding: utf-8 -*-
"""第九十轮的数据（都不随研究转发）：CBOE 的 VIX 期货每个合约的日线、FRED 的 VIX、10 年和 30 年国债收益率、3 个月国债，美国财政部 Fiscal Data 的历次国债拍卖。用法：py dl90.py"""
import datetime as dt, json, os, time, urllib.request, urllib.error
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); os.makedirs(os.path.join(D, "vx"), exist_ok=True); UA = {"User-Agent": "research-script/1.0"}
def get(u):
    for k in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404): return None
            time.sleep(3 * (k + 1))
    raise RuntimeError(u)
for s in ("VIXCLS", "DGS10", "DGS30", "DTB3"): open(os.path.join(D, s + ".csv"), "wb").write(get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=" + s)); print(s)
rows = []; page = 1
while True:
    j = json.loads(get("https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/od/auctions_query?fields=auction_date,security_type,security_term,reopening,inflation_index_security,floating_rate&filter=security_type:in:(Note,Bond)&sort=auction_date&page%%5Bsize%%5D=1000&page%%5Bnumber%%5D=%d" % page))
    rows += j["data"]
    if page >= j["meta"]["total-pages"]: break
    page += 1
open(os.path.join(D, "auctions.json"), "w").write(json.dumps(rows)); print("auctions", len(rows), rows[0]["auction_date"], rows[-1]["auction_date"])
# VIX 期货：到期日是下个月第三个星期五往前 30 天的星期三（遇到假日会提前，所以前后几天都试）
n = 0
for y in range(2012, 2028):
    for m in range(1, 13):
        ny, nm = (y + (m == 12), m % 12 + 1); fr = [dt.date(ny, nm, d) for d in range(1, 22) if dt.date(ny, nm, d).weekday() == 4][2]; e = fr - dt.timedelta(days=30)
        for k in (0, -1, 1, -2):
            d = e + dt.timedelta(days=k); f = os.path.join(D, "vx", "VX_%s.csv" % d)
            if os.path.exists(f): n += 1; break
            b = get("https://cdn.cboe.com/data/us/futures/market_statistics/historical_data/VX/VX_%s.csv" % d)
            if b: open(f, "wb").write(b); n += 1; break
print("VIX 期货合约", n)
