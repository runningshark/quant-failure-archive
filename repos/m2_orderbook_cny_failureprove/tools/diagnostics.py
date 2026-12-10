# -*- coding: utf-8 -*-
"""第十八轮事后的诊断（看完结果才想到的，不算检验，不改判定）。用法：py tools/diagnostics.py（先跑 py verify.py；约 1 分钟）"""
import datetime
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
    import sim18 as Z
    import specs18 as S
except ImportError:
    import sim as Z
    import specs as S

OUT = {}
LINES = []
pc = lambda v, d=2: "n/a" if v != v else "%+.*f%%" % (d, 100 * v)


def say(s=""):
    print(s, flush=True)
    LINES.append(s)


# ---------- FS1：结算前后每一小时的涨跌 ----------
say("== FS1：上一次费率 ≥ 0.05% 的结算，前后每一根 1 小时 K 线的平均涨跌（不扣成本；做多的方向） ==")
H = S.hourly()
tr = S.run(S.BY_ID["FS1"])
prof = {k: [] for k in range(-3, 3)}
base = []
for s, T in zip(tr.sym, tr["T"]):
    T = int(T)
    for k in range(-3, 3):
        t0 = T + k * Z.H1
        if t0 in H.o[s] and t0 in H.c[s]:
            prof[k].append(H.c[s][t0] / H.o[s][t0] - 1.0)
OUT["FS1_profile"] = {str(k): dict(n=len(v), mean=float(np.mean(v)), t=float(np.mean(v) / (np.std(v, ddof=1) / math.sqrt(len(v))))) for k, v in prof.items()}
say("  " + "；".join("H%+d 小时那根 %s（t %.2f）" % (k, pc(OUT["FS1_profile"][str(k)]["mean"], 3), OUT["FS1_profile"][str(k)]["t"]) for k in range(-3, 3)))
# 同一时刻常有好几个币一起结算：先按结算时刻平均，再把每个时刻当成一个观测算 t
byT = {}
for s, T in zip(tr.sym, tr["T"]):
    t0 = int(T)
    if t0 in H.o[s] and t0 in H.c[s]:
        byT.setdefault(t0, []).append(H.c[s][t0] / H.o[s][t0] - 1.0)
