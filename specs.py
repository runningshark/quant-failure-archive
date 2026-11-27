# -*- coding: utf-8 -*-
"""
第六轮的 5 个候选（事件类）：定义、回测、邻近变体、压力测试、判定。
规则和通过标准来自《事先登记_第六轮.md》，这里只是照着实现，不做任何调参。
"""
import json
import math
import os

import numpy as np
import pandas as pd

import events as E
import study as S

HURDLE = 3.2                                    # 累计 33 个主检验，Bonferroni 校正 3.17，取 3.2
MIN_QV = 10e6                                   # 流动性条件：此前 30 天合约日成交额中位数（美元）
CAP = 0.05                                      # 每个币最多占 5%
MIN_EVENTS = 30                                 # 实际开仓的事件少于这个数，直接记为失败（样本不足）
END = os.environ.get("R6_END") or None          # 自检未来函数时用：行情只读到这一天为止
P = S.load(end=END)
IDX, COLS = P.close.index, P.close.columns
assert ((IDX[1:] - IDX[:-1]) == pd.Timedelta(days=1)).all()
BTC = P.ret["BTCUSDT"]
DATA_END = IDX[-1]

SPECS = [
    dict(no=41, id="U1", name="解锁前做空", kind="unlock", when="pre", start="2020-07-01", split="2024-01-01"),
    dict(no=42, id="U2", name="解锁后做空", kind="unlock", when="post", start="2020-07-01", split="2024-01-01"),
    dict(no=43, id="U3", name="稀释多空", kind="dilution", start="2020-07-01", split="2024-01-01"),
    dict(no=44, id="D1", name="下架公告后做空", kind="ann", ann="delist", hold=30, start="2022-03-01", split="2026-01-01"),
    dict(no=45, id="M1", name="观察标签后做空", kind="ann", ann="monitor", hold=30, start="2023-10-01", split="2026-01-01"),
]
BY_ID = {s["id"]: s for s in SPECS}


def _rd(name, **kw):
    return pd.read_csv(os.path.join(S.DATA, name), index_col=0, parse_dates=True, **kw)


# ---------- 对冲篮子用的老币：合约价格（没有的用现货），第一轮的做法 ----------
_pc = _rd("perp_close.csv.gz").reindex(index=IDX, columns=COLS)
_rp = _pc / _pc.shift(1) - 1
RET_PERP = _rp.where(_rp.notna(), P.ret)
_U30 = S.universe(P, 30, True).shift(1)
EW30 = P.ret.where(_U30.fillna(False).astype(bool)).mean(axis=1)          # 第一轮币池 30 币等权篮子（用前一天的成员）

# ---------- 事件涉及的合约 ----------
EC = _rd("ev_close.csv.gz").reindex(index=IDX)
EV = list(EC.columns)
EQ = _rd("ev_qvol.csv.gz").reindex(index=IDX, columns=EV)
EF = _rd("ev_funding.csv.gz").reindex(index=IDX, columns=EV)
ER = EC / EC.shift(1) - 1
ELIQ = EQ.rolling(30, min_periods=20).median().shift(1)                   # 只用到前一天为止的成交额
_J = {p: j for j, p in enumerate(EV)}
R_ALL = pd.concat([ER.add_prefix("E:"), RET_PERP], axis=1)
F_ALL = pd.concat([EF.add_prefix("E:"), P.fund], axis=1)


def elig(min_qv=MIN_QV):
    return (EC.notna() & (ELIQ >= min_qv)).values


# ---------- 解锁时间表：项目 → 合约 ----------
# DefiLlama 的解锁时间表（unlocks.json.gz）和价格核对表（llama_price_check.csv）不随仓库分发：它的使用条款不允许转载。
# 没有这两个文件时，U1、U2、U3 不能计算，D1、M1 不受影响。文件格式见 data/README.md。
HAVE_UNLOCKS = all(os.path.exists(os.path.join(S.DATA, f)) for f in ("unlocks.json.gz", "llama_price_check.csv"))
if HAVE_UNLOCKS:
    TOT, INS, INFO = E.unlock_tables(IDX, extra=100)
    CAL = TOT.index


