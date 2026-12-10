# -*- coding: utf-8 -*-
"""第二十轮登记之外的诊断（事后看的，不参与判定）。用法：py diagnostics20.py（公开包里是 py tools/diagnostics.py）"""
import datetime
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE if os.path.exists(os.path.join(HERE, "sim20.py")) or os.path.exists(os.path.join(HERE, "sim.py")) else os.path.dirname(HERE)
sys.path.insert(0, ROOT)
if os.path.exists(os.path.join(ROOT, "sim20.py")):
    import sim20 as Z
    import specs20 as X
    OUTN = "diagnostics20"
else:
    import sim as Z
    import specs as X
    OUTN = "diagnostics"

out = {}
# OI1 分币种
sp = X.BY_ID["OI1"]
tr = X.run(sp)
c, n = X.controls(sp, tr)
tr["ctrl"] = c
out["OI1_by_symbol"] = {s: dict(n=int(len(g)), net=float(g.R_net.mean()), gross=float(g.R_gross.mean()), ctrl=float(np.nanmean(g.ctrl)),
                                edge=float(np.nanmean(g.R_gross - g.ctrl))) for s, g in tr.groupby("sym")}

# 择时：不扣成本的超额，全样本 / 训练段 / 验证段
B = X.series(X.BY_ID["DOW1"])
m = np.asarray(B.days < Z.SPLIT_CM)


def gross(q):
    net = Z.net_returns(q, B.ret, 0.0)
    a = [Z.ols_alpha(net[k], B.ret[k]) for k in (slice(None), m, ~m)]
    return dict(all=a[0][0] * 365, t=a[0][2], train=a[1][0] * 365, t_train=a[1][2], test=a[2][0] * 365, t_test=a[2][2])


out["DOW_gross"] = {X.WEEKDAY[w]: gross(X.positions(X.BY_ID["DOW1"], B, wd=(w,))) for w in range(7)}
out["MOON_gross"] = gross(X.positions(X.BY_ID["MOON1"], B))
out["TOM_gross"] = gross(X.positions(X.BY_ID["TOM1"], B))

# 月初前后每一天 BTC 的平均涨跌（年化，不扣成本）
days = [d.date() for d in B.days]
off = {}
for i, d in enumerate(days):
    nxt = d + datetime.timedelta(days=1)
    first = d.replace(day=1)
    if d.day <= 7:
        o = d.day
    else:
        nm = (first + datetime.timedelta(days=32)).replace(day=1)
        o = -((nm - d).days)
        if o < -5:
            continue
    off.setdefault(o, []).append(B.ret[i])
allm = float(np.nanmean(B.ret))
out["TOM_by_day"] = {str(k): dict(n=len(v), mean=float(np.mean(v)) * 365) for k, v in sorted(off.items())}
out["BTC_all_days_mean"] = allm * 365

# 月相：新月窗口和满月窗口里 BTC 的年化涨跌，每年谁高
H = X.held(X.BY_ID["MOON1"], B)
inw = np.array([d in H for d in days])
yrs = {}
for i, d in enumerate(days):
    yrs.setdefault(d.year, [[], []])[0 if inw[i] else 1].append(B.ret[i])
out["MOON_in_out"] = dict(new=float(np.nanmean(B.ret[inw])) * 365, full=float(np.nanmean(B.ret[~inw])) * 365,
                          years_new_higher=int(sum(1 for y, (a, b) in yrs.items() if np.mean(a) > np.mean(b))), years=len(yrs))

R = os.path.join(ROOT, "results")
json.dump(out, open(os.path.join(R, OUTN + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
pc = lambda v: "%+.2f%%" % (100 * v)
L = ["OI1 分币种：" + "；".join("%s %d 笔，每笔净 %s，随手进场 %s，超出 %s" % (s, v["n"], pc(v["net"]), pc(v["ctrl"]), pc(v["edge"])) for s, v in out["OI1_by_symbol"].items()),
     "每一天单独持有、不扣成本的择时超额（全样本 t / 训练段 / 验证段）：" + "；".join("%s %s（t %.2f）/ %s（%.2f）/ %s（%.2f）" % (
         k, pc(v["all"]), v["t"], pc(v["train"]), v["t_train"], pc(v["test"]), v["t_test"]) for k, v in out["DOW_gross"].items()),
     "MOON1 不扣成本：%s（t %.2f），训练段 %s、验证段 %s；新月前后 15 天 BTC 年化 %s，其余日子 %s；%d 年里新月窗口高的 %d 年" % (
         pc(out["MOON_gross"]["all"]), out["MOON_gross"]["t"], pc(out["MOON_gross"]["train"]), pc(out["MOON_gross"]["test"]),
         pc(out["MOON_in_out"]["new"]), pc(out["MOON_in_out"]["full"]), out["MOON_in_out"]["years"], out["MOON_in_out"]["years_new_higher"]),
     "TOM1 不扣成本：%s（t %.2f），训练段 %s、验证段 %s" % (pc(out["TOM_gross"]["all"]), out["TOM_gross"]["t"], pc(out["TOM_gross"]["train"]), pc(out["TOM_gross"]["test"])),
     "月末、月初每一天 BTC 的年化涨跌（所有日子 %s）：" % pc(out["BTC_all_days_mean"]) + "；".join("%s %s" % (k, pc(v["mean"])) for k, v in out["TOM_by_day"].items())]
open(os.path.join(R, OUTN + ".txt"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("\n".join(L))
