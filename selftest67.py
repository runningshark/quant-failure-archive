# -*- coding: utf-8 -*-
"""第六十七轮的自检。用法：py selftest67.py"""
import csv, json, os
import numpy as np, pandas as pd
import ev67 as E, r67 as R
HERE = os.path.dirname(os.path.abspath(__file__)); ok_all = True
def check(name, cond):
    global ok_all; ok_all &= bool(cond); print(("通过 " if cond else "不通过 ") + name, flush=True)
EV = pd.read_pickle(os.path.join(HERE, "results", "events67.pkl")); R.EV = EV
# 1. 事件：用 csv 模块另数一遍
n = 0
for f in os.listdir(os.path.join(HERE, "data", "funding")):
    seen = set()
    for r in csv.DictReader(open(os.path.join(HERE, "data", "funding", f))):
        if r["last_funding_rate"] and float(r["last_funding_rate"]) <= -0.005: seen.add(int(r["calc_time"]) // 60000)
    n += len(seen)
check("事件另数一遍：%d 次，事件表 %d 次" % (n, len(EV)), n == len(EV))
# 2. 24 小时涨幅只用到结算前 1 分钟以前的数据：把 1 分钟线截到 T − 1 分钟再算
rs = np.random.RandomState(67); bad = 0; pick = EV[EV.pump24.notna()].sample(300, random_state=67)
for r in pick.itertuples():
    B = E.bars(r.sym); m = B["t"] < r.t - E.MIN; c = B["c"][m]; t = B["t"][m]
    j0 = len(t) - 1; j1 = np.searchsorted(t, r.t - E.MIN - E.DAY) - 1
    v = c[j0] / c[j1] - 1 if (r.t - E.MIN - t[j0] <= 10 * E.MIN and j1 >= 0 and r.t - E.MIN - E.DAY - t[j1] <= 10 * E.MIN) else np.nan
    bad += not (abs(v - r.pump24) < 1e-12 or (v != v and r.pump24 != r.pump24))
check("24 小时涨幅：截掉结算前 1 分钟以后的数据重算 300 个，不一致 %d 个" % bad, bad == 0)
# 3. 每条规则抽 200 笔，直接从压缩文件和资金费文件重算
for sp in R.SPECS:
    t = pd.read_csv(os.path.join(HERE, "results", "trades67_%s.csv" % sp["id"])); bad = 0
    for r in t.sample(min(200, len(t)), random_state=1).itertuples():
        fs = sorted(f for f in os.listdir(os.path.join(HERE, "data", "m1")) if f.rsplit("_", 1)[0] == r.sym)
        bt, bo = [], []
        for f in fs:
            z = np.load(os.path.join(HERE, "data", "m1", f)); bt += z["t"].tolist(); bo += z["o"].tolist()
        o = dict(zip(bt, bo))
        te = r.t - 60000 if sp["enter"] == "before" else r.t; tx = r.t + sp["hold"]
        byminute = {}                                  # 同一分钟两条记录的，留后一条（和主程序相同，见登记之后的修正说明）
        for row in csv.DictReader(open(os.path.join(HERE, "data", "funding", r.sym + ".csv"))):
            if row["last_funding_rate"]: byminute[int(row["calc_time"]) // 60000 * 60000] = float(row["last_funding_rate"])
        fr = sum(v for ft, v in byminute.items() if (te <= ft if sp["enter"] == "before" else te < ft) and ft < tx)
        net = sp["side"] * (o[tx] / o[te] - 1) - sp["side"] * fr - 0.002
        bad += abs(net - r.net) > 1e-10
    check("%d %s 抽 %d 笔直接从文件重算净收益，不一致 %d 笔" % (sp["no"], sp["id"], min(200, len(t)), bad), bad == 0)
# 4. 聚类 t 用另一种写法
res = json.load(open(os.path.join(HERE, "results", "results67.json"), encoding="utf-8"))
for sp in R.SPECS:
    t = pd.read_csv(os.path.join(HERE, "results", "trades67_%s.csv" % sp["id"])); g = t.sym + "_" + pd.to_datetime(t.t, unit="ms").dt.strftime("%G-%V")
    m = t.net.mean(); s = (t.net - m).groupby(g).sum(); k = len(s); tt = m / (np.sqrt((s ** 2).sum() * k / (k - 1)) / len(t))
    check("%s 聚类 t 另算 %.4f，结果文件 %.4f" % (sp["id"], tt, res[sp["id"]]["all"]["t"]), abs(tt - res[sp["id"]]["all"]["t"]) < 1e-9)
# 5. 安慰剂：把“正常结算时刻”当成事件，结算后开空 5 分钟，平均应该在 −成本 附近
pl = []
for sym in EV.sym.drop_duplicates().sample(80, random_state=5):
    for u in R.normal_times(sym)[:10]:
        x = E.trade(sym, int(u), -1, "after", 5 * E.MIN)
        if x: pl.append(x["gross"])
print("安慰剂：%d 个正常结算时刻，结算后开空 5 分钟，不扣成本每笔 %+.3f%%" % (len(pl), 100 * np.mean(pl)))
print("全部通过" if ok_all else "有不通过的")
