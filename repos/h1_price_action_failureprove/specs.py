# -*- coding: utf-8 -*-
"""
第十轮的 6 个候选（价格行为：SMC 和 K 线形态）：信号、挂单逻辑、邻近变体、压力测试、判定。
规则和通过标准来自《事先登记_第十轮.md》，这里只是照着实现，不做任何调参。
"""
import math
import os

import numpy as np
import pandas as pd

import pa_engine as G

HURDLE = 3.3                                    # 累计 51 个主检验，Bonferroni 校正 3.30
SERIES = G.load()
SEED = {"P1": 101, "P2": 102, "P3": 103, "P4": 104, "P5": 105, "P6": 106}

SPECS = [
    dict(no=54, id="P1", name="扫前低（前高）后收回", kind="sweep", lmt=False),
    dict(no=55, id="P2", name="前低下方挂单接针", kind="wick", lmt=True),
    dict(no=56, id="P3", name="FVG 回踩", kind="fvg", lmt=True),
    dict(no=57, id="P4", name="订单块回踩", kind="ob", lmt=True),
    dict(no=58, id="P5", name="锤子线、射击之星", kind="pin", lmt=False),
    dict(no=59, id="P6", name="吞没形态", kind="engulf", lmt=False),
]
BY_ID = {s["id"]: s for s in SPECS}


# ---------------- 市价单的信号（信号那根收盘后，下一根开盘进场） ----------------

def sig_sweep(S, k=3, use_bias=True, **_):
    """P1：到上一根为止已确认、还没被扫过的前低被刺破，收盘又回到前低之上 → 做多；前高对称。"""
    sh, sl = G.swings(S.h, S.l, k)
    h, l, c, atr, bias = S.h.tolist(), S.l.tolist(), S.c.tolist(), S.atr.tolist(), S.bias.tolist()
    sig = np.zeros(S.n, np.int8)
    stop = np.full(S.n, np.nan)
    lo = hi = None
    lo_sw = hi_sw = True
    for t in range(S.n):
        lng = lo is not None and not lo_sw and l[t] < lo and c[t] > lo and (not use_bias or bias[t] == 1)
        sht = hi is not None and not hi_sw and h[t] > hi and c[t] < hi and (not use_bias or bias[t] == -1)
        if lng and not sht:
            sig[t], stop[t] = 1, l[t] - 0.1 * atr[t]
        elif sht and not lng:
            sig[t], stop[t] = -1, h[t] + 0.1 * atr[t]
        if lo is not None and l[t] < lo:
            lo_sw = True
        if hi is not None and h[t] > hi:
            hi_sw = True
        j = t - k
        if j >= 0:
            if sl[j]:
                lo, lo_sw = l[j], False
            if sh[j]:
                hi, hi_sw = h[j], False
    return sig, stop


def _roll(x, N, how):
    s = pd.Series(x).rolling(N, min_periods=N)
    return (s.min() if how == "min" else s.max()).values


def sig_pin(S, N=20, use_bias=False, **_):
    """P5：锤子线（长度 ≥ 1 ATR，下影线 ≥ 60%，实体 ≤ 30%，最近 N 根最低）→ 做多；射击之星对称。"""
    o, h, l, c, atr = S.o, S.h, S.l, S.c, S.atr
    rg = h - l
    body = np.abs(c - o)
    base = (rg >= atr) & (body <= 0.3 * rg)
    L = base & (np.minimum(o, c) - l >= 0.6 * rg) & (l <= _roll(l, N, "min"))
    Sx = base & (h - np.maximum(o, c) >= 0.6 * rg) & (h >= _roll(h, N, "max"))
    if use_bias:
        L &= S.bias == 1
        Sx &= S.bias == -1
    sig = np.where(L & ~Sx, 1, np.where(Sx & ~L, -1, 0)).astype(np.int8)
    stop = np.where(sig > 0, l - 0.1 * atr, h + 0.1 * atr)
    return sig, stop


