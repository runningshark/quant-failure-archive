# -*- coding: utf-8 -*-
"""
第十一轮的 6 个候选（支撑阻力和背离）：信号、挂单逻辑、邻近变体、压力测试、判定。
规则和通过标准来自《事先登记_第十一轮.md》，这里只是照着实现，不做任何调参。
"""
import math

import numpy as np
import pandas as pd

import pa_engine as G

HURDLE = 3.4                                    # 累计 57 个主检验，Bonferroni 校正 3.33，取 3.4
SERIES = G.load()
SEED = {"F1": 111, "F2": 112, "F3": 113, "F4": 114, "F5": 115, "F6": 116}

SPECS = [
    dict(no=60, id="F1", name="斐波那契 0.618 回撤", kind="fib", lmt=True),
    dict(no=61, id="F2", name="整数关口", kind="round", lmt=True),
    dict(no=62, id="F3", name="枢轴点（S1、R1）", kind="pivot", lmt=True),
    dict(no=63, id="F4", name="VWAP 回踩", kind="vwap", lmt=True),
    dict(no=64, id="F5", name="RSI 背离", kind="rsi", lmt=False),
    dict(no=65, id="F6", name="MACD 背离", kind="macd", lmt=False),
]
BY_ID = {s["id"]: s for s in SPECS}


# ---------------- 指标 ----------------

def rsi(c, n=14):
    """Wilder 平滑的 RSI；前 n 根没有值。"""
    out = np.full(len(c), np.nan)
    if len(c) <= n:
        return out
    d = np.diff(c)
    up, dn = np.maximum(d, 0.0), np.maximum(-d, 0.0)
    au, ad = float(up[:n].mean()), float(dn[:n].mean())
    for i in range(n, len(c)):
        if i > n:
            au = (au * (n - 1) + up[i - 1]) / n
            ad = (ad * (n - 1) + dn[i - 1]) / n
        out[i] = 100.0 if ad == 0 else 100.0 - 100.0 / (1.0 + au / ad)
    return out


def ema(x, n):
    out = np.empty(len(x))
    a = 2.0 / (n + 1.0)
    e = float(x[0])
    for i in range(len(x)):
        e = x[i] if i == 0 else a * x[i] + (1 - a) * e
        out[i] = e
    return out


def macd(c, hist=False):
    """MACD 线（12 日 EMA 减 26 日 EMA）；hist=True 时返回 MACD 柱（MACD 线减 9 日信号线）。前 33 根不用。"""
    m = ema(c, 12) - ema(c, 26)
    x = m - ema(m, 9) if hist else m
    x[:33] = np.nan
    return x


# ---------------- 市价单的信号：背离 ----------------

def sig_div(S, ind="rsi", k=3, max_gap=60, extreme=False, hist=False, use_bias=False, **_):
    """新的摆动低点比前一个低点更低、指标却更高 → 做多；高点对称。确认的那一根收盘后发信号。"""
    sh, sl = G.swings(S.h, S.l, k)
    x = rsi(S.c) if ind == "rsi" else macd(S.c, hist)
    h, l, atr, bias = S.h.tolist(), S.l.tolist(), S.atr.tolist(), S.bias.tolist()
    xs = x.tolist()
    sig = np.zeros(S.n, np.int8)
    stop = np.full(S.n, np.nan)
    pl = ph = None
    for t in range(S.n):
        j = t - k
        lng = sht = False
        if j >= 0 and sl[j]:
            if pl is not None and j - pl <= max_gap and l[j] < l[pl] and xs[j] > xs[pl]:
                if ind == "rsi":
                    lng = (not extreme) or xs[pl] < 30
                else:
                    lng = xs[pl] < 0
            pl = j
        if j >= 0 and sh[j]:
            if ph is not None and j - ph <= max_gap and h[j] > h[ph] and xs[j] < xs[ph]:
                if ind == "rsi":
                    sht = (not extreme) or xs[ph] > 70
                else:
                    sht = xs[ph] > 0
            ph = j
        if use_bias:
            lng = lng and bias[t] == 1
            sht = sht and bias[t] == -1
        if lng and not sht:
            sig[t], stop[t] = 1, l[j] - 0.1 * atr[t]
        elif sht and not lng:
            sig[t], stop[t] = -1, h[j] + 0.1 * atr[t]
    return sig, stop


