# -*- coding: utf-8 -*-
"""第十九轮事后的诊断（看完结果才想到的，不算检验，不改判定）。用法：py tools/diagnostics.py（先跑 py verify.py）"""
import json
import math
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.abspath(__file__))
if os.path.basename(ROOT) == "tools":
    ROOT = os.path.dirname(ROOT)
sys.path.insert(0, ROOT)
try:
    import sim19 as Z
    import specs19 as S
except ImportError:
    import sim as Z
    import specs as S

OUT = {}
LINES = []
pc = lambda v, d=2: "n/a" if v != v else "%+.*f%%" % (d, 100 * v)


def say(s=""):
    print(s, flush=True)
    LINES.append(s)


say("== FE：每一笔（做空 30 天，扣成本后）和随手进场 ==")
tr = S.run(S.BY_ID["FE"])
c, _ = S.controls(S.BY_ID["FE"], tr)
X = S.daily()
rows = []
for r, cc in zip(tr.itertuples(), c):
    rows.append(dict(sym=r.sym, day=str(X.days[int(r.sig)].date()), net=float(r.R_net), ctrl=float(cc)))
OUT["FE_trades"] = rows
say("  " + "；".join("%s %s %s（随手 %s）" % (x["sym"][:3], x["day"], pc(x["net"], 1), pc(x["ctrl"], 1)) for x in rows))
for s in ("BTCUSDT", "ETHUSDT"):
    g = [x for x in rows if x["sym"] == s]
    OUT["FE_" + s] = dict(n=len(g), net=float(np.mean([x["net"] for x in g])), ctrl=float(np.mean([x["ctrl"] for x in g])))
    say("  %s %d 笔：每笔 %s，随手进场 %s" % (s, len(g), pc(OUT["FE_" + s]["net"]), pc(OUT["FE_" + s]["ctrl"])))

say("\n== UD1：和“BTC 高于 50 天均线就持有”有多像 ==")
sp = S.BY_ID["UD1"]
B = S.series(sp)
pos = S.positions(sp)
q = np.zeros(B.n)
P = pd.read_csv(os.path.join(ROOT, "data", "coinmetrics_btc_price.csv"), index_col=0, parse_dates=True).PriceUSD
for t, d in enumerate(B.days):
    w = [P.get(d - pd.Timedelta(days=k)) for k in range(50)]
    if all(v == v and v is not None for v in w):
        q[t] = 1.0 if w[0] > math.fsum(w) / 50 else 0.0
agree = float((pos == q).mean())
a, b, t_ = Z.ols_alpha(Z.net_returns(q, B.ret), B.ret)
OUT["UD1_vs_btc_ma50"] = dict(agree=agree, alpha=float(a * 365), t=float(t_), in_market=float(q.mean()))
say("  两条规则同一天的仓位相同的比例 %.0f%%；BTC 50 天均线规则（同样的日子、同样的成本）择时超额 %s（t %.2f），在场 %.0f%%" % (100 * agree, pc(a * 365, 1), t_, 100 * q.mean()))
r = S.evaluate_timing(sp, shifts=False)[0]
OUT["UD1_yearly"] = r["yearly"]

json.dump(S.clean(OUT), open(os.path.join(ROOT, "results", "diagnostics19.json" if os.path.exists(os.path.join(ROOT, "sim19.py")) else "diagnostics.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
open(os.path.join(ROOT, "results", "diagnostics19.txt" if os.path.exists(os.path.join(ROOT, "sim19.py")) else "diagnostics.txt"), "w", encoding="utf-8").write("\n".join(LINES) + "\n")