def _mapping():
    """核对价格、去掉重复之后，每个项目对应哪些合约。返回 (对应关系, 核对明细)。"""
    chk = pd.read_csv(os.path.join(S.DATA, "llama_price_check.csv"))
    full = _rd("ev_close.csv.gz")                                          # 核对用的是每个合约真正的最后一个交易日，和 END 无关
    rows, cand = [], {}
    for r in chk.itertuples():
        if r.perp not in full.columns:
            continue
        s = full[r.perp].dropna()
        px = float(s.iloc[-1]) / E.perp_mult(r.perp)
        ratio = float(r.llama_price) / px if pd.notna(r.llama_price) and px > 0 else float("nan")
        ok = bool(np.isfinite(ratio) and 0.7 <= ratio <= 1.3)
        direct = r.perp in INFO.direct[r.slug]
        rows.append(dict(slug=r.slug, perp=r.perp, last_day=str(s.index[-1].date()), perp_price=px, llama_price=r.llama_price, ratio=ratio, ok=ok, direct=direct))
        if ok:
            cand.setdefault(r.perp, []).append((0 if direct else 1, r.slug))
    out = {}
    for perp, c in cand.items():
        out.setdefault(sorted(c)[0][1], []).append(perp)                   # 代码直接相同的优先，再按项目名的字母顺序
    return {k: sorted(v) for k, v in out.items()}, pd.DataFrame(rows)


if HAVE_UNLOCKS:
    MAP, MAP_CHECK = _mapping()
    SLUGS = sorted(MAP)
    A_INS = INS.shift(-1) - INS                                            # D 日内部人解锁量（行是 D）
    BASE15 = TOT.shift(15)                                                 # total(D−15)
else:
    MAP, SLUGS = {}, []


def available(spec):
    """这个候选现在能不能算（解锁类需要 DefiLlama 的时间表）。"""
    return HAVE_UNLOCKS or spec["kind"] == "ann"


def cliffs(th=0.01):
    """悬崖解锁事件：a(D) ≥ th × total(D−15)，且 a(D) ≥ 10 × a(D−1)。"""
    return (A_INS >= th * BASE15) & (BASE15 > 0) & (A_INS > 0) & (A_INS >= 10.0 * A_INS.shift(1).fillna(0.0))


def window(ev, lo, hi):
    """ev 在 D 那一行为真 → 返回的表在 D+lo 到 D+hi 这些行为真。"""
    out = pd.DataFrame(False, index=ev.index, columns=ev.columns)
    for k in range(lo, hi + 1):
        out |= ev.shift(k, fill_value=False)
    return out.reindex(IDX).fillna(False).astype(bool)


def to_perps(act, perps_of, EL):
    """币一级的开关 → 合约一级。一个币同一天有两个合约都合格时，用成交额高的那个。"""
    out = np.zeros((len(IDX), len(EV)), dtype=bool)
    lq = np.where(EL, np.nan_to_num(ELIQ.values, nan=0.0), -1.0)
    for tok in act.columns:
        js = [_J[p] for p in perps_of.get(tok, []) if p in _J]
        a = act[tok].values
        if not js or not a.any():
            continue
        if len(js) == 1:
            out[:, js[0]] |= a & EL[:, js[0]]
        else:
            sub = lq[:, js]
            best, ok = sub.argmax(axis=1), sub.max(axis=1) >= 0
            for k, j in enumerate(js):
                out[:, j] |= a & ok & (best == k)
    return out


# ---------- 对冲篮子 ----------
_ELB = (P.valid & (P.run >= 365) & P.liq.notna() & P.fund.notna()).values
_LQB = np.where(_ELB, P.liq.values, -np.inf)
_ORDER = np.argsort(-_LQB, axis=1, kind="mergesort")
_S2P = json.load(open(os.path.join(S.DATA, "spot2perp.json"), encoding="utf-8"))
_P2S = {p: s for s, ps in _S2P.items() for p in ps}
_EV2COL = np.array([COLS.get_loc(_P2S.get(p, p)) if _P2S.get(p, p) in COLS else -1 for p in EV])


