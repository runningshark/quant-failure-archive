# -*- coding: utf-8 -*-
"""
第九轮自检。用法：py selftest.py（约 1 分半钟）
1. 未来函数：把数据截短到某一天，截止日之前每一天的仓位必须和用全部数据算出来的完全一样。
2. 规则重算：不用 pandas，直接读 CSV，用逐天的循环把每个指标的仓位、每天的净收益、累计收益、择时超额重算一遍，必须和程序一致。
3. 平移检验重算：用逐天的循环重算平移之后的择时超额（一个候选全部重算，其余每个抽 40 种平移），必须和程序一致。
4. 安慰剂：把仓位换成和价格无关的随机序列。择时超额的 t 应该以 0 为中心；平移检验的 p 应该大致均匀（p ≤ 0.05 的约占 5%）。
"""
import csv
import math
import os
import subprocess
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = "specs9" if os.path.exists(os.path.join(HERE, "specs9.py")) else "specs"

if len(sys.argv) > 2 and sys.argv[1] == "dump":
    X = __import__(MOD)
    np.savez_compressed(sys.argv[2], n=len(X.IDX), **{s["id"]: X.position(s).values for s in X.SPECS})
    sys.exit(0)

X = __import__(MOD)
G = X.G
ok_all = True


def say(name, ok, detail):
    global ok_all
    ok_all &= bool(ok)
    print("%s  %s：%s" % ("通过" if ok else "没通过", name, detail), flush=True)


# ---------- 1. 未来函数 ----------
for cut in ("2019-06-30", "2023-03-31"):
    tmp = os.path.join(HERE, "_cut.npz")
    subprocess.run([sys.executable, "-W", "ignore", os.path.abspath(__file__), "dump", tmp], check=True, env=dict(os.environ, R9_END=cut))
    z = np.load(tmp)
    n = int(z["n"])
    worst = {s["id"]: float(np.abs(X.position(s).values[:n] - z[s["id"]]).max()) for s in X.SPECS}
    os.remove(tmp)
    say("未来函数（数据截到 %s）" % cut, n < len(X.IDX) and max(worst.values()) == 0.0, "截止日之前 %d 天的仓位，最大差 %s" % (n, worst))


# ---------- 2. 规则重算（不用 pandas）----------
def read(name):
    with open(os.path.join(G.DATA, name), newline="") as f:
        return list(csv.DictReader(f))


num = lambda v: float(v) if v not in ("", None) else None
rows = [r for r in read("coinmetrics_btc.csv") if r["PriceUSD"] != ""]
days = [r["time"][:10] for r in rows]
N = len(days)
col = lambda name: [num(r[name]) for r in rows]
px = col("PriceUSD")


def band(x, top, bottom):
    out, state = [], 1
    for v in x:
        if v is not None:
            if state == 1 and v > top:
                state = 0
            elif state == 0 and v < bottom:
                state = 1
        out.append(state)
    return out


def mean_last(x, i, w):
    if i - w + 1 < 0:
        return None
    seg = x[i - w + 1:i + 1]
    return None if any(v is None for v in seg) else sum(seg) / w


def signal(kind):
    if kind == "mvrv":
        return band(col("CapMVRVCur"), 3.5, 1.0)
    if kind == "exbal":
        x = col("SplyExNtv")
        return [1 if i >= 30 and x[i] is not None and x[i - 30] is not None and x[i] < x[i - 30] else 0 for i in range(N)]
    if kind in ("addr", "hash"):
        x = col("AdrActCnt" if kind == "addr" else "HashRate")
        fast, slow = (30, 365) if kind == "addr" else (30, 60)
        out = []
        for i in range(N):
            f, s = mean_last(x, i, fast), mean_last(x, i, slow)
            out.append(1 if f is not None and s is not None and (f > s if kind == "addr" else f >= s) else 0)
        return out
    if kind == "puell":
        x = col("IssTotUSD")
        pu = []
        for i in range(N):
            m = mean_last(x, i, 365)
            pu.append(x[i] / m if m is not None and x[i] is not None else None)
        return band(pu, 4.0, 0.5)
    raise ValueError(kind)


def loop_alpha(net, r):
    n = len(net)
    mn, mr = sum(net) / n, sum(r) / n
    cov = sum((a - mn) * (b - mr) for a, b in zip(net, r)) / n
    var = sum((b - mr) ** 2 for b in r) / n
    return mn - cov / var * mr


