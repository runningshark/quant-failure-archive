# -*- coding: utf-8 -*-
"""第一百一十九轮：MQL5 代码库全量翻查第 1 批，13 个 EA。规则见 登记.md。用法：python r119.py"""
import json
import numpy as np, pandas as pd
from eng import *

SEED = 119


def stopsP(P, slp, tpp, trp):
    def f(j, d, e):
        p = P[j]
        return (e - d * slp * p) if slp else 0.0, (e + d * tpp * p) if tpp else 0.0, (trp * p) if trp else 0.0
    return f


def at_open(cond):
    """第 j 根开盘时就能判断的条件 → 放到 j−1 位置（run_book 在 j 开盘进）。"""
    return np.r_[cond[1:], False]


def F01(D, c):
    B = bars(D, 5 * MIN); P = atr(B, 14) / PTS["M5"]; v = bulls(B, 5) + bears(B, 5)
    ent = np.where(v > 0, 1, np.where(v < 0, -1, 0)); ent[:30] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 45, 150, 15), 1, c, "F01_RobotPowerM5", "M5")


def F02(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Hh, O = B["h"], B["o"]
    up = (O > sh(Hh)) & (sh(Hh) > sh(Hh, 2)) & (sh(Hh, 2) > sh(Hh, 3)) & (O > sh(O)) & (sh(O) > sh(O, 2)) & (sh(O, 2) > sh(O, 3))
    # 源码：High[0]<High[1] 在新 K 线第一笔时 High[0]=开盘价；做空对称用 Low 没有出现，照源码就是 开盘 < 上一根最高（High 比较）
    dn = (O < sh(Hh)) & (sh(Hh) < sh(Hh, 2)) & (sh(Hh, 2) < sh(Hh, 3)) & (O < sh(O)) & (sh(O) < sh(O, 2)) & (sh(O, 2) < sh(O, 3))
    ent = np.where(at_open(up), 1, np.where(at_open(dn), -1, 0))
    def st(j, d, e): return 0.0, 0.0, 30 * P[j]
    return run_book(D, B, ent, np.zeros_like(ent), st, 1, c, "F02_OpenTiks", "H1")


def F03(D, c):
    B = bars(D, H); a6 = atr(B, 6); f, s = sma(B["c"], 4), sma(B["c"], 12)
    xu = (f > s) & (sh(f) <= sh(s)); xd = (f < s) & (sh(f) >= sh(s))
    ent = np.where(xu, 1, np.where(xd, -1, 0)); ex = np.where(xd, 1, np.where(xu, -1, 0))
    def st(j, d, e): return e - d * a6[j], 0.0, 0.0
    return run_book(D, B, ent, ex, st, 0, c, "F03_CrossMA", "H1")


def F04(D, c):
    """每个服务器日结束挂两张限价单，有效一天。"""
    o, h, l = D["o"], D["h"], D["l"]; Bd = bars(D, DAY, SRV); Bh = bars(D, H); P = atr(Bh, 14) / PTS["H1"]
    out = []
    for k in range(2, len(Bd["t"]) - 1):
        s0 = Bd["first"][k]; s1 = Bd["first"][k + 1] if k + 1 < len(Bd["t"]) else len(o)   # 第 k 天整天挂单
        C, R = Bd["c"][k - 2], Bd["h"][k - 2] - Bd["l"][k - 2]                               # 第 k−1 天结束时的 bar[1] = 第 k−2 天
        jh = np.searchsorted(Bh["t"], D["t"][s0], side="right") - 2                           # 最近已收盘 1 小时 K 线
        if jh < 0 or not np.isfinite(P[jh]) or R <= 0: continue
        p = P[jh]
        for d, L in ((-1, C + 0.55 * R), (1, C - 0.55 * R)):
            seg = slice(s0, s1)
            hit = np.flatnonzero(h[seg] >= L) if d < 0 else np.flatnonzero(l[seg] <= L)
            if not len(hit): continue
            m0 = s0 + hit[0]; e = max(L, o[m0]) if d < 0 else min(L, o[m0])
            sl, tp = e - d * 40 * p, e + d * 20 * p
            m, px, why = sim(o, h, l, m0, s1, d, e, sl, tp, 0.0, 0, True)
            out.append(rec(D, "F04_Stoch_limits", c, "H1", m0, m, d, e, px, why, fin=MAKER, tp_maker=True))
    return out


def F05(D, c):
    B = bars(D, H); a = sma(B["c"], 3); b = lwma(price(B, 4), 13)
    xu = (sh(a) <= b) & (a > b); xd = (sh(a) >= b) & (a < b)
    ent = np.where(xu, 1, np.where(xd, -1, 0)); ex = np.where(xd, 1, np.where(xu, -1, 0))
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "F05_MA_Cross", "H1")


def F06(D, c):
    B = bars(D, 30 * MIN); mid, up, lo = bands(B["c"], 20, 2.0)
    Bd = bars(D, DAY, SRV); a = 2 / 21
    e1 = ema(Bd["c"], 20); e2 = ema(e1, 20); dema_d = 2 * e1 - e2
    k = np.searchsorted(Bd["t"], B["t"], side="right") - 1                 # 30 分钟 K 线所在服务器日
    ok = k >= 2
    kk = np.clip(k, 2, None)
    y1, y2 = e1[kk - 1], e2[kk - 1]
    t1 = y1 + a * (B["c"] - y1); t2 = y2 + a * (t1 - y2); d0 = 2 * t1 - t2   # 当天 DEMA 用这根收盘实时算
    d1, d2 = dema_d[kk - 1], dema_d[kk - 2]
    rise = ok & (d0 > d1) & (d1 > d2); fall = ok & (d0 < d1) & (d1 < d2)
    bx = (B["c"] > lo) & (B["o"] < lo); sx = (B["c"] < up) & (B["o"] > up)
    ent = np.where(bx & rise, 1, np.where(sx & fall, -1, 0)); ex = np.where(sx, 1, np.where(bx, -1, 0))
    return run_book(D, B, ent, ex, lambda j, d, e: (0.0, 0.0, 0.0), 0, c, "F06_BolBands_DEMA", "M30")