def basket(X, tot, mode="basket", n=20):
    """多头一侧：流动性最高的 n 个老币等权（当天在做空的不算，往后顺延），合计等于 tot。"""
    Wl = np.zeros(P.close.shape)
    if mode == "btc":
        Wl[:, COLS.get_loc("BTCUSDT")] = tot
        return Wl
    for i in np.nonzero(tot > 0)[0]:
        ex = set(_EV2COL[X[i]].tolist())
        sel = []
        for j in _ORDER[i]:
            if not np.isfinite(_LQB[i, j]):
                break
            if j in ex:
                continue
            sel.append(j)
            if len(sel) == n:
                break
        if sel:
            Wl[i, sel] = tot[i] / len(sel)
    return Wl


def _frame(We, Wl):
    return pd.DataFrame(np.hstack([We, Wl]), index=IDX, columns=["E:" + p for p in EV] + list(COLS))


def short_book(X, min_n, hedge="basket"):
    """X：每天做空哪些合约。每个 −min(5%, 50% ÷ 个数)，不足 min_n 个空仓；多头一侧是对冲篮子。"""
    n = X.sum(axis=1)
    per = np.where(n >= min_n, np.minimum(CAP, 0.5 / np.maximum(n, 1)), 0.0)
    Ws = -(X * per[:, None])
    Wl = basket(X, -Ws.sum(axis=1), hedge)
    Ws[Wl.sum(axis=1) <= 0] = 0.0                                          # 没有对冲篮子的日子不开仓
    return _frame(Ws, Wl)


# ---------- 三类候选的仓位 ----------
def unlock_weights(when, win=14, th=0.01, hedge="basket"):
    ev = cliffs(th)[SLUGS]
    act = window(ev, -(win + 1), -2) if when == "pre" else window(ev, -1, win - 2)
    X = to_perps(act, MAP, elig())
    return short_book(X, 3, hedge), P.daily, dict(X=X, ev=ev, act=act)


def dilution_weights(th=0.01, horizon=30, long_leg="clean"):
    t1, i1 = TOT[SLUGS].shift(-1), INS[SLUGS].shift(-1)                    # 下周一 0 点的值（行是周日）
    t1 = t1.where(t1 > 0)
    dil = ((INS[SLUGS].shift(-(1 + horizon)) - i1) / t1).reindex(IDX)
    rem = ((INFO.ins_final[SLUGS] - i1) / t1).reindex(IDX)
    EL = elig()
    XH, XL = to_perps(dil >= th, MAP, EL), to_perps(rem < 0.01, MAP, EL)
    nH, nL = XH.sum(axis=1), XL.sum(axis=1)
    if long_leg == "clean":
        leg = np.where((nH >= 5) & (nL >= 5), np.minimum(0.5, CAP * np.minimum(nH, nL)), 0.0)
        We = XL * (leg / np.maximum(nL, 1))[:, None] - XH * (leg / np.maximum(nH, 1))[:, None]
        Wl = np.zeros(P.close.shape)
    else:
        leg = np.where(nH >= 5, np.minimum(0.5, CAP * nH), 0.0)
        We = -(XH * (leg / np.maximum(nH, 1))[:, None])
        Wl = basket(XH, leg, "basket")
        We[Wl.sum(axis=1) <= 0] = 0.0
    return _frame(We, Wl), P.weekly, dict(XH=XH, XL=XL, dil=dil, rem=rem)


ANN = E.announcements()


def ann_weights(kind, hold=30, min_qv=MIN_QV, hedge="basket"):
    a = ANN[(ANN.kind == kind) & (ANN.time.dt.normalize() <= IDX[-1])].reset_index(drop=True)
    toks = sorted(set(a.token))
    act = pd.DataFrame(False, index=IDX, columns=toks)
    for tok, t in zip(a.token, a.time):
        i0 = IDX.get_loc(t.normalize())                                    # 公告后的第一个收盘 = 公告当天的日线收盘
        act.iloc[i0:i0 + hold, act.columns.get_loc(tok)] = True
    X = to_perps(act, {t: E.perps_of(t) for t in toks}, elig(min_qv))
    return short_book(X, 1, hedge), P.daily, dict(X=X, events=a)