LOOP = {}
bad = []
for spec in X.SPECS:
    sig = signal(spec["kind"])
    pos = [0] + sig[:-1]                                     # 第 t 天收盘时的仓位只用到第 t−1 天的指标
    i0 = next(i for i, d in enumerate(days) if d >= spec["start"])
    net, rr, eq = [], [], 1.0
    for i in range(i0, N):
        held = pos[i - 1]
        r = px[i] / px[i - 1] - 1.0
        x = held * r - G.COST * abs(pos[i] - held)
        net.append(x)
        rr.append(r)
        eq *= 1.0 + x
    LOOP[spec["id"]] = (pos[i0:], rr)
    res, _ = X.evaluate(spec)
    _, epos, _ = X.run(spec)
    d_pos = int(sum(1 for a, b in zip(pos[i0:], epos.values) if a != b))
    d_tot = abs((eq - 1.0) / res["total"] - 1.0)
    d_alpha = abs(loop_alpha(net, rr) * 365 - res["stats"]["all"]["alpha"])
    sw = sum(1 for i in range(i0, N) if pos[i] != pos[i - 1])
    if d_pos or d_tot > 1e-9 or d_alpha > 1e-9 or sw != res["switches"]:
        bad.append((spec["id"], d_pos, d_tot, d_alpha, sw, res["switches"]))
say("规则重算", not bad, "%d 个候选，仓位逐天比较、累计收益、择时超额、进出次数，不一致的 %d 个 %s" % (len(X.SPECS), len(bad), bad if bad else ""))


# ---------- 3. 平移检验重算 ----------
def loop_shift_alpha(p, r, k):
    n = len(p)
    q = p[n - k:] + p[:n - k]                                # 仓位整体往后挪 k 天，尾巴接到开头
    net = [0.0] * n
    net[0] = -G.COST * abs(q[0])
    for i in range(1, n):
        net[i] = q[i - 1] * r[i] - G.COST * abs(q[i] - q[i - 1])
    return loop_alpha(net, r)


full_id = min(X.SPECS, key=lambda s: len(LOOP[s["id"]][0]))["id"]
bad, detail = [], []
for spec in X.SPECS:
    _, epos, er = X.run(spec)
    pv, nk, real, al = G.shift_test(epos, er, full=True)
    p, r = LOOP[spec["id"]]
    n = len(p)
    ks = list(range(180, n - 180 + 1))
    pick = ks if spec["id"] == full_id else ks[::max(1, len(ks) // 40)]
    worst = max(abs(loop_shift_alpha(p, r, k) - al[k - 180]) for k in pick)
    msg = "%s 抽 %d 种，最大差 %.1e" % (spec["id"], len(pick), worst)
    if spec["id"] == full_id:
        lr = loop_shift_alpha(p, r, 0)
        lp = (sum(1 for k in ks if loop_shift_alpha(p, r, k) >= lr) + 1.0) / (len(ks) + 1.0)
        msg = "%s 全部 %d 种，最大差 %.1e，p 重算 %.4f 对 %.4f" % (spec["id"], len(ks), worst, lp, pv)
        if abs(lp - pv) > 1e-12:
            bad.append((spec["id"], lp, pv))
    if worst > 1e-12 or nk != len(ks):
        bad.append((spec["id"], worst))
    detail.append(msg)
say("平移检验重算", not bad, "；".join(detail))

# ---------- 4. 安慰剂 ----------
rng = np.random.default_rng(20261127)
m = X.IDX >= pd.Timestamp("2012-01-01")
r = X.RET[m]


def random_pos(mean_in, mean_out):
    """和价格无关的随机仓位：满仓平均持续 mean_in 天，空仓平均持续 mean_out 天。"""
    u = rng.random(len(r))
    out, state = np.zeros(len(r)), 1.0 if rng.random() < mean_in / (mean_in + mean_out) else 0.0
    for i in range(len(r)):
        if u[i] < (1.0 / mean_in if state == 1.0 else 1.0 / mean_out):
            state = 1.0 - state
        out[i] = state
    return pd.Series(out, index=r.index)


for label, mi, mo, lim in (("换仓频繁（满仓平均 60 天、空仓平均 30 天）", 60, 30, 1.5), ("换仓很少（满仓平均 900 天、空仓平均 450 天）", 900, 450, 2.5)):
    ts = []
    while len(ts) < 200:
        pos = random_pos(mi, mo)
        if 0.0 < pos.mean() < 1.0:
            ts.append(X.timing(G.net_returns(pos, r), r)["t"])
    ts = np.array(ts)
    say("安慰剂 · t 值，%s，200 次" % label, abs(ts.mean()) < 0.35 and ts.std() < lim,
        "t 平均 %.2f，标准差 %.2f，|t| ≥ 2 的占 %.0f%%（没有任何信息的时候应该是 5%% 左右；超过说明 t 值高估了把握）" % (ts.mean(), ts.std(), 100 * (np.abs(ts) >= 2).mean()))
ps = []
while len(ps) < 60:
    pos = random_pos(*((60, 30) if len(ps) % 2 else (900, 450)))
    if 0.0 < pos.mean() < 1.0:
        ps.append(G.shift_test(pos, r)[0])
ps = np.array(ps)
say("安慰剂 · 平移检验，60 次", 0.35 < ps.mean() < 0.65 and (ps <= 0.05).mean() <= 0.15, "p 平均 %.2f，p ≤ 0.05 的占 %.0f%%，最小 %.3f" % (ps.mean(), 100 * (ps <= 0.05).mean(), ps.min()))

print("全部通过" if ok_all else "有没通过的项")
sys.exit(0 if ok_all else 1)
