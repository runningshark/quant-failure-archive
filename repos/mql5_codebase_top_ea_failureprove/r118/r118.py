# -*- coding: utf-8 -*-
"""第一百一十八轮：MQL5 MT4 代码库下载最多的 8 个 EA，搬到币安永续 1 分钟数据上回测。
规则见 登记.md。用法：python r118.py → results118.json、trades118.csv
"""
import json, sys
import numpy as np, pandas as pd
from numba import njit

COINS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"]
MIN = 60000; H = 3600000
TAKER = 0.0007; NRAND = 10; SEED = 118; MAXHOLD_MIN = 30 * 1440
SERVER_OFFSET = 2          # 服务器时间 = UTC+2
PTS = {"H1": 12.0, "M5": 3.5}
SPLIT = pd.Timestamp("2023-01-01", tz="UTC").value // 10**6


def load(s):
    z = np.load(f"data/{s}.npz"); t = z["t"].copy(); t[t > 10**14] //= 1000
    return dict(t=t, o=z["o"].astype(float), h=z["h"].astype(float), l=z["l"].astype(float), c=z["c"].astype(float))


def bars(D, ms):
    t = D["t"]; k = t // ms; brk = np.r_[0, np.flatnonzero(np.diff(k)) + 1]
    return dict(t=k[brk] * ms, o=D["o"][brk], h=np.maximum.reduceat(D["h"], brk), l=np.minimum.reduceat(D["l"], brk),
                c=D["c"][np.r_[brk[1:] - 1, len(t) - 1]], first=brk)


# ---------- MT4 口径指标 ----------
def sma(x, n): return pd.Series(x).rolling(n).mean().to_numpy()
def ema(x, n): return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def atr(B, n):
    pc = np.r_[np.nan, B["c"][:-1]]
    tr = np.nanmax(np.vstack([B["h"] - B["l"], np.abs(B["h"] - pc), np.abs(B["l"] - pc)]), axis=0)
    return sma(tr, n)


def macd(x):
    m = ema(x, 12) - ema(x, 26); return m, sma(m, 9)


def stoch_main(B, k=5, sl=3):
    hh = pd.Series(B["h"]).rolling(k).max(); ll = pd.Series(B["l"]).rolling(k).min()
    num = (pd.Series(B["c"]) - ll).rolling(sl).sum(); den = (hh - ll).rolling(sl).sum()
    return (100 * num / den.replace(0, np.nan)).to_numpy()


@njit(cache=True)
def psar(h, l, step, mx):
    n = len(h); s = np.full(n, np.nan); up = True; af = step; ep = h[0]; sar = l[0]
    for i in range(1, n):
        sar = sar + af * (ep - sar)
        if up:
            sar = min(sar, l[i - 1], l[i - 2] if i >= 2 else l[i - 1])
            if l[i] < sar:
                up = False; sar = ep; ep = l[i]; af = step
            elif h[i] > ep:
                ep = h[i]; af = min(af + step, mx)
        else:
            sar = max(sar, h[i - 1], h[i - 2] if i >= 2 else h[i - 1])
            if h[i] > sar:
                up = True; sar = ep; ep = h[i]; af = step
            elif l[i] < ep:
                ep = l[i]; af = min(af + step, mx)
        s[i] = sar
    return s


def adx(B, n=14):
    h, l, c = B["h"], B["l"], B["c"]; pc = np.r_[np.nan, c[:-1]]
    up = np.r_[0, np.diff(h)]; dn = np.r_[0, -np.diff(l)]
    pdm = np.where((up > dn) & (up > 0), up, 0.0); mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = np.nanmax(np.vstack([h - l, np.abs(h - pc), np.abs(l - pc)]), axis=0)
    w = lambda x: pd.Series(x).ewm(alpha=1 / n, adjust=False).mean().to_numpy()
    trs = w(tr); pdi = 100 * w(pdm) / trs; mdi = 100 * w(mdm) / trs
    dx = 100 * np.abs(pdi - mdi) / np.where(pdi + mdi == 0, np.nan, pdi + mdi)
    return w(np.nan_to_num(dx)), pdi, mdi