def sig_engulf(S, N=20, use_bias=False, **_):
    """P6：看多吞没（前一根收跌、这一根收涨并吞没前一根实体，实体 ≥ 0.5 ATR，两根的最低价是最近 N 根最低）；看空对称。"""
    o, h, l, c, atr = S.o, S.h, S.l, S.c, S.atr
    op, hp, lp, cp = np.r_[np.nan, o[:-1]], np.r_[np.nan, h[:-1]], np.r_[np.nan, l[:-1]], np.r_[np.nan, c[:-1]]
    lo2, hi2 = np.fmin(lp, l), np.fmax(hp, h)
    L = (cp < op) & (c > o) & (o <= cp) & (c >= op) & (c - o >= 0.5 * atr) & (lo2 <= _roll(l, N, "min"))
    Sx = (cp > op) & (c < o) & (o >= cp) & (c <= op) & (o - c >= 0.5 * atr) & (hi2 >= _roll(h, N, "max"))
    if use_bias:
        L &= S.bias == 1
        Sx &= S.bias == -1
    sig = np.where(L & ~Sx, 1, np.where(Sx & ~L, -1, 0)).astype(np.int8)
    stop = np.where(sig > 0, lo2 - 0.1 * atr, hi2 + 0.1 * atr)
    return sig, stop


MARKET = {"sweep": sig_sweep, "pin": sig_pin, "engulf": sig_engulf}


def run_market(kind, late=0, cost_mult=1.0, hold=G.HOLD, optimistic=False, Rm=2.0, **o):
    """市价单的候选：一次一单；止损距离不到 0.5 ATR 放宽到 0.5 ATR，超过 3 ATR 不做；止盈 Rm 倍。"""
    out = []
    for S in SERIES:
        sig, stop = MARKET[kind](S, **o)
        pos_until = -1
        for t in np.flatnonzero(sig):
            e = t + 1 + late
            if e >= S.n:
                break
            if pos_until > e - 1 or not S.inu[e]:
                continue
            A = S.atr[t]
            if not A > 0:
                continue
            d = int(sig[t])
            P = S.o[e]
            D = d * (P - stop[t])
            if D < 0.5 * A:
                D = 0.5 * A
            if D > 3.0 * A:
                continue
            Sp, Tp = P - d * D, P + d * Rm * D
            x, px, typ = G.run_trade(S, e, d, P, Sp, Tp, False, hold, optimistic)
            out.append(G.book(S, t, e, d, P, P, Sp, Tp, D, False, x, px, typ, cost_mult))
            pos_until = x
    return out


# ---------------- 限价单的候选（每根收盘后决定下一根的挂单） ----------------

def _order(d, E, stop, A, Rm, t, life):
    """按止损距离的下限和上限整理一张挂单；超过 3 ATR 的返回 None。"""
    D = d * (E - stop)
    if D < 0.5 * A:
        D = 0.5 * A
    if D > 3.0 * A:
        return None
    return dict(d=d, E=E, S=E - d * D, T=E + d * Rm * D, D=D, born=t, expire=t + life, used=False)


def _fill(S, t, od):
    if od["d"] > 0:
        return (S.l[t] <= od["E"]), min(S.o[t], od["E"])
    return (S.h[t] >= od["E"]), max(S.o[t], od["E"])