def weights(spec, **o):
    if spec["kind"] == "unlock":
        return unlock_weights(spec["when"], **o)
    if spec["kind"] == "dilution":
        return dilution_weights(**o)
    return ann_weights(spec["ann"], **{"hold": spec["hold"], **o})


_CACHE = {}


def book(spec, **o):
    key = (spec["id"], tuple(sorted(o.items())))
    if key not in _CACHE:
        _CACHE[key] = weights(spec, **o)
    return _CACHE[key]


def run(spec, cost_mult=1.0, delay=0, part="both", fund=True, **o):
    """返回 (每天净收益, 每次调仓的换手)。part：只算一侧；fund=False：不计资金费。o 里是邻近变体要改的参数。"""
    W, rebal, _ = book(spec, **o)
    if part == "long":
        W = W.clip(lower=0.0)
    elif part == "short":
        W = W.clip(upper=0.0)
    return S.simulate(W, R_ALL, F=F_ALL if fund else None, cost=S.COST * cost_mult, rebal=rebal, delay=delay, start=spec["start"])


def variants(spec):
    i = spec["id"]
    if i in ("U1", "U2"):
        return [("窗口 7 天", dict(win=7)), ("窗口 30 天", dict(win=30)), ("门槛 0.5%", dict(th=0.005)), ("门槛 5%", dict(th=0.05)), ("只用 BTC 对冲", dict(hedge="btc"))]
    if i == "U3":
        return [("空头门槛 0.5%", dict(th=0.005)), ("空头门槛 3%", dict(th=0.03)), ("未来 90 天、门槛 3%", dict(horizon=90, th=0.03)), ("多头换成对冲篮子", dict(long_leg="basket"))]
    if i == "D1":
        return [("最多拿 7 天", dict(hold=7)), ("最多拿 14 天", dict(hold=14)), ("成交额门槛 200 万美元", dict(min_qv=2e6)), ("只用 BTC 对冲", dict(hedge="btc"))]
    return [("拿 14 天", dict(hold=14)), ("拿 60 天", dict(hold=60)), ("成交额门槛 200 万美元", dict(min_qv=2e6)), ("只用 BTC 对冲", dict(hedge="btc"))]


# ---------- 统计 ----------
def alpha2(y, X, lags=10):
    """y 对若干个因子回归，返回 (alpha 日均, alpha 的 t 值)，标准误用 Newey-West。"""
    d = pd.concat([pd.Series(y)] + [pd.Series(x) for x in X], axis=1).dropna()
    if len(d) < 60:
        return float("nan"), float("nan")
    yv = d.iloc[:, 0].values
    A = np.column_stack([np.ones(len(d))] + [d.iloc[:, j + 1].values for j in range(len(X))])
    b = np.linalg.lstsq(A, yv, rcond=None)[0]
    u = yv - A @ b
    Au = A * u[:, None]
    Sm = Au.T @ Au
    for k in range(1, lags + 1):
        G = Au[k:].T @ Au[:-k]
        Sm += (1.0 - k / (lags + 1.0)) * (G + G.T)
    Ai = np.linalg.inv(A.T @ A)
    V = Ai @ Sm @ Ai
    return b[0], b[0] / math.sqrt(V[0, 0])


def stat(spec, r):
    sp, out = pd.Timestamp(spec["split"]), {}
    for key, rr in (("all", r), ("train", r[r.index < sp]), ("test", r[r.index >= sp])):
        p = S.perf(rr)
        if len(rr) >= 60:
            a2, ta2 = alpha2(rr, [BTC.reindex(rr.index), EW30.reindex(rr.index)])
            p.update(alpha=a2 * 365, t_alpha=ta2)
        out[key] = p
    return out


def extras(spec, r, tr):
    wk = (1.0 + r).resample("W-SUN").prod() - 1.0
    wk = wk[wk != 0]
    win, loss = wk[wk > 0], wk[wk < 0]
    te = r[r.index >= pd.Timestamp(spec["split"])]
    eq = (1.0 + te).cumprod()
    return dict(total=float((1.0 + r).prod() - 1.0), total_test=float(eq.iloc[-1] - 1.0), mdd_test=float((eq / eq.cummax() - 1.0).min()),
                turnover=float(tr.sum() / (len(r) / 365.0)), week_win=float((wk > 0).mean()) if len(wk) else float("nan"),
                payoff=float(win.mean() / -loss.mean()) if len(loss) and len(win) else float("nan"),
                worst_week=float(wk.min()) if len(wk) else float("nan"), worst_day=float(r.min()))