v = np.array([np.mean(x) for x in byT.values()])
OUT["FS1_h0_by_time"] = dict(n_times=int(len(v)), mean=float(v.mean()), t=float(v.mean() / (v.std(ddof=1) / math.sqrt(len(v)))))
say("  结算开始的那 1 小时按结算时刻先平均（%d 个时刻）：%s，t %.2f" % (len(v), pc(v.mean(), 3), OUT["FS1_h0_by_time"]["t"]))
# 同样的币、同样的日子里所有小时的平均（做对比）
allh = []
for s in sorted(set(tr.sym)):
    days = set(pd.to_datetime(tr[tr.sym == s]["T"], unit="ms").dt.normalize())
    for t in H.t[s]:
        if pd.Timestamp(t // Z.DAY_MS * Z.DAY_MS, unit="ms") in days:
            allh.append(H.c[s][t] / H.o[s][t] - 1.0)
OUT["FS1_same_days_hour_mean"] = float(np.mean(allh))
say("  同样的币、同样的日子里所有小时的平均 %s（%d 根）" % (pc(np.mean(allh), 3), len(allh)))
tr["year"] = pd.to_datetime(tr.t_e, unit="ms").dt.year
OUT["FS1_px_by_year"] = {int(y): dict(n=int(len(g)), px=float(g.R_px.mean()), fund=float(g.fund.mean())) for y, g in tr.groupby("year")}
say("  分年（笔数，价格部分 / 收到的资金费）：" + "  ".join("%d %d %s / %s" % (y, v["n"], pc(v["px"], 3), pc(v["fund"], 3)) for y, v in OUT["FS1_px_by_year"].items()))

# ---------- CNY：每年春节前 14 天 BTC 的涨跌 ----------
say("\n== CNY：每年春节前 14 天（前第 14 天到前 1 天）BTC 的涨跌（Coin Metrics 价格） ==")
B = S.series(S.BY_ID["CNY"])
px = pd.Series(B.P, index=B.days)
rows = []
for c in Z.load_cny():
    a, b = pd.Timestamp(c) - pd.Timedelta(days=15), pd.Timestamp(c) - pd.Timedelta(days=1)
    if a in px.index and b in px.index:
        rows.append((str(c), float(px[b] / px[a] - 1.0)))
OUT["CNY_windows"] = rows
up = sum(1 for _, r in rows if r > 0)
say("  " + "  ".join("%s %s" % (d[:4], pc(r, 1)) for d, r in rows))
say("  14 年里涨 %d 年、跌 %d 年；平均 %s，中位数 %s" % (up, len(rows) - up, pc(np.mean([r for _, r in rows]), 1), pc(np.median([r for _, r in rows]), 1)))
# 同一年里其他 14 天窗口的平均（年化），做对比
ret = pd.Series(B.ret, index=B.days)
OUT["CNY_all_days_mean_annual"] = float(ret.mean() * 365)

# ---------- OB1：失衡和下一天涨跌的相关 ----------
say("\n== OB1、OB2：订单簿失衡和之后涨跌的关系 ==")
Bs = S.series(S.BY_ID["OB1"])
I = Z.load_book(Bs.days)["BTCUSDT"]
for lv in (1, 2, 5):
    x = I[lv][:-1]
    y = Bs.ret[1:]
    k = np.isfinite(x) & np.isfinite(y)
    rx, ry = pd.Series(x[k]).rank(), pd.Series(y[k]).rank()
    ic = float(rx.corr(ry))
    OUT["OB1_ic_%d" % lv] = dict(ic=ic, n=int(k.sum()), t=float(ic * math.sqrt((k.sum() - 2) / (1 - ic * ic))))
    say("  %d%% 以内：当天的失衡和第二天 BTC 涨跌的排名相关 %.3f（%d 天，t %.2f）" % (lv, ic, k.sum(), OUT["OB1_ic_%d" % lv]["t"]))
r = S.evaluate_timing(S.BY_ID["OB1"], shifts=False)[0]
OUT["OB1_zero_cost"] = r["other"]["零成本"]
say("  OB1 零成本的择时超额 %s（t %.2f）；进出 %d 次，按每次 0.10%% 算一年的成本大约 %s" % (
    pc(r["other"]["零成本"]["alpha"], 1), r["other"]["零成本"]["t"], r["switches"], pc(r["switches"] * 0.001 / (Bs.n / 365.0), 1)))

# ---------- M4：进出的日子 ----------
say("\n== M4：进出的日子 ==")
r = S.evaluate_timing(S.BY_ID["M4"], shifts=False)[0]
OUT["M4_trades"] = r["trades"]
say("  " + "；".join("%s %s（%.0f 美元）" % (t["day"], "买" if t["to"] == 1 else "卖", t["price"]) for t in r["trades"]))
OUT["M4_yearly"] = {k: v for k, v in r["yearly"].items() if k in (2022, 2023, 2024)}
say("  2022–2024 年（规则 / 一直持有）：" + "  ".join("%s %s / %s" % (y, pc(v["rule"], 0), pc(v["hold"], 0)) for y, v in OUT["M4_yearly"].items()))

# ---------- B1：每笔 ----------
say("\n== B1：36 笔的分布 ==")
tb = S.run(S.BY_ID["B1"])
cb, _ = S.controls(S.BY_ID["B1"], tb)
OUT["B1_median"] = float(np.median(tb.R_net))
OUT["B1_win"] = float((tb.R_net > 0).mean())
say("  每笔扣成本后的中位数 %s，胜率 %.0f%%；随手进场每笔平均 %s" % (pc(np.median(tb.R_net)), 100 * (tb.R_net > 0).mean(), pc(np.nanmean(cb))))

json.dump(S.clean(OUT), open(os.path.join(ROOT, "results", "diagnostics18.json" if os.path.exists(os.path.join(ROOT, "sim18.py")) else "diagnostics.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
open(os.path.join(ROOT, "results", "diagnostics18.txt" if os.path.exists(os.path.join(ROOT, "sim18.py")) else "diagnostics.txt"), "w", encoding="utf-8").write("\n".join(LINES) + "\n")
