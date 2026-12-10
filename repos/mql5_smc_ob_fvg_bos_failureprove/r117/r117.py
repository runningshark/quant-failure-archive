# -*- coding: utf-8 -*-
"""第一百一十七轮：MQL5 文章 16340 的三个点子（订单块+61.8% 回撤、缺口中点挂单、破结构就追），套在 core/smc.py 的结构和区域定义上。
用法：python r117.py          → results117.json、trades117.csv
"""
import json, sys
import numpy as np, pandas as pd

COINS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"]
H = 3600000; L = 3; OB_LB = 25; MAX_AGE = 120; RR = 2.0; BUF = 0.2; MAX_HOLD = 120
TAKER = 0.0007; MAKER = 0.0002; FIB = 0.618; NRAND = 10; SEED = 117


def load(s):
    z = np.load(f"data/{s}.npz"); t = z["t"].copy(); t[t > 10**14] //= 1000
    o = z["o"]; h = z["h"]; l = z["l"]; c = z["c"]
    k = t // H; brk = np.r_[0, np.flatnonzero(np.diff(k)) + 1]
    ht = k[brk] * H
    ho = o[brk]; hh = np.maximum.reduceat(h, brk); hl = np.minimum.reduceat(l, brk); hc = c[np.r_[brk[1:] - 1, len(c) - 1]]
    return dict(t=t, o=o, h=h, l=l, c=c, ht=ht, ho=ho, hh=hh, hl=hl, hc=hc, first=brk)


def atr(hh, hl, hc, n=14):
    pc = np.r_[np.nan, hc[:-1]]
    tr = np.nanmax(np.vstack([hh - hl, np.abs(hh - pc), np.abs(hl - pc)]), axis=0)
    return pd.Series(tr).rolling(n).mean().to_numpy()


def structure_trend(h, l, c):
    n = len(c); out = np.zeros(n, int); st = 0; sh = sl = None
    for t in range(n):
        if t >= 2 * L:
            i = t - L
            if h[i] >= h[i - L:i + L + 1].max(): sh = h[i]
            if l[i] <= l[i - L:i + L + 1].min(): sl = l[i]
        if st <= 0 and sh is not None and c[t] > sh: st = 1; sh = None
        elif st >= 0 and sl is not None and c[t] < sl: st = -1; sl = None
        out[t] = st
    return out


def htf_trend(D):
    """4 小时结构趋势，对齐到每根 1 小时（只用已收盘的 4 小时 K 线）。"""
    ht = D["ht"]; g = ht // (4 * H)
    b = np.r_[0, np.flatnonzero(np.diff(g)) + 1]
    h4 = np.maximum.reduceat(D["hh"], b); l4 = np.minimum.reduceat(D["hl"], b); c4 = D["hc"][np.r_[b[1:] - 1, len(ht) - 1]]
    tr = structure_trend(h4, l4, c4); close4 = g[b] * 4 * H + 4 * H
    idx = np.searchsorted(close4, ht + H, side="right") - 1          # 这根 1 小时收盘时已收盘的 4 小时
    return np.where(idx >= 0, tr[np.clip(idx, 0, None)], 0)