def _mkt(i0, i1):
    """30 币等权篮子从第 i0 行收盘到第 i1 行收盘的涨跌幅。"""
    return float((1.0 + EW30.iloc[i0 + 1:i1 + 1].fillna(0.0)).prod() - 1.0)


def _px(tok_perps, i):
    """这个币在第 i 行用哪个合约（有价格、成交额最高的）。"""
    best, bq = None, -1.0
    for p in tok_perps:
        if p in _J and i < len(IDX) and pd.notna(EC[p].iloc[i]):
            q = ELIQ[p].iloc[i]
            q = 0.0 if pd.isna(q) else float(q)
            if q > bq:
                best, bq = p, q
    return best


def events_table(spec, **o):
    """
    每个事件一行：原始涨跌幅、同期 30 币等权篮子的涨跌幅、策略有没有真的开仓。
    只做描述用（回答“事件前后币价到底怎么走”），不参与判定。
    """
    W, _, info = book(spec, **o)
    start = pd.Timestamp(spec["start"])
    Wv = W[["E:" + p for p in EV]].values
    rows = []
    if spec["kind"] == "unlock":
        ev = info["ev"]
        for sl in SLUGS:
            for D in ev.index[ev[sl].values]:
                lo, hi = (D - pd.Timedelta(days=15), D - pd.Timedelta(days=1)) if spec["when"] == "pre" else (D - pd.Timedelta(days=1), D + pd.Timedelta(days=13))
                if lo < start or hi > IDX[-1]:
                    continue
                i0, i1 = IDX.get_loc(lo), IDX.get_loc(hi)
                p = _px(MAP[sl], i0)
                if p is None or pd.isna(EC[p].iloc[i1]):
                    continue
                size = float(A_INS.at[D, sl] / BASE15.at[D, sl])
                rows.append(dict(token=INFO.symbol[sl], key=sl, day=str(D.date()), perp=p, size=size, raw=float(EC[p].iloc[i1] / EC[p].iloc[i0] - 1.0), mkt=_mkt(i0, i1),
                                 traded=bool((Wv[i0:i1, _J[p]] != 0).any())))
    elif spec["kind"] == "ann":
        for tok, t in zip(info["events"].token, info["events"].time):
            i0 = IDX.get_loc(t.normalize())
            if t.normalize() < start or i0 == 0:
                continue
            p = _px(E.perps_of(tok), i0)
            if p is None:
                continue
            s = EC[p].iloc[i0:i0 + spec["hold"] + 1].dropna()
            i1 = IDX.get_loc(s.index[-1])
            prev = EC[p].iloc[i0 - 1]
            rows.append(dict(token=tok, key=tok, day=str(t.date()), perp=p, day0=float(EC[p].iloc[i0] / prev - 1.0) if pd.notna(prev) else float("nan"),
                             raw=float(s.iloc[-1] / s.iloc[0] - 1.0) if len(s) > 1 else float("nan"), mkt=_mkt(i0, i1), held_days=int(i1 - i0),
                             traded=bool((Wv[i0:i0 + spec["hold"], _J[p]] != 0).any())))
    return pd.DataFrame(rows)


_PLACEBO = {}


