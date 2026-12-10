# -*- coding: utf-8 -*-
"""
登记之外的诊断（看了结果之后才算的，不参与判定）。用法：py tools/diagnostics.py
1. 起点往后挪（2014、2015、2016、2017、2018 年 1 月 1 日起，状态型规则从起点满仓开始）：择时超额、t、平移检验 p。
2. 按时期拿掉一段（2013–2015、2016–2019、2020–2022、2023–2026）再回归（仓位不变）。
"""
import json
import os
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import sim as Z       # noqa: E402
import specs as S     # noqa: E402

out, lines = {}, []


def say(s):
    print(s, flush=True)
    lines.append(s)


say("1. 起点往后挪")
res = {}
for sp in S.SPECS:
    rr = []
    for st in ("2014-01-01", "2015-01-01", "2016-01-01", "2017-01-01", "2018-01-01"):
        Z.START = pd.Timestamp(st)
        S._C.clear()
        B = S.btc()
        q = S.positions(sp)
        r = B.ret[B.i0:]
        a, b, t = Z.ols_alpha(Z.net_returns(q, r), r)
        p, n = Z.shift_test(q, r, seasonal=sp["kind"] in S.SEASONAL)
        rr.append(dict(start=st, alpha=float(a * 365), t=float(t), p=float(p)))
    res[sp["id"]] = rr
    say("   %s：" % sp["id"] + "；".join("%s 起 %+.1f%%（t %.2f，p %.4f）" % (x["start"][:4], 100 * x["alpha"], x["t"], x["p"]) for x in rr))
out["start_dates"] = res
Z.START = pd.Timestamp("2013-01-01")
S._C.clear()
B = S.btc()
days = Z.period_days(B)
ret = B.ret[B.i0:]

say("2. 拿掉一段时期再回归（仓位不变）")
res = {}
for sp in S.SPECS:
    net = Z.net_returns(S.positions(sp), ret)
    rr = []
    for lab, a, b in (("2013–2015", 2013, 2015), ("2016–2019", 2016, 2019), ("2020–2022", 2020, 2022), ("2023–2026", 2023, 2026)):
        m = ~((days.year >= a) & (days.year <= b))
        al, be, t = Z.ols_alpha(net[m], ret[m])
        rr.append(dict(drop=lab, alpha=float(al * 365), t=float(t)))
    res[sp["id"]] = rr
    say("   %s：" % sp["id"] + "；".join("拿掉 %s %+.1f%%（t %.2f）" % (x["drop"], 100 * x["alpha"], x["t"]) for x in rr))
out["leave_out"] = res
json.dump(S.clean(out), open(os.path.join(ROOT, "results", "diagnostics.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open(os.path.join(ROOT, "results", "diagnostics.txt"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