def run_limit(kind, late=0, cost_mult=1.0, hold=G.HOLD, optimistic=False, Rm=2.0, k=3, use_bias=True,
              off=0.2, stopm=1.0, edge=False, min_gap=0.25, mid=False, lookback=20):
    """P2 挂单接针、P3 FVG 回踩、P4 订单块回踩。一次一单（一张挂单或一笔持仓）。"""
    out = []
    for S in SERIES:
        o, h, l, c, atr, bias, inu = (x.tolist() for x in (S.o, S.h, S.l, S.c, S.atr, S.bias, S.inu))
        sh, sl = G.swings(S.h, S.l, k)
        lo = hi = None
        lo_sw = hi_sw = lo_brk = hi_brk = True
        pending = None
        pos_until = -1
        queue = {}
        for t in range(S.n):
            # 1) 这一根上有效的挂单能不能成交
            od = queue.pop(t, None)
            if od is not None and not od["used"] and t > pos_until and inu[t]:
                ok, F = _fill(S, t, od)
                if ok:
                    od["used"] = True
                    x, px, typ = G.run_trade(S, t, od["d"], F, od["S"], od["T"], True, hold, optimistic)
                    out.append(G.book(S, od["born"], t, od["d"], F, od["E"], od["S"], od["T"], od["D"], True, x, px, typ, cost_mult))
                    pos_until = x
                    if pending is od:
                        pending = None
            A = atr[t]
            flat = pos_until <= t
            # 2) 用这一根更新结构，看有没有新的挂单理由
            if kind == "wick":
                if lo is not None and l[t] < lo:
                    lo_sw = True
                if hi is not None and h[t] > hi:
                    hi_sw = True
            elif kind == "fvg":
                if t >= 2 and flat and A > 0:
                    new = None
                    if l[t] > h[t - 2] and l[t] - h[t - 2] >= min_gap * A and (not use_bias or bias[t] == 1):
                        new = _order(1, l[t] if edge else (l[t] + h[t - 2]) / 2.0, l[t - 2] - 0.1 * A, A, Rm, t, 24)
                    elif h[t] < l[t - 2] and l[t - 2] - h[t] >= min_gap * A and (not use_bias or bias[t] == -1):
                        new = _order(-1, h[t] if edge else (h[t] + l[t - 2]) / 2.0, h[t - 2] + 0.1 * A, A, Rm, t, 24)
                    if new is not None:
                        pending = new
            elif kind == "ob":
                up = hi is not None and not hi_brk and c[t] > hi
                dn = lo is not None and not lo_brk and c[t] < lo
                if up:
                    hi_brk = True
                if dn:
                    lo_brk = True
                if flat and A > 0:
                    new = None
                    if up and not dn and (not use_bias or bias[t] == 1):
                        for j in range(t - 1, max(t - lookback, 0) - 1, -1):
                            if c[j] < o[j]:
                                if h[j] < c[t]:
                                    new = _order(1, (h[j] + l[j]) / 2.0 if mid else h[j], l[j] - 0.1 * A, A, Rm, t, 48)
                                break
                    elif dn and not up and (not use_bias or bias[t] == -1):
                        for j in range(t - 1, max(t - lookback, 0) - 1, -1):
                            if c[j] > o[j]:
                                if l[j] > c[t]:
                                    new = _order(-1, (h[j] + l[j]) / 2.0 if mid else l[j], h[j] + 0.1 * A, A, Rm, t, 48)
                                break
                    if new is not None:
                        pending = new
            j = t - k
            if j >= 0:
                if sl[j]:
                    lo, lo_sw, lo_brk = l[j], False, False
                if sh[j]:
                    hi, hi_sw, hi_brk = h[j], False, False
            # 3) 决定下一根（晚一根的压力测试是下下根）的挂单
            if kind == "wick":
                if flat and A > 0:
                    cands = []
                    if lo is not None and not lo_sw and (not use_bias or bias[t] == 1):
                        cands.append((1, lo - off * A))
                    if hi is not None and not hi_sw and (not use_bias or bias[t] == -1):
                        cands.append((-1, hi + off * A))
                    if cands:
                        d, E = min(cands, key=lambda z: abs(c[t] - z[1]))   # 不看方向时两边都有，挂离收盘价近的那一边
                        queue[t + 1 + late] = _order(d, E, E - d * stopm * A, A, Rm, t, 1)
            else:
                if pending is not None and ((use_bias and bias[t] != pending["d"]) or t + 1 > pending["expire"]):
                    pending = None
                if pending is not None and flat:
                    queue[t + 1 + late] = pending
    return out


def run(spec, **kw):
    """跑一个候选（可以带变体、压力测试的参数），返回交易表。"""
    rows = run_market(spec["kind"], **kw) if not spec["lmt"] else run_limit(spec["kind"], **kw)
    tr = pd.DataFrame(rows)
    if len(tr):
        tr = tr.sort_values(["t_e", "sym"]).reset_index(drop=True)
    return tr


def variants(spec):
    k = spec["kind"]
    if k == "sweep":
        return [("摆动点左右各 2 根", dict(k=2)), ("摆动点左右各 6 根", dict(k=6)), ("不看 4 小时方向", dict(use_bias=False)), ("止盈 3R", dict(Rm=3.0))]
    if k == "wick":
        return [("挂在前低下方 0.1 个 ATR", dict(off=0.1)), ("挂在前低下方 0.5 个 ATR", dict(off=0.5)), ("不看 4 小时方向", dict(use_bias=False)),
                ("止损 1.5 个 ATR", dict(stopm=1.5))]
    if k == "fvg":
        return [("挂在缺口边缘", dict(edge=True)), ("缺口至少 0.5 个 ATR", dict(min_gap=0.5)), ("不看 4 小时方向", dict(use_bias=False)), ("止盈 3R", dict(Rm=3.0))]
    if k == "ob":
        return [("挂在订单块中点", dict(mid=True)), ("只在前 10 根里找", dict(lookback=10)), ("不看 4 小时方向", dict(use_bias=False)), ("止盈 3R", dict(Rm=3.0))]
    return [("最近 10 根", dict(N=10)), ("最近 50 根", dict(N=50)), ("只做 4 小时方向那一边", dict(use_bias=True)), ("止盈 3R", dict(Rm=3.0))]