def placebo(spec, n=40, seed=20261127):
    """
    对照：同样的币、同样多的事件，日期换成随机的（只在合约满足流动性条件的日子里挑），重复 n 次，返回每次的 t。
    U1、U2 依次用同一个随机数发生器，所以两个一起算、算完存起来。
    """
    if not _PLACEBO:
        rng = np.random.default_rng(seed)
        EL = elig()
        for sp in (BY_ID["U1"], BY_ID["U2"]):
            ev0 = book(sp)[2]["ev"]
            ev0 = ev0[(ev0.index >= sp["start"]) & (ev0.index <= IDX[-1])]
            ts = []
            for _ in range(n):
                ev = pd.DataFrame(False, index=CAL, columns=SLUGS)
                for s_ in SLUGS:
                    m = int(ev0[s_].sum())
                    if not m:
                        continue
                    js = [_J[p] for p in MAP[s_] if p in _J]
                    days = IDX[EL[:, js].any(axis=1) & (IDX >= sp["start"])]
                    if len(days):
                        ev.loc[rng.choice(days, size=min(m, len(days)), replace=False), s_] = True
                act = window(ev, -15, -2) if sp["when"] == "pre" else window(ev, -1, 12)
                r, _ = S.simulate(short_book(to_perps(act, MAP, EL), 3), R_ALL, F=F_ALL, cost=S.COST, rebal=P.daily, start=sp["start"])
                ts.append(S.nw_t(r.values))
            _PLACEBO[sp["id"]] = np.array(ts)
    return _PLACEBO[spec["id"]]


def describe(spec):
    if spec["kind"] == "dilution":
        W, _, info = book(spec)
        w = W[W.index >= spec["start"]]
        act = (w.abs().sum(axis=1) > 0) & P.weekly[IDX >= pd.Timestamp(spec["start"])]
        sel = (IDX >= pd.Timestamp(spec["start"])) & P.weekly
        return dict(events=int(act.sum()), unit="周", n_short=float(info["XH"][sel].sum(axis=1).mean()), n_long=float(info["XL"][sel].sum(axis=1).mean()),
                    n_short_last=int(info["XH"][sel][-1].sum()), n_long_last=int(info["XL"][sel][-1].sum()))
    t = events_table(spec)
    if not len(t):
        return dict(events=0, unit="个", all=0)
    tr = t[t.traded]
    d = dict(events=int(len(tr)), unit="个", all=int(len(t)), tokens=int(tr.key.nunique()) if len(tr) else 0)
    for name, g in (("all", t), ("traded", tr)):
        g = g.dropna(subset=["raw"])
        if len(g):
            rel = g.raw - g.mkt
            d[name + "_stats"] = dict(n=int(len(g)), down=float((g.raw < 0).mean()), median=float(g.raw.median()), mean=float(g.raw.mean()),
                                      rel_down=float((rel < 0).mean()), rel_median=float(rel.median()), rel_mean=float(rel.mean()))
    if "day0" in t:
        g = t.dropna(subset=["day0"])
        d["day0"] = dict(n=int(len(g)), down=float((g.day0 < 0).mean()), median=float(g.day0.median()), mean=float(g.day0.mean()))
        d["held_days_median"] = float(t.held_days.median())
    d["by_year"] = {str(k): int(v) for k, v in tr.groupby(tr.day.str[:4]).size().items()} if len(tr) else {}
    if spec["kind"] == "unlock":
        d["by_size"] = {}
        for name, lo, hi in (("1–5%", 0.01, 0.05), ("5–10%", 0.05, 0.10), ("10% 以上", 0.10, 1e9)):
            g = t[(t["size"] >= lo) & (t["size"] < hi)]
            d["by_size"][name] = dict(n=int(len(g)), down=float((g.raw < 0).mean()), rel_mean=float((g.raw - g.mkt).mean()))
        ts = placebo(spec)
        real = S.nw_t(run(spec)[0].values)
        d["placebo"] = dict(n=int(len(ts)), mean=float(ts.mean()), std=float(ts.std()), min=float(ts.min()), max=float(ts.max()), not_worse=int((ts >= real).sum()))
    else:
        top = t.dropna(subset=["raw"]).sort_values("raw", ascending=False).head(4)
        d["squeezes"] = [dict(token=x.token, day=x.day, raw=float(x.raw), traded=bool(x.traded)) for x in top.itertuples()]
        r2 = run(spec, min_qv=2e6)[0]
        d["loose"] = dict(events=int(events_table(spec, min_qv=2e6).traded.sum()), ret=float(r2.mean() * 365), t=S.nw_t(r2.values), worst_day=float(r2.min()),
                          worst_week=float(((1.0 + r2).resample("W-SUN").prod() - 1.0).min()))
    return d


