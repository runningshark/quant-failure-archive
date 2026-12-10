# -*- coding: utf-8 -*-
"""复现第 179–191、193、195–200 条。用法：py verify.py [50 51 52 53 54 55]（不写就全做）
第 50、52、53、55 轮从 data/ 里的数据重算；第 51 轮没有逐笔成交，用 results/weeks51_*.csv（每周的收益）重算主要统计；
第 54 轮需要纳斯达克指数，先运行 py dl_data.py，没有就跳过。结果写到 results/output.txt。"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
EXP = json.load(open(os.path.join(HERE, "results", "expected.json"), encoding="utf-8"))
WHICH = [int(x) for x in sys.argv[1:]] or [50, 51, 52, 53, 54, 55]
L, good = [], True
def close(a, b): return abs(a - b) <= 1e-9 + 1e-9 * abs(b)
def note(rd, i, ok, text):
    global good
    good &= bool(ok); L.append("第 %d 轮 %s（合集第 %d 条）：%s；%s" % (rd, i, EXP[i]["no"], text, "和归档一致" if ok else "和归档不一致")); print(L[-1], flush=True)
if 50 in WHICH:
    import specs50 as X
    for sp in X.SPECS:
        res, _ = X.evaluate(sp); e = EXP[sp["id"]]
        ok = res["verdict"] == e["verdict"] and close(res["all"]["mean"], e["all"]["mean"]) and close(res["edge"]["mean"], e["edge"]["mean"]) and res["all"]["n"] == e["all"]["n"]
        note(50, sp["id"], ok, "%s，%d 笔，每笔净 R %+.3f，和随手进场比 %+.3f" % (res["verdict"], res["all"]["n"], res["all"]["mean"], res["edge"]["mean"]))
if 51 in WHICH:
    import r51 as O
    for sp in O.SPECS:
        w = pd.read_csv(os.path.join(HERE, "results", "weeks51_%s.csv" % sp["id"]), index_col=0, parse_dates=True)
        full = pd.date_range(w.index[0], w.index[-1], freq="7D"); r = w.r.reindex(full).fillna(0.0)
        und = pd.read_csv(os.path.join(HERE, "results", "underlying51_%s.csv" % sp["cur"]), index_col=0, parse_dates=True).iloc[:, 0].reindex(full)
        s = O.st3(r, und); e = EXP[sp["id"]]
        ok = close(s["all"]["alpha"], e["stats"]["all"]["alpha"]) and close(s["all"]["t"], e["stats"]["all"]["t"])
        note(51, sp["id"], ok, "%s（归档时的判定），超额每年 %+.1f%%，t %.2f" % (e["verdict"], 100 * s["all"]["alpha"], s["all"]["t"]))
for rd, mod in ((52, "r52"), (53, "r53")):
    if rd in WHICH:
        R = __import__(mod); import ev as E
        for sp in R.SPECS:
            if rd == 52:
                last, other = R.fridays(); o = E.judge(R.run(sp, last), R.run(sp, other), R.HURDLE)
            else:
                d = R.dates(sp["series"]); o = E.judge(R.run(sp, d), R.run(sp, R.control_days(d, sorted({t.dayofweek for t in d}))), R.HURDLE)
            e = EXP[sp["id"]]
            note(rd, sp["id"], o["verdict"] == e["verdict"] and close(o["mean"], e["mean"]) and close(o["vs_ctl"], e["vs_ctl"]), "%s，%d 次，每次净 %+.2f%%，比对照日多 %+.2f%%" % (o["verdict"], o["n"], 100 * o["mean"], 100 * o["vs_ctl"]))
if 54 in WHICH:
    if not os.path.exists(os.path.join(HERE, "data", "NASDAQCOM.csv")):
        L.append("第 54 轮：没有 data/NASDAQCOM.csv，跳过（先运行 py dl_data.py）"); print(L[-1])
    else:
        import r54 as N
        for sp in N.SPECS:
            dec, ret = N.positions(sp["kind"]); o = N.stats(dec, ret, N.COST, pd.Timestamp(sp["split"])); e = EXP[sp["id"]]
            ok = abs(o["alpha"] - e["alpha"]) < 2e-3 and abs(o["t"] - e["t"]) < 0.02
            note(54, sp["id"], ok, "%s（归档时的判定），择时超额每年 %+.1f%%，t %.2f（FRED 的数据会有小的修订，容差 0.2 个百分点）" % (e["verdict"], 100 * o["alpha"], o["t"]))
if 55 in WHICH:
    import r55 as C
    for sp in C.SPECS:
        o = C.stats(C.trades(sp["coin"]), sp["gate"]); e = EXP[sp["id"]]
        note(55, sp["id"], o["verdict"] == e["verdict"] and close(o["ann_excess"], e["ann_excess"]) and close(o["t"], e["t"]), "%s，每年比国债多 %+.2f%%，t %.2f" % (o["verdict"], 100 * o["ann_excess"], o["t"]))
L.append("复现结果：" + ("全部和归档一致" if good else "有不一致"))
print(L[-1]); open(os.path.join(HERE, "results", "output.txt"), "w", encoding="utf-8").write("\n".join(L) + "\n"); sys.exit(0 if good else 1)