def cci(B, n):
    tp = (B["h"] + B["l"] + B["c"]) / 3; m = sma(tp, n)
    md = pd.Series(tp).rolling(n).apply(lambda x: np.abs(x - x.mean()).mean(), raw=True).to_numpy()
    return (tp - m) / (0.015 * md)


# ---------- 1 分钟逐笔模拟 ----------
@njit(cache=True)
def sim(o, h, l, s, cap, d, sl, tp, trail, mode):
    """s: 进场分钟（按开盘价进），cap: 到这一分钟开盘强平（不含）。mode 0 无移动，1 普通移动止损，2 PROphet 式。
    返回 (出场分钟, 出场价, 原因 0 强平/信号 1 止损 2 止盈)。"""
    e = o[s]
    for m in range(s, cap):
        if d > 0:
            if sl > 0 and l[m] <= sl:
                return m, (sl if o[m] > sl else o[m]), 1
            if tp > 0 and h[m] >= tp:
                return m, (tp if o[m] < tp else o[m]), 2
            if mode == 1 and h[m] - e > trail:
                ns = h[m] - trail
                if ns > sl: sl = ns
            elif mode == 2 and h[m] > sl + 2 * trail:
                sl = h[m] - trail
        else:
            if sl > 0 and h[m] >= sl:
                return m, (sl if o[m] < sl else o[m]), 1
            if tp > 0 and l[m] <= tp:
                return m, (tp if o[m] > tp else o[m]), 2
            if mode == 1 and e - l[m] > trail:
                ns = l[m] + trail
                if sl <= 0 or ns < sl: sl = ns
            elif mode == 2 and l[m] < sl - 2 * trail:
                sl = l[m] + trail
    if cap < len(o):
        return cap, o[cap], 0
    return len(o) - 1, o[len(o) - 1], 0


def run_book(D, B, ent, ex, mk_stops, mode, coin, ea, tf):
    """ent[j]=+1/-1：第 j 根收盘出信号（或 E2/E6 那样在第 j 根开盘就定，见调用处的 shift）；
    ex[j]=+1 表示第 j 根收盘出现『平多』，-1『平空』。单仓，平仓分钟可以同时进新单。"""
    o, h, l = D["o"], D["h"], D["l"]; first = B["first"]; nb = len(first)
    out = []; free_at = 0
    exl = np.flatnonzero(ex == 1); exs = np.flatnonzero(ex == -1)
    for j in np.flatnonzero(ent != 0):
        if j + 1 >= nb: break
        s = first[j + 1]
        if s < free_at: continue
        d = int(ent[j])
        arr = exl if d > 0 else exs
        k = np.searchsorted(arr, j + 1)                      # 进场那根及以后收盘的平仓信号
        cap = first[arr[k] + 1] if (k < len(arr) and arr[k] + 1 < nb) else len(o)
        cap = min(cap, s + MAXHOLD_MIN, len(o))
        sl, tp, tr = mk_stops(j, d, o[s])
        m, px, why = sim(o, h, l, s, cap, d, sl, tp, tr, mode)
        g = d * (px / o[s] - 1)
        out.append(dict(ea=ea, coin=coin, tf=tf, ent_ms=int(D["t"][s]), d=d, e=float(o[s]), x=float(px), why=int(why),
                        hold_min=int(m - s), gross=g, net=g - 2 * TAKER, s=int(s), m=int(m)))
        free_at = m if why == 0 else m + 1
    return out


def none_stops(j, d, e): return 0.0, 0.0, 0.0