def signals(D):
    o, h, l, c = D["ho"], D["hh"], D["hl"], D["hc"]; n = len(c); a = atr(h, l, c); h4 = htf_trend(D)
    trend = 0; last_sh = last_sl = None; csh = csl = None; conf_sh = conf_sl = None
    zones = []; zid = 0; sig = []; fvg_orders = []
    used = {}

    def add(d, kind, top, bot, t):
        nonlocal zid
        z = dict(id=zid, dir=d, kind=kind, top=top, bot=bot, created=t, end=None, tr0=trend); zid += 1; zones.append(z); return z

    allz = []
    for t in range(n):
        if t >= 2 * L:
            i = t - L
            if h[i] >= h[i - L:i + L + 1].max(): last_sh = (h[i], i); csh = h[i]; conf_sh = h[i]
            if l[i] <= l[i - L:i + L + 1].min(): last_sl = (l[i], i); csl = l[i]; conf_sl = l[i]
        # 117-C 破结构就追（每个摆动点只用一次）
        if t < n - 1 and not np.isnan(a[t]):
            if csh is not None and c[t] > csh:
                if conf_sl is not None: sig.append(dict(test="C", t=t, dir=1, sl=conf_sl - BUF * a[t], a=a[t]))
                csh = None
            if csl is not None and c[t] < csl:
                if conf_sh is not None: sig.append(dict(test="C", t=t, dir=-1, sl=conf_sh + BUF * a[t], a=a[t]))
                csl = None
        # 缺口
        if t >= 2:
            if l[t] > h[t - 2]: z = add(1, "FVG", l[t], h[t - 2], t); allz.append(z)
            elif h[t] < l[t - 2]: z = add(-1, "FVG", l[t - 2], h[t], t); allz.append(z)
        # BOS / CHoCH + 订单块
        if trend <= 0 and last_sh is not None and c[t] > last_sh[0]:
            trend = 1
            for j in range(t - 1, max(0, t - OB_LB) - 1, -1):
                if c[j] < o[j]: allz.append(add(1, "OB", max(o[j], c[j]), l[j], t)); break
            last_sh = None
        elif trend >= 0 and last_sl is not None and c[t] < last_sl[0]:
            trend = -1
            for j in range(t - 1, max(0, t - OB_LB) - 1, -1):
                if c[j] > o[j]: allz.append(add(-1, "OB", h[j], min(o[j], c[j]), t)); break
            last_sl = None
        # 新缺口：顺趋势就挂中点单（117-B）
        for z in zones:
            if z["kind"] == "FVG" and z["created"] == t and z["dir"] == trend and trend != 0 and t < n - 1 and not np.isnan(a[t]):
                z["order"] = dict(test="B", t=t, dir=z["dir"], mid=(z["top"] + z["bot"]) / 2,
                                  sl=(z["bot"] - BUF * a[t]) if z["dir"] == 1 else (z["top"] + BUF * a[t]), a=a[t], zone=z, h4=int(h4[t]))
                fvg_orders.append(z["order"])
        # 区域维护
        for z in list(zones):
            if t - z["created"] > MAX_AGE or (z["dir"] == 1 and c[t] < z["bot"]) or (z["dir"] == -1 and c[t] > z["top"]):
                z["end"] = t; zones.remove(z)
        # 趋势翻转：挂着的缺口单撤掉
        for z in zones:
            if "order" in z and "cancel" not in z["order"] and trend != z["dir"]: z["order"]["cancel"] = t
        # 回踩进场（A、A0、B0）
        if trend != 0 and t < n - 1 and not np.isnan(a[t]):
            hi20 = h[max(0, t - 19):t + 1].max(); lo20 = l[max(0, t - 19):t + 1].min(); rng = hi20 - lo20
            for z in zones:
                if z["dir"] != trend: continue
                touch = (l[t] <= z["top"] and c[t] >= z["bot"]) if trend == 1 else (h[t] >= z["bot"] and c[t] <= z["top"])
                if not touch: continue
                sl = (z["bot"] - BUF * a[t]) if trend == 1 else (z["top"] + BUF * a[t])
                if (trend == 1 and sl >= c[t]) or (trend == -1 and sl <= c[t]): continue
                fib = (l[t] <= hi20 - FIB * rng) if trend == 1 else (h[t] >= lo20 + FIB * rng)
                names = (["A0", "A"] if fib else ["A0"]) if z["kind"] == "OB" else ["B0"]
                for nm in names:
                    key = (nm, z["id"])
                    if key in used: continue
                    used[key] = 1; sig.append(dict(test=nm, t=t, dir=trend, sl=sl, a=a[t], h4=int(h4[t])))
    for z in allz:
        if "order" in z:
            od = z["order"]; ends = [x for x in (z["end"], od.get("cancel"), z["created"] + MAX_AGE) if x is not None]
            od["last"] = min(ends)                   # 最后一根有效的 1 小时（这根收盘后撤单）
            del od["zone"]; sig.append(od)
    for s in sig:
        s.setdefault("h4", int(h4[s["t"]]))
    return sig, a


def exit_scan(D, i0, d, sl, tp, end_ms, lim_fill=False):
    """从 1 分钟下标 i0 开始找出场。返回 (出场价, 原因, 出场下标)。"""
    t, h, l, c = D["t"], D["h"], D["l"], D["c"]; iend = int(np.searchsorted(t, end_ms))
    j = i0
    if lim_fill:                                   # 成交那一分钟只算止损
        if (l[j] <= sl) if d == 1 else (h[j] >= sl): return sl, "SL", j
        j += 1
    step = 720
    while j < iend:
        k = min(iend, j + step); hs, ls = h[j:k], l[j:k]
        hsl = (ls <= sl) if d == 1 else (hs >= sl); htp = (hs >= tp) if d == 1 else (ls <= tp)
        m = hsl | htp
        if m.any():
            q = j + int(np.argmax(m))
            return (sl, "SL", q) if hsl[q - j] else (tp, "TP", q)
        j = k; step = min(step * 2, 20000)
    q = max(i0, iend - 1); return c[q], "TIME", q


def run_trade(D, s, cost_mult=1.0):
    ht = D["ht"]; d = s["dir"]; sl = s["sl"]
    if s["test"] == "B":
        a0 = int(D["first"][s["t"] + 1]); last = s["last"]
        a1 = int(D["first"][last + 1]) if last + 1 < len(D["first"]) else len(D["t"])
        lw = D["l"][a0:a1] if d == 1 else D["h"][a0:a1]
        hit = (lw <= s["mid"]) if d == 1 else (lw >= s["mid"])
        if not hit.any(): return None
        i = a0 + int(np.argmax(hit)); op = D["o"][i]
        e = min(op, s["mid"]) if d == 1 else max(op, s["mid"]); cin = MAKER; lim = True
    else:
        i = int(D["first"][s["t"] + 1]); e = D["o"][i]; cin = TAKER; lim = False
    dist = (e - sl) * d
    if dist <= 0: return None
    tp = e + d * RR * dist
    px, why, q = exit_scan(D, i, d, sl, tp, D["t"][i] + MAX_HOLD * H, lim)
    cout = MAKER if why == "TP" else TAKER
    gross = d * (px - e) / dist; cost = cost_mult * (cin * e + cout * px) / dist
    return dict(ent_ms=int(D["t"][i]), e=e, sl=sl, tp=tp, exit=px, why=why, R_gross=gross, R=gross - cost, risk_pct=dist / e, kATR=dist / s["a"], hold_h=(D["t"][q] - D["t"][i]) / H)


