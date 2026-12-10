# -*- coding: utf-8 -*-
"""第一百一十轮自检：从每个合约的原始下载文件（data/raw/*.json）用直白写法另算 2025-12-02 那一批的每条腿和期末净值、资金费。"""
import json, os, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data", "raw"); R = json.load(open(os.path.join(HERE, "results110.json"), encoding="utf-8"))["A"]; bad = 0
def ok(c, m):
    global bad; bad += not c; print(("通过 " if c else "没通过 ") + m)
day = lambda ms: dt.datetime.utcfromtimestamp((ms if ms < 1e14 else ms // 1000) / 1000).strftime("%Y-%m-%d")
nav = 100.0; fund = 0.0
for coin in R["universe_mine"]:
    j = json.load(open(os.path.join(D, coin + "USDT.json"))); c = {day(r[0]): r[1] for r in j["k"]}
    p0, p1 = c["2025-12-01"], c["2026-12-01"]; pnl = 5 * (1 - p1 / p0); nav += pnl
    f = 0.0
    for t, rate in j["f"]:
        d = dt.datetime.utcfromtimestamp((round(t / 60000) - 1) * 60).strftime("%Y-%m-%d")          # 00:00 那一笔算前一天
        if "2025-12-02" <= d <= "2026-11-30":
            prev = (dt.date.fromisoformat(d) - dt.timedelta(days=1)).isoformat(); f += 5 * c[prev] / p0 * rate
    fund += f
    ok(abs(pnl - R["legs"][coin]["pnl"]) < 1e-9 and abs(f - R["legs"][coin]["funding"]) < 1e-6, "%s 价格盈亏 %.3f 资金费 %.3f" % (coin, pnl, f))
ok(abs(nav - R["nav_price_only"]) < 1e-9 and abs(fund - R["funding_total"]) < 1e-5, "期末净值 %.2f（只算价格），资金费合计 %.2f" % (nav, fund))
print("自检：" + ("全部通过" if not bad else "有 %d 项没通过" % bad))