# ---------------- 统计和判定 ----------------

def net_stats(tr, lo=G.START, hi=G.LAST_DAY):
    """扣成本后的组合统计（每笔风险 1 个单位，按平仓日加总）和每笔的统计。"""
    if len(tr) == 0:
        return dict(n=0, mean=float("nan"), t=float("nan"), per_year=0.0)
    x = G.daily(tr.R_net.values, tr.t_x.values, lo, hi)
    s = G.series_stats(x)
    r = tr.R_net
    s.update(n=int(len(tr)), n_per_year=float(len(tr) / ((hi - lo).days + 1) * 365), mean=float(r.mean()), mean_gross=float(tr.R_gross.mean()),
             win=float((r > 0).mean()), avg_win=float(r[r > 0].mean()) if (r > 0).any() else float("nan"),
             avg_loss=float(r[r <= 0].mean()) if (r <= 0).any() else float("nan"), cost=float(tr.R_cost.mean()), fund=float(tr.R_fund.mean()),
             exits={k: float(v) for k, v in tr.exit.value_counts(normalize=True).items()})
    return s


def split(tr):
    m = pd.to_datetime(tr.t_e, unit="ms") < G.SPLIT
    return tr[m.values], tr[~m.values]


def edge_stats(tr, ctrl, lo=G.START, hi=G.LAST_DAY):
    ok = np.isfinite(ctrl)
    ed = tr.R_gross.values[ok] - ctrl[ok]
    x = G.daily(ed, tr.t_e.values[ok], lo, hi)
    return dict(n=int(ok.sum()), mean=float(ed.mean()) if len(ed) else float("nan"), t=G.nw_t(x.values),
                actual=float(tr.R_gross.values[ok].mean()) if len(ed) else float("nan"), ctrl=float(np.mean(ctrl[ok])) if len(ed) else float("nan"))