def evaluate(spec):
    r, tr = run(spec)
    st = stat(spec, r)
    res = dict(no=spec["no"], id=spec["id"], name=spec["name"], kind=spec["kind"], start=str(r.index[0].date()), end=str(r.index[-1].date()), split=spec["split"],
               stats=st, extras=extras(spec, r, tr))
    stress = {}
    for label, kw in (("成本翻倍", dict(cost_mult=2.0)), ("晚一天执行", dict(delay=1)), ("成本三倍", dict(cost_mult=3.0)), ("零成本", dict(cost_mult=0.0))):
        s2 = stat(spec, run(spec, **kw)[0])["all"]
        stress[label] = dict(ret=s2["ret"], t=s2["t"], sharpe=s2["sharpe"])
    var = {}
    for label, kw in variants(spec):
        s2 = stat(spec, run(spec, **kw)[0])["all"]
        var[label] = dict(ret=s2["ret"], t=s2["t"], sharpe=s2["sharpe"])
    res.update(stress=stress, variants=var)
    z = dict(cost_mult=0.0)
    sp_, sf = run(spec, part="short", fund=False, **z)[0], run(spec, part="short", **z)[0]
    lp, lf = run(spec, part="long", fund=False, **z)[0], run(spec, part="long", **z)[0]
    res["parts"] = dict(short_price=float(sp_.mean() * 365), short_fund=float((sf - sp_).mean() * 365), long_price=float(lp.mean() * 365),
                        long_fund=float((lf - lp).mean() * 365), cost=st["all"]["ret"] - stress["零成本"]["ret"])
    W = book(spec)[0]
    w = W[W.index >= spec["start"]]
    gross = w.abs().sum(axis=1)
    nshort = (w[["E:" + p for p in EV]] < 0).sum(axis=1)
    res["coverage"] = dict(days_in_market=float((gross > 0).mean()), avg_gross=float(gross.mean()), avg_gross_active=float(gross[gross > 0].mean()) if (gross > 0).any() else 0.0,
                           avg_shorts_active=float(nshort[nshort > 0].mean()) if (nshort > 0).any() else 0.0)
    res["describe"] = describe(spec)
    a, trn, te = st["all"], st["train"], st["test"]
    g = lambda d, k: d.get(k, float("nan"))
    vt, vr = [v["t"] for v in var.values()], [v["ret"] for v in var.values()]
    same_sign = all(x > 0 for x in vr)
    two_thirds = sum(1 for x in vt if x >= 1.5) >= math.ceil(len(vt) * 2 / 3)
    stress_ok = all(stress[x]["ret"] > 0 for x in stress if x != "零成本")
    both_pos = g(trn, "ret") > 0 and g(te, "ret") > 0
    c = {"全样本 t ≥ %.1f" % HURDLE: a["t"] >= HURDLE,
         "两段都为正且 t ≥ 2": bool(both_pos and g(trn, "t") >= 2.0 and g(te, "t") >= 2.0),
         "对市场回归后的超额 t ≥ 2": a["t_alpha"] >= 2.0,
         "邻近变体全部为正且三分之二 t ≥ 1.5": same_sign and two_thirds,
         "压力测试后仍为正": stress_ok}
    enough = res["describe"]["events"] >= MIN_EVENTS
    if not enough:
        verdict = "失败"
    elif all(c.values()):
        verdict = "通过"
    elif a["t"] >= 2.0 and both_pos and a["t_alpha"] >= 2.0 and stress_ok and same_sign:
        verdict = "待观察"
    else:
        verdict = "失败"
    res.update(checks=c, enough_events=bool(enough), verdict=verdict,
               key=dict(t_all=a["t"], t_train=g(trn, "t"), t_test=g(te, "t"), ret_train=g(trn, "ret"), ret_test=g(te, "ret")))
    yr = {}
    for y in sorted(set(r.index.year)):
        x = r[r.index.year == y]
        if len(x) > 20:
            eq = (1 + x).cumprod()
            yr[int(y)] = dict(ret=float(eq.iloc[-1] - 1), mdd=float((eq / eq.cummax() - 1).min()))
    res["yearly"] = yr
    return res, r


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