def ea_all(D, coin):
    res = []
    B = bars(D, H); n = len(B["c"]); a14 = atr(B, 14); P = a14 / PTS["H1"]
    zero = np.zeros(n, int)

    # E1 DayTrading
    sar = psar(B["h"], B["l"], 0.02, 0.2); mo = 100 * B["o"] / np.r_[np.full(14, np.nan), B["o"][:-14]]
    mm, ms = macd(B["o"]); st = stoch_main(B)
    sarp = np.r_[np.nan, sar[:-1]]
    buy = (sar <= B["c"]) & (sarp > sar) & (mo < 100) & (mm < ms) & (st < 35)
    sell = (sar >= B["c"]) & (sarp < sar) & (mo > 100) & (mm > ms) & (st > 60)
    ent = np.where(buy & ~sell, 1, np.where(sell & ~buy, -1, 0)); ex = np.where(sell, 1, 0) + 0
    ex2 = np.where(sell, 1, np.where(buy, -1, 0))
    def st1(j, d, e): return 0.0, e + d * 20 * P[j], 15 * P[j]
    res += run_book(D, B, ent, ex2, st1, 1, coin, "E1_DayTrading", "H1")

    # E2 20/200（在 UTC 16 点那根开盘时判断，进场就在这根开盘；把信号放到前一根 j-1，run_book 会在 j 开盘进）
    hr = (B["t"] // H) % 24
    ent = zero.copy(); stp = {}
    for j in np.flatnonzero(hr == (18 - SERVER_OFFSET)):
        if j < 7: continue
        p = P[j - 1]
        if B["o"][j - 6] - B["o"][j - 2] > 21 * p: ent[j - 1] = -1; stp[j - 1] = (267 * p, 32 * p)
        elif B["o"][j - 2] - B["o"][j - 6] > 6 * p: ent[j - 1] = 1; stp[j - 1] = (147 * p, 39 * p)
    def st2(j, d, e):
        s_, t_ = stp[j]; return e - d * s_, e + d * t_, 0.0
    global MAXHOLD_MIN
    keep = MAXHOLD_MIN; MAXHOLD_MIN = 504 * 60
    res += run_book(D, B, ent, zero, st2, 0, coin, "E2_20_200", "H1")
    MAXHOLD_MIN = keep

    # E3 EMA CROSS（照源码：短线下穿长线 → 买）
    se, le = ema(B["c"], 5), ema(B["c"], 60)
    dr = np.where(le > se, 1, np.where(le < se, 2, 0)); dr = pd.Series(dr).replace(0, np.nan).ffill().fillna(0).to_numpy()
    chg = np.r_[False, (dr[1:] != dr[:-1]) & (dr[:-1] != 0)]
    ent = np.where(chg & (dr == 1), 1, np.where(chg & (dr == 2), -1, 0)); ent[:60] = 0
    def st3(j, d, e): return e - d * 30 * P[j], e + d * 20 * P[j], 0.0
    res += run_book(D, B, ent, zero, st3, 0, coin, "E3_EMA_CROSS", "H1")

    # E4 MACD Sample
    m_, s_ = macd(B["c"]); e26 = ema(B["c"], 26)
    mp, sp, ep = np.r_[np.nan, m_[:-1]], np.r_[np.nan, s_[:-1]], np.r_[np.nan, e26[:-1]]
    buy = (m_ < 0) & (m_ > s_) & (mp < sp) & (np.abs(m_) > 3 * P) & (e26 > ep)
    sell = (m_ > 0) & (m_ < s_) & (mp > sp) & (m_ > 3 * P) & (e26 < ep)
    cl_l = (m_ > 0) & (m_ < s_) & (mp > sp) & (m_ > 2 * P)
    cl_s = (m_ < 0) & (m_ > s_) & (mp < sp) & (np.abs(m_) > 2 * P)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ex = np.where(cl_l, 1, np.where(cl_s, -1, 0))
    def st4(j, d, e): return 0.0, e + d * 50 * P[j], 30 * P[j]
    res += run_book(D, B, ent, ex, st4, 1, coin, "E4_MACD_Sample", "H1")

    # E5 Moving Average（SMA12 右移 6 根）
    ma = np.r_[np.full(6, np.nan), sma(B["c"], 12)[:-6]]
    up = (B["o"] < ma) & (B["c"] > ma); dn = (B["o"] > ma) & (B["c"] < ma)
    ent = np.where(up, 1, np.where(dn, -1, 0)); ex = np.where(dn, 1, np.where(up, -1, 0))
    res += run_book(D, B, ent, ex, none_stops, 0, coin, "E5_Moving_Average", "H1")

    # E7 ADX System
    ax, pdi, mdi = adx(B)
    axp, pdp, mdp = np.r_[np.nan, ax[:-1]], np.r_[np.nan, pdi[:-1]], np.r_[np.nan, mdi[:-1]]
    buy = (axp < ax) & (pdp < axp) & (pdi > ax); sell = (axp < ax) & (mdp < axp) & (mdi > ax)
    cl_l = (axp > ax) & (pdp > axp) & (pdi < ax); cl_s = (axp > ax) & (mdp > axp) & (mdi < ax)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ent[:50] = 0; ex = np.where(cl_l, 1, np.where(cl_s, -1, 0))
    def st7(j, d, e): return e - d * 30 * P[j], e + d * 100 * P[j], 0.0
    res += run_book(D, B, ent, ex, st7, 0, coin, "E7_ADX_System", "H1")

    # E8 MA2CCI
    f4, s8, cc, a4 = sma(B["c"], 4), sma(B["c"], 8), cci(B, 4), atr(B, 4)
    f4p, s8p, ccp = np.r_[np.nan, f4[:-1]], np.r_[np.nan, s8[:-1]], np.r_[np.nan, cc[:-1]]
    xu = (f4 > s8) & (f4p <= s8p); xd = (f4 < s8) & (f4p >= s8p)
    buy = xu & (cc > 0) & (ccp <= 0); sell = xd & (cc < 0) & (ccp >= 0)
    ent = np.where(buy, 1, np.where(sell, -1, 0)); ex = np.where(xd, 1, np.where(xu, -1, 0))
    def st8(j, d, e): return e - d * a4[j], 0.0, 0.0
    res += run_book(D, B, ent, ex, st8, 0, coin, "E8_MA2CCI", "H1")

    # E6 PROphet（5 分钟，多空两套各自单仓）
    M = bars(D, 5 * MIN); P5 = atr(M, 14) / PTS["M5"]; hrs = ((M["t"] // H) + SERVER_OFFSET) % 24
    Hh, Ll = M["h"], M["l"]
    def sh(x, k): return np.r_[np.full(k, np.nan), x[:-k]]
    H1_, H2_, H3_, L1_, L2_, L3_ = sh(Hh, 1), sh(Hh, 2), sh(Hh, 3), sh(Ll, 1), sh(Ll, 2), sh(Ll, 3)
    def Qu(a, b, c, d): return (a - 100) * np.abs(H1_ - L2_) + (b - 100) * np.abs(H3_ - L2_) + (c - 100) * np.abs(H2_ - L1_) + (d - 100) * np.abs(H2_ - L3_)
    qb, qs = Qu(9, 29, 94, 125), Qu(61, 100, 117, 31)
    okh = (hrs >= 10) & (hrs <= 18); late = hrs > 18
    nm = len(M["c"]); zm = np.zeros(nm, int)
    # 信号在第 j 根开盘判断 → 放到 j-1，run_book 在 j 开盘进；『h>18 平仓』在第 j 根开盘 → 平仓信号放 j-1
    eb = np.r_[(qb > 0) & okh, False][1:]; es = np.r_[(qs > 0) & okh, False][1:]
    lt = np.r_[late, False][1:]
    Pj = np.r_[P5[:-1], np.nan]          # 第 j 根开盘时最新已收盘那根的 ATR = P5[j-1]，放到 j-1 位置就是 P5[j-1]
    Pj = P5
    def st6b(j, d, e): return e - 68 * Pj[j], 0.0, 68 * Pj[j]
    def st6s(j, d, e): return e + 72 * Pj[j], 0.0, 72 * Pj[j]
    res += run_book(D, M, np.where(eb & np.isfinite(Pj), 1, 0), np.where(lt, 1, 0), st6b, 2, coin, "E6_PROphet_long", "M5")
    res += run_book(D, M, np.where(es & np.isfinite(Pj), -1, 0), np.where(lt, -1, 0), st6s, 2, coin, "E6_PROphet_short", "M5")
    return res


def rand_ctrl(D, tr, rng):
    o = D["o"]; n = len(o); out = np.full(len(tr), np.nan)
    for i, r in enumerate(tr):
        ex = 48 * (60 if r["tf"] == "H1" else 5); g = []
        while len(g) < NRAND:
            off = int(rng.integers(-30 * 1440, 30 * 1440 + 1))
            if abs(off) <= ex: continue
            s = r["s"] + off; e = s + max(r["hold_min"], 1)
            if s < 0 or e >= n: continue
            g.append(r["d"] * (o[e] / o[s] - 1))
        out[i] = np.mean(g)
    return out


def ct(x, wk):
    x = np.asarray(x, float); mu = x.mean(); df = pd.DataFrame(dict(u=x - mu, w=wk))
    v = (df.groupby("w").u.sum() ** 2).sum() / len(x) ** 2
    return mu, (mu / np.sqrt(v) if v > 0 else np.nan)


def judge(d):
    wk = (d.ent_ms // (7 * 86400000)).to_numpy()
    mu, t = ct(d.net, wk); mg, tg = ct(d.gross, wk); md, tdf = ct(d.gross - d.rnd, wk)
    a, b = d[d.ent_ms < SPLIT], d[d.ent_ms >= SPLIT]
    c2 = (d.gross - 4 * TAKER).mean()
    r = dict(n=len(d), net_pct=round(100 * mu, 4), t=round(t, 2), gross_pct=round(100 * mg, 4), t_gross=round(tg, 2),
             vs_rand_pct=round(100 * md, 4), t_vs_rand=round(tdf, 2), net_2020_22=round(100 * a.net.mean(), 4) if len(a) else None,
             net_2023_26=round(100 * b.net.mean(), 4) if len(b) else None, net_cost2_pct=round(100 * c2, 4),
             win=round(float((d.net > 0).mean()), 3), hold_h_med=round(float(d.hold_min.median() / 60), 2),
             exits={int(k): int(v) for k, v in d.why.value_counts().items()},
             by_coin={k: round(100 * g.net.mean(), 4) for k, g in d.groupby("coin")})
    ok = mu > 0 and t >= 3.89 and md > 0 and tdf >= 2 and len(a) and len(b) and a.net.mean() > 0 and b.net.mean() > 0 and c2 > 0
    r["verdict"] = "通过" if ok else ("待观察" if (mu > 0 and t >= 2) else "失败")
    return r


def main():
    rng = np.random.default_rng(SEED); rows = []
    for c in COINS:
        D = load(c); tr = ea_all(D, c); rn = rand_ctrl(D, tr, rng)
        for r, x in zip(tr, rn): r["rnd"] = x
        rows += tr; print(c, len(tr), flush=True)
    df = pd.DataFrame(rows); df.to_csv("trades118.csv", index=False)
    df["ea2"] = df.ea.str.replace("_long", "").str.replace("_short", "")
    out = {ea: judge(g) for ea, g in df.groupby("ea2")}
    out["_sides_E6"] = {ea: judge(g) for ea, g in df[df.ea2 == "E6_PROphet"].groupby("ea")}
    json.dump(out, open("results118.json", "w"), ensure_ascii=False, indent=1)
    for k, v in out.items():
        if not k.startswith("_"): print(k, {x: v[x] for x in ["n", "net_pct", "t", "gross_pct", "vs_rand_pct", "t_vs_rand", "net_2020_22", "net_2023_26", "win", "verdict"]})


if __name__ == "__main__":
    main()