def F07(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; n = len(B["c"]); out = []
    for d in (1, -1):
        ent = np.full(n, d); ent[:20] = 0
        out += run_book(D, B, ent, np.zeros(n, int), stopsP(P, 50, 10, 50), 1, c, "F07_10pips", "H1")
    return out


def F08(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; md = price(B, 4); f, s = ema(md, 5), ema(md, 10)
    dif = f - s; sg = np.sign(dif); cross = (sg != sh(sg)) & (sg != 0) & (sh(sg) != 0)
    n = len(dif); ent = np.zeros(n, int); chk = False
    O1 = np.r_[B["o"][1:], np.nan]
    for j in range(20, n - 1):
        if cross[j]: chk = True
        if not chk or not np.isfinite(P[j]): continue
        if -dif[j] > 2 * P[j] and O1[j] >= B["l"][j] + 3 * P[j]: ent[j] = -1; chk = False
        elif dif[j] > 2 * P[j] and O1[j] <= B["h"][j] - 3 * P[j]: ent[j] = 1; chk = False
    return run_book(D, B, ent, np.zeros(n, int), stopsP(P, 20, 5, 0), 0, c, "F08_EMA_5_10", "H1")


def F09(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; dm = demarker(B, 10)
    ent = np.where(dm > 0.5, 1, -1); ent[~np.isfinite(dm)] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 50, 50, 0), 0, c, "F09_Universum", "H1")


def F10(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; Bd = bars(D, DAY, SRV); o, h, l = D["o"], D["h"], D["l"]; out = []
    t = D["t"]
    for day in range(int(t[0] // DAY) + 2, int(t[-1] // DAY)):
        T = day * DAY + 5 * MIN; s = np.searchsorted(t, T)
        if s >= len(t) or t[s] != T: continue
        k = np.searchsorted(Bd["t"], T, side="right") - 1                    # 当前服务器日
        if k < 1: continue
        d = 1 if Bd["o"][k - 1] > Bd["c"][k - 1] else -1
        jh = np.searchsorted(B["t"], T, side="right") - 2
        if jh < 0 or not np.isfinite(P[jh]): continue
        e = o[s]; p = P[jh]
        m, px, why = sim(o, h, l, s, min(s + MAXHOLD_MIN, len(o)), d, e, e - d * 55 * p, e + d * 35 * p, 0.0, 0, False)
        out.append(rec(D, "F10_SHE_kanskigor", c, "H1", s, m, d, e, px, why))
    return out


def F11(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; m_, s_ = macd(B["c"], 9, 15, 8); dl = m_ - s_; rr = atr(B, 200) * 0.004
    buy = (dl > rr) & (sh(dl) < sh(rr)); sell = (dl < -rr) & (sh(dl) > -sh(rr))
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ex = np.where(dl < 0, 1, np.where(dl > 0, -1, 0))
    return run_book(D, B, ent, ex, stopsP(P, 0, 10, 25), 1, c, "F11_MACD_signal", "H1")


def F12(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; sar = psar(B["h"], B["l"], 0.02, 0.2); ax, _, _ = adx(B, 14)
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; out = []; cmd = 1; free_at = 0
    for j in range(30, len(first) - 1):
        s = first[j + 1]
        if s < free_at or not np.isfinite(P[j]): continue
        okb = sar[j] < B["c"][j] and ax[j] < 20; oks = sar[j] > B["c"][j] and ax[j] < 20
        if (cmd == 1 and not okb) or (cmd == -1 and not oks): continue
        d = cmd; e = o[s]; p = P[j]
        m, px, why = sim(o, h, l, s, min(s + MAXHOLD_MIN, len(o)), d, e, e - d * 50 * p, e + d * 180 * p, 5 * p, 3, False)
        r = rec(D, "F12_TrendCapture", c, "H1", s, m, d, e, px, why); out.append(r)
        cmd = d if r["gross"] > 0 else -d; free_at = m + 1
    return out


def F13(D, c):
    B = bars(D, H); P = atr(B, 14) / PTS["H1"]; bp = bulls(B, 13)
    sell = (sh(bp) > bp) & (bp > 0); buy = bp < 0
    ent = np.where(sell, -1, np.where(buy, 1, 0)); ent[:30] = 0
    return run_book(D, B, ent, np.zeros_like(ent), stopsP(P, 20, 500, 10), 1, c, "F13_JK_BullP", "H1")


EAS = [F01, F02, F03, F04, F05, F06, F07, F08, F09, F10, F11, F12, F13]


def main():
    rng = np.random.default_rng(SEED); rows = []
    for c in COINS:
        D = load(c); tr_ = []
        for f in EAS: tr_ += f(D, c)
        rn = rand_ctrl(D, tr_, rng, EXCL)
        for r, x in zip(tr_, rn): r["rnd"] = x
        rows += tr_; print(c, len(tr_), flush=True)
    df = pd.DataFrame(rows); df.to_csv("trades119.csv.gz", index=False, compression="gzip")
    out = {ea: judge(g) for ea, g in df.groupby("ea")}
    json.dump(out, open("results119.json", "w"), ensure_ascii=False, indent=1)
    for k, v in out.items():
        print(k, {x: v[x] for x in ["n", "net_pct", "t", "gross_pct", "vs_rand_pct", "t_vs_rand", "net_2020_22", "net_2023_26", "win", "long_share", "verdict"]})


if __name__ == "__main__":
    main()