def evaluate(spec, quick=False):
    sid = spec["id"]
    tr = run(spec)
    ctrl, cnt = G.controls(SERIES, tr, seed=SEED[sid])
    tr["ctrl"], tr["n_ctrl"] = ctrl, cnt
    trn, te = split(tr)
    mtr = np.asarray(pd.to_datetime(tr.t_e, unit="ms") < G.SPLIT)
    res = dict(no=spec["no"], id=sid, name=spec["name"], kind=spec["kind"])
    res["all"] = net_stats(tr)
    res["train"] = net_stats(trn, G.START, G.SPLIT + pd.Timedelta(days=2))
    res["test"] = net_stats(te, G.SPLIT, G.LAST_DAY)
    res["edge"] = edge_stats(tr, ctrl)
    res["edge_train"] = edge_stats(tr[mtr], ctrl[mtr], G.START, G.SPLIT - pd.Timedelta(days=1))
    res["edge_test"] = edge_stats(tr[~mtr], ctrl[~mtr], G.SPLIT, G.LAST_DAY)
    res["ctrl_missing"] = int((~np.isfinite(ctrl)).sum())
    res["ctrl_mean_n"] = float(cnt[cnt > 0].mean()) if (cnt > 0).any() else 0.0
    if quick:
        return res, tr
    stress = {}
    for label, kw in (("成本翻倍", dict(cost_mult=2.0)), ("晚一根 K 线", dict(late=1)), ("零成本", dict(cost_mult=0.0)),
                      ("同一根 K 线里先算止盈", dict(optimistic=True)), ("最长持有 24 根", dict(hold=24))):
        s2 = net_stats(run(spec, **kw))
        stress[label] = dict(n=s2["n"], mean=s2["mean"], t=s2["t"], per_year=s2["per_year"])
    var = {}
    for label, kw in variants(spec):
        s2 = net_stats(run(spec, **kw))
        var[label] = dict(n=s2["n"], mean=s2["mean"], t=s2["t"], per_year=s2["per_year"], win=s2["win"])
    res.update(stress=stress, variants=var)
    if spec["kind"] in ("sweep", "wick", "fvg", "ob"):
        cb, _ = G.controls(SERIES, tr, seed=SEED[sid] + 1000, match_bias=True)
        res["edge_same_bias"] = edge_stats(tr, cb)
    # 登记之外：同一根 K 线里先算止盈的话，随机对照也按同样的算法，看“正收益”是不是这个算法本身带来的
    tro = run(spec, optimistic=True)
    co, _ = G.controls(SERIES, tro, seed=SEED[sid], optimistic=True)
    eo = edge_stats(tro, co)
    ph = dict(opt_actual=eo["actual"], opt_ctrl=eo["ctrl"], opt_edge=eo["mean"], opt_t=eo["t"], opt_net=float(tro.R_net.mean()))
    if spec["lmt"]:
        S_ = SERIES
        o_ = np.array([S_[s].o[e] for s, e in zip(tr.sid, tr.e)])
        h_ = np.array([S_[s].h[e] for s, e in zip(tr.sid, tr.e)])
        l_ = np.array([S_[s].l[e] for s, e in zip(tr.sid, tr.e)])
        d_, T_, St_ = tr.d.values, tr["T"].values, tr["S"].values
        ob_ = np.where(d_ > 0, o_ >= T_, o_ <= T_)
        hT_ = np.where(d_ > 0, h_ >= T_, l_ <= T_)
        hS_ = np.where(d_ > 0, l_ <= St_, h_ >= St_)
        ph.update(fill_open_beyond_target=float(ob_.mean()), fill_hits_target=float(hT_.mean()), fill_hits_both=float((hT_ & hS_).mean()))
    res["posthoc"] = ph
    # 描述
    res["long"] = net_stats(tr[tr.d > 0])
    res["short"] = net_stats(tr[tr.d < 0])
    ty = pd.to_datetime(tr.t_e, unit="ms")
    res["yearly"] = {int(y): dict(n=int(len(g)), mean=float(g.R_net.mean()), total=float(g.R_net.sum()), gross=float(g.R_gross.mean()),
                                  edge=float((g.R_gross - g.ctrl).mean()))
                     for y, g in tr.groupby(ty.dt.year.values)}
    bysym = tr.groupby("sym").agg(n=("R_net", "size"), mean=("R_net", "mean"), gross=("R_gross", "mean"))
    res["by_symbol"] = {k: dict(n=int(v.n), mean=float(v["mean"]), gross=float(v.gross)) for k, v in bysym.sort_values("n", ascending=False).iterrows()}
    hr = ty.dt.hour.values
    res["by_hour"] = {int(hh): dict(n=int(len(g)), gross=float(g.R_gross.mean()), edge=float((g.R_gross - g.ctrl).mean()))
                      for hh, g in tr.groupby(hr // 4 * 4)}
    res["R_dist"] = {q: float(tr.R_net.quantile(q)) for q in (0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99)}
    res["worst"] = tr.nsmallest(3, "R_net")[["sym", "t_e", "d", "R_net", "exit"]].assign(t_e=lambda z: pd.to_datetime(z.t_e, unit="ms").astype(str)).to_dict("records")
    # 判定
    a, trn_, te_ = res["all"], res["train"], res["test"]
    ed, et, ev = res["edge"], res["edge_train"], res["edge_test"]
    vt = [v["t"] for v in var.values()]
    vm = [v["mean"] for v in var.values()]
    all_pos = all(m > 0 for m in vm)
    two_thirds = sum(1 for x in vt if x >= 1.5) >= math.ceil(len(vt) * 2 / 3)
    st_ok = all(stress[k]["mean"] > 0 for k in ("成本翻倍", "晚一根 K 线"))
    c = {"扣成本后为正，组合 t ≥ %.1f" % HURDLE: a["mean"] > 0 and a["t"] >= HURDLE,
         "超出随机进场的部分为正，t ≥ %.1f" % HURDLE: ed["mean"] > 0 and ed["t"] >= HURDLE,
         "训练段、验证段扣成本后都为正且 t ≥ 2，超出随机进场的部分两段都为正": bool(trn_["mean"] > 0 and te_["mean"] > 0 and trn_["t"] >= 2.0 and te_["t"] >= 2.0 and et["mean"] > 0 and ev["mean"] > 0),
         "邻近变体扣成本后全部为正，三分之二 t ≥ 1.5": all_pos and two_thirds,
         "两项压力测试后扣成本仍为正": st_ok}
    if all(c.values()):
        verdict = "通过"
    elif a["mean"] > 0 and a["t"] >= 2.0 and ed["mean"] > 0 and ed["t"] >= 2.0 and trn_["mean"] > 0 and te_["mean"] > 0 and all_pos and st_ok:
        verdict = "待观察"
    else:
        verdict = "失败"
    res.update(checks=c, verdict=verdict)
    return res, tr


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o