def run_market(kind, late=0, cost_mult=1.0, hold=G.HOLD, optimistic=False, Rm=2.0, **o):
    """市价单：一次一单；止损距离不到 0.5 ATR 放宽到 0.5 ATR，超过 3 ATR 不做；止盈 Rm 倍。"""
    out = []
    for S in SERIES:
        sig, stop = sig_div(S, ind=kind, **o)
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


# ---------------- 限价单 ----------------

def _order(d, E, stop, A, Rm, t, tag=None):
    D = d * (E - stop)
    if D < 0.5 * A:
        D = 0.5 * A
    if D > 3.0 * A:
        return None
    return dict(d=d, E=E, S=E - d * D, T=E + d * Rm * D, D=D, born=t, tag=tag, used=False)


def _fill(S, t, od):
    if od["d"] > 0:
        return (S.l[t] <= od["E"]), min(S.o[t], od["E"])
    return (S.h[t] >= od["E"]), max(S.o[t], od["E"])


def day_tables(S):
    """每根 K 线的 UTC 日期（天数），前一天的高低收和根数。"""
    day = S.t // G.DAY
    hour = (S.t // G.H1) % 24
    u, first = np.unique(day, return_index=True)
    last = np.r_[first[1:], len(day)]
    dh = {int(u[i]): (S.h[first[i]:last[i]].max(), S.l[first[i]:last[i]].min(), S.c[last[i] - 1], int(last[i] - first[i])) for i in range(len(u))}
    return day, hour, dh


def vwap(S):
    """每天 0 点（UTC）起累计的 VWAP：成交额之和 ÷ 成交量之和，成交量按 成交额 ÷（高+低+收）/3 估算。"""
    day = S.t // G.DAY
    tp = (S.h + S.l + S.c) / 3.0
    qv = np.where((S.qv > 0) & (tp > 0), S.qv, 0.0)
    vol = np.where(qv > 0, qv / tp, 0.0)
    out = np.full(S.n, np.nan)
    cq = cv = 0.0
    for i in range(S.n):
        if i == 0 or day[i] != day[i - 1]:
            cq = cv = 0.0
        cq += qv[i]
        cv += vol[i]
        if cv > 0:
            out[i] = cq / cv
    return out


def run_limit(kind, late=0, cost_mult=1.0, hold=G.HOLD, optimistic=False, Rm=2.0, use_bias=False, stopm=1.0,
              ret=0.618, stop_at="786", minleg=3.0, major=False, off=0.1, level="1", nbars=4):
    out = []
    for S in SERIES:
        o, h, l, c, atr, bias, inu = (x.tolist() for x in (S.o, S.h, S.l, S.c, S.atr, S.bias, S.inu))
        day, hour, dh = day_tables(S)
        day, hour = day.tolist(), hour.tolist()
        if kind == "fib":
            sh, sl = G.swings(S.h, S.l, 3)
            hj = lj = None
            hmax = hmin = lmax = lmin = None
        if kind == "vwap":
            vw = vwap(S).tolist()
        done_levels = set()
        pos_until = -1
        queue = {}
        for t in range(S.n):
            od = queue.pop(t, None)
            if od is not None and not od["used"] and t > pos_until and inu[t]:
                ok, F = _fill(S, t, od)
                if ok:
                    od["used"] = True
                    x, px, typ = G.run_trade(S, t, od["d"], F, od["S"], od["T"], True, hold, optimistic)
                    out.append(G.book(S, od["born"], t, od["d"], F, od["E"], od["S"], od["T"], od["D"], True, x, px, typ, cost_mult))
                    pos_until = x
                    if od["tag"] is not None:
                        done_levels.add(od["tag"])
            A = atr[t]
            # 用这一根更新状态
            if kind == "fib":
                if hj is not None:
                    hmax, hmin = max(hmax, h[t]), min(hmin, l[t])
                if lj is not None:
                    lmax, lmin = max(lmax, h[t]), min(lmin, l[t])
                j = t - 3
                if j >= 0 and sh[j]:
                    hj = j
                    hmax, hmin = max(h[j + 1:t + 1]), min(l[j + 1:t + 1])
                if j >= 0 and sl[j]:
                    lj = j
                    lmax, lmin = max(h[j + 1:t + 1]), min(l[j + 1:t + 1])
            if not (pos_until <= t and A > 0):
                continue
            # 下一根（晚一根的压力测试是下下根）的挂单
            live = t + 1 + late
            od = None
            if kind == "fib":
                if hj is not None and lj is not None:
                    H, L = h[hj], l[lj]
                    leg = H - L
                    if hj > lj and leg >= minleg * A:
                        E = H - ret * leg
                        if hmax <= H and hmin > E:
                            od = _order(1, E, (H - 0.786 * leg if stop_at == "786" else L) - 0.1 * A, A, Rm, t)
                    elif lj > hj and leg >= minleg * A:
                        E = L + ret * leg
                        if lmin >= L and lmax < E:
                            od = _order(-1, E, (L + 0.786 * leg if stop_at == "786" else H) + 0.1 * A, A, Rm, t)
            elif kind == "round":
                P = c[t]
                if P > 0:
                    k = math.floor(math.log10(P))
                    step = 10.0 ** (k if major else k - 1)
                    dn = math.floor(P / step + 1e-9) * step
                    up = math.ceil(P / step - 1e-9) * step
                    cands = []
                    if P - dn <= 2 * A and P > dn + off * A:
                        cands.append((1, dn + off * A))
                    if up - P <= 2 * A and P < up - off * A:
                        cands.append((-1, up - off * A))
                    if cands:
                        d, E = min(cands, key=lambda z: abs(P - z[1]))
                        od = _order(d, E, E - d * stopm * A, A, Rm, t)
            elif kind == "pivot":
                if t + 1 < S.n and day[t + 1] - 1 in dh and dh[day[t + 1] - 1][3] >= 20 and (not late or (live < S.n and day[live] == day[t + 1])):
                    Hd, Ld, Cd, _ = dh[day[t + 1] - 1]
                    Pp = (Hd + Ld + Cd) / 3.0
                    lv = {"1": (2 * Pp - Hd, 2 * Pp - Ld), "2": (Pp - (Hd - Ld), Pp + (Hd - Ld)), "P": (Pp, Pp)}[level]
                    cands = []
                    if c[t] > lv[0] and (day[t + 1], "L") not in done_levels and (not use_bias or bias[t] == 1):
                        cands.append((1, lv[0]))
                    if c[t] < lv[1] and (day[t + 1], "S") not in done_levels and (not use_bias or bias[t] == -1):
                        cands.append((-1, lv[1]))
                    if cands:
                        d, E = min(cands, key=lambda z: abs(c[t] - z[1]))
                        od = _order(d, E, E - d * stopm * A, A, Rm, t, tag=(day[t + 1], "L" if d > 0 else "S"))
            elif kind == "vwap":
                if t + 1 < S.n and hour[t] >= 3 and day[t + 1] == day[t] and t - nbars + 1 >= 0 and day[t - nbars + 1] == day[t] \
                        and (not late or (live < S.n and day[live] == day[t])) and vw[t] == vw[t]:
                    seg = range(t - nbars + 1, t + 1)
                    above = all(c[i] > vw[i] for i in seg)
                    below = all(c[i] < vw[i] for i in seg)
                    if above and (not use_bias or bias[t] == 1):
                        od = _order(1, vw[t], vw[t] - stopm * A, A, Rm, t)
                    elif below and (not use_bias or bias[t] == -1):
                        od = _order(-1, vw[t], vw[t] + stopm * A, A, Rm, t)
            if od is not None and live < S.n:
                queue[live] = od
    return out


def run(spec, **kw):
    rows = run_market(spec["kind"], **kw) if not spec["lmt"] else run_limit(spec["kind"], **kw)
    tr = pd.DataFrame(rows)
    if len(tr):
        tr = tr.sort_values(["t_e", "sym"]).reset_index(drop=True)
    return tr


def variants(spec):
    k = spec["kind"]
    if k == "fib":
        return [("止损放在摆动点外面", dict(stop_at="swing")), ("挂在 0.5 回撤位", dict(ret=0.5)), ("这一段至少 5 个 ATR", dict(minleg=5.0)), ("止盈 3R", dict(Rm=3.0))]
    if k == "round":
        return [("只用一位有效数字的整数", dict(major=True)), ("挂在关口上", dict(off=0.0)), ("挂在关口外 0.3 个 ATR", dict(off=-0.3)), ("止损 1.5 个 ATR", dict(stopm=1.5))]
    if k == "pivot":
        return [("用 S2、R2", dict(level="2")), ("用枢轴点 P", dict(level="P")), ("只做 4 小时方向那一边", dict(use_bias=True)), ("止损 1.5 个 ATR", dict(stopm=1.5))]
    if k == "vwap":
        return [("最近 8 根在同一侧", dict(nbars=8)), ("最近 2 根在同一侧", dict(nbars=2)), ("只做 4 小时方向那一边", dict(use_bias=True)), ("止损 1.5 个 ATR", dict(stopm=1.5))]
    if k == "rsi":
        return [("前一个低点的 RSI 低于 30", dict(extreme=True)), ("摆动点左右各 5 根", dict(k=5)), ("最多相隔 120 根", dict(max_gap=120)), ("只做 4 小时方向那一边", dict(use_bias=True))]
    return [("用 MACD 柱", dict(hist=True)), ("摆动点左右各 5 根", dict(k=5)), ("最多相隔 120 根", dict(max_gap=120)), ("只做 4 小时方向那一边", dict(use_bias=True))]


# ---------------- 统计和判定（和第十轮相同） ----------------

def net_stats(tr, lo=G.START, hi=G.LAST_DAY):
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
    # 登记里列出的另外报告：同一根 K 线里先算止盈时，随机对照也这样算
    tro = run(spec, optimistic=True)
    co, _ = G.controls(SERIES, tro, seed=SEED[sid], optimistic=True)
    eo = edge_stats(tro, co)
    ph = dict(opt_actual=eo["actual"], opt_ctrl=eo["ctrl"], opt_edge=eo["mean"], opt_t=eo["t"], opt_net=float(tro.R_net.mean()))
    if spec["lmt"]:
        o_ = np.array([SERIES[s].o[e] for s, e in zip(tr.sid, tr.e)])
        h_ = np.array([SERIES[s].h[e] for s, e in zip(tr.sid, tr.e)])
        l_ = np.array([SERIES[s].l[e] for s, e in zip(tr.sid, tr.e)])
        d_, T_, St_ = tr.d.values, tr["T"].values, tr["S"].values
        ob_ = np.where(d_ > 0, o_ >= T_, o_ <= T_)
        hT_ = np.where(d_ > 0, h_ >= T_, l_ <= T_)
        hS_ = np.where(d_ > 0, l_ <= St_, h_ >= St_)
        ph.update(fill_open_beyond_target=float(ob_.mean()), fill_hits_target=float(hT_.mean()), fill_hits_both=float((hT_ & hS_).mean()))
    res["posthoc"] = ph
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