def rand_ctrl(D, a, tr, rng):
    """同币同方向、同样止损距离（ATR 倍数），前后 30 天随机整点吃单进场。返回对照的平均毛 R。"""
    ht = D["ht"]; n = len(ht); k0 = int(np.searchsorted(ht, tr["ent_ms"])); out = []
    cand = np.r_[np.arange(max(15, k0 - 720), k0 - 48), np.arange(k0 + 48, min(n - MAX_HOLD - 1, k0 + 720))]
    if len(cand) == 0: return np.nan
    for k in rng.choice(cand, size=min(NRAND, len(cand)), replace=False):
        aa = a[k - 1]
        if np.isnan(aa) or aa <= 0: continue
        i = int(D["first"][k]); e = D["o"][i]; dist = tr["kATR"] * aa; d = tr["dir"]
        sl = e - d * dist; tp = e + d * RR * dist
        px, why, q = exit_scan(D, i, d, sl, tp, D["t"][i] + MAX_HOLD * H)
        out.append(d * (px - e) / dist)
    return float(np.mean(out)) if out else np.nan


def wk_t(x, ms):
    x = np.asarray(x, float); wk = (np.asarray(ms) // (7 * 86400000)); df = pd.DataFrame(dict(x=x, w=wk)).dropna()
    g = df.groupby("w").x.agg(["sum", "count"]); m = df.x.mean(); e = g["sum"] - m * g["count"]; G = len(g); N = len(df)
    return m, m / (np.sqrt((e ** 2).sum() * G / (G - 1)) / N), N


def summarize(df, name):
    d = df.sort_values("ent_ms"); h = len(d) // 2
    m, t, N = wk_t(d.R, d.ent_ms); m2, t2, _ = wk_t(d.R2, d.ent_ms); mg, tg, _ = wk_t(d.R_gross, d.ent_ms)
    ex = d.R_gross - d.ctrl; me, te, Ne = wk_t(ex, d.ent_ms)
    h1 = d.R.iloc[:h].mean(); h2 = d.R.iloc[h:].mean()
    verdict = "通过" if (m > 0 and t >= 3.89 and h1 > 0 and h2 > 0 and t2 >= 2) else ("待观察" if (t >= 2.5 and h1 > 0 and h2 > 0 and t2 >= 2) else "失败")
    return dict(test=name, n=int(N), win=round(float((d.R > 0).mean()), 3), R=round(m, 4), t=round(t, 2), h1=round(h1, 4), h2=round(h2, 4),
                R_cost2=round(m2, 4), t_cost2=round(t2, 2), R_gross=round(mg, 4), t_gross=round(tg, 2), cost_R=round(float((d.R_gross - d.R).mean()), 3),
                risk_pct_med=round(float(d.risk_pct.median() * 100), 2), vs_random=round(me, 4), t_vs_random=round(te, 2), verdict=verdict)


if __name__ == "__main__":
    rng = np.random.default_rng(SEED); rows = []
    for s in COINS:
        D = load(s); sig, a = signals(D)
        for x in sig:
            tr = run_trade(D, x)
            if tr is None: continue
            tr2 = run_trade(D, x, cost_mult=2.0)
            tr.update(coin=s[:-4], test=x["test"], dir=x["dir"], h4ok=int(x["h4"] == x["dir"]), R2=tr2["R"])
            tr["ctrl"] = rand_ctrl(D, a, tr, rng); rows.append(tr)
        print(s, len(sig), flush=True)
    df = pd.DataFrame(rows); df.to_csv("trades117.csv", index=False)
    res = {}
    for nm in ["A", "B", "C", "A0", "B0"]:
        res[nm] = summarize(df[df.test == nm], nm)
    for nm in ["A", "B", "A0", "B0"]:
        res[nm + "_4h同向"] = summarize(df[(df.test == nm) & (df.h4ok == 1)], nm + "_4h同向")
    ext = {}
    for nm in ["A", "B", "C"]:
        x = df[df.test == nm]
        ext[nm] = dict(按币={k: round(v, 3) for k, v in x.groupby("coin").R.mean().items()},
                       按年={int(k): round(v, 3) for k, v in x.groupby(pd.to_datetime(x.ent_ms, unit="ms").dt.year).R.mean().items()},
                       多空={("多" if k == 1 else "空"): round(v, 3) for k, v in x.groupby("dir").R.mean().items()},
                       出场={k: int(v) for k, v in x.why.value_counts().items()}, 持仓小时中位=round(float(x.hold_h.median()), 1))
    json.dump(dict(main=res, detail=ext), open("results117.json", "w"), ensure_ascii=False, indent=1)
    for k, v in res.items(): print(v)
    print(json.dumps(ext, ensure_ascii=False))
