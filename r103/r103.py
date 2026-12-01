# -*- coding: utf-8 -*-
"""第一百零三轮（第 377–378 条）：期货到期结算窗口做空 1 小时。规则见《事先登记_第一百零三轮.md》。用法：python3 r103.py [count]"""
import datetime as dt, json, math, os, sys
import numpy as np, pandas as pd
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data")
FEE, HURDLE, SPLIT = 0.001, 3.85, pd.Timestamp("2023-01-01")
LON = ZoneInfo("Europe/London")
START, END = pd.Timestamp("2019-09-01"), pd.Timestamp("2026-10-31")


def easter(y):
    a = y % 19; b = y // 100; c = y % 100; d = b // 4; e = b % 4; f = (b + 8) // 25; g = (b - f + 1) // 3; h = (19 * a + b - d - g + 15) % 30
    i = c // 4; k = c % 4; l = (32 + 2 * e + 2 * i - h - k) % 7; m = (a + 11 * h + 22 * l) // 451; mo = (h + l - 7 * m + 114) // 31; da = ((h + l - 7 * m + 114) % 31) + 1
    return dt.date(y, mo, da)


def holiday(d):
    return d == easter(d.year) - dt.timedelta(days=2) or (d.month == 12 and d.day in (25, 26)) or (d.month == 1 and d.day == 1)


def last_friday(y, m):
    d = (dt.date(y + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1))
    while d.weekday() != 4: d -= dt.timedelta(days=1)
    return d


def cme_days():
    out = []
    for p in pd.period_range("2017-12", "2026-10", freq="M"):
        d = last_friday(p.year, p.month)
        while holiday(d) or d.weekday() >= 5: d -= dt.timedelta(days=1)
        out.append(d)
    return out


def quarterly_days():
    return [last_friday(p.year, p.month) for p in pd.period_range("2020-09", "2026-10", freq="M") if p.month in (3, 6, 9, 12)]


def hourly(sym):
    x = pd.read_csv(os.path.join(D, "%s_1h.csv" % sym)); x.index = pd.to_datetime(x.t.astype(np.int64), unit="ms"); return x[["o", "c"]].astype(float)


def window_cme(d):
    s = dt.datetime(d.year, d.month, d.day, 15, tzinfo=LON).astimezone(dt.timezone.utc).replace(tzinfo=None); return pd.Timestamp(s)


def window_q(d):
    return pd.Timestamp(dt.datetime(d.year, d.month, d.day, 7))


def trades(kind, sym="BTCUSDT", extra=0, fee=FEE, days=None):
    H = hourly(sym); days = days if days is not None else (cme_days() if kind == "CM1" else quarterly_days())
    wf = window_cme if kind == "CM1" else window_q; rows = []
    for d in days:
        t0 = wf(d); t1 = t0 + pd.Timedelta(hours=extra)
        if t0 < START or t0 > END or t0 not in H.index or t1 not in H.index: continue
        g = -(H.c[t1] / H.o[t0] - 1); rows.append(dict(day=str(d), t=t0, gross=g, net=g - 2 * fee))
    return pd.DataFrame(rows)


def mt(x):
    x = np.asarray(x, float); return (float(x.mean()), float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x))))) if len(x) > 2 else (float("nan"), float("nan"))


def control(kind, sym="BTCUSDT"):
    """其余周五同一时段做空（不扣成本）的平均，和结算日的差。"""
    ev = set(cme_days() if kind == "CM1" else quarterly_days())
    fr = [d.date() for d in pd.date_range(START, END, freq="W-FRI") if d.date() not in ev]
    C = trades(kind, sym, fee=0.0, days=fr); E = trades(kind, sym, fee=0.0)
    diff = E.gross.mean() - C.gross.mean(); se = math.sqrt(E.gross.var(ddof=1) / len(E) + C.gross.var(ddof=1) / len(C))
    return dict(n_ctrl=len(C), ctrl_mean=float(C.gross.mean()), event_gross=float(E.gross.mean()), diff=float(diff), t_diff=float(diff / se))


def evaluate(kind):
    T = trades(kind); m, t = mt(T.net); tr = T.t < SPLIT; m1, t1 = mt(T.net[tr]); m2, t2 = mt(T.net[~tr]); mc, tc = mt(trades(kind, fee=2 * FEE).net)
    V = {"换成 ETH": mt(trades(kind, "ETHUSDT").net), "窗口结束后再拿 1 小时": mt(trades(kind, extra=1).net)}
    ctl = control(kind)
    o = dict(id=kind, n=len(T), mean=m, t=t, median=float(T.net.median()), win=float((T.net > 0).mean()), gross=float(T.gross.mean()),
             n_train=int(tr.sum()), mean_train=m1, t_train=t1, n_test=int((~tr).sum()), mean_test=m2, t_test=t2, mean_cost2=mc, t_cost2=tc,
             variants={k: dict(mean=v[0], t=v[1]) for k, v in V.items()}, control=ctl, start=str(T.t.min()), end=str(T.t.max()))
    ch = {"t ≥ %.2f" % HURDLE: t >= HURDLE, "训练、验证 t 都 ≥ 2": t1 >= 2 and t2 >= 2, "成本翻倍 t ≥ 2": tc >= 2,
          "变体都为正、结算日比其余周五弱": all(v[0] > 0 for v in V.values()) and ctl["diff"] > 0}
    o["checks"] = {a: bool(b) for a, b in ch.items()}
    o["verdict"] = "通过" if all(ch.values()) else ("待观察" if (t >= 2 and m1 > 0 and m2 > 0) else "失败")
    return o, T


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "count":
        for k in ("CM1", "BQ1"):
            T = trades(k); print(k, len(T), T.t.min(), T.t.max(), list(T.t.dt.hour.value_counts().items()))
        print("CME 遇假日提前的：", [str(d) for d, p in zip(cme_days(), pd.period_range("2017-12", "2026-10", freq="M")) if d != last_friday(p.year, p.month)])
        sys.exit()
    R = {}
    for k, no in (("CM1", 377), ("BQ1", 378)):
        o, T = evaluate(k); o["no"] = no; R[k] = o; T.to_csv(os.path.join(HERE, "trades103_%s.csv" % k), index=False)
        print(no, k, o["verdict"], {a: (round(b, 5) if isinstance(b, float) else b) for a, b in o.items() if a not in ("variants", "control", "checks")})
        print("   变体", {a: (round(b["mean"], 5), round(b["t"], 2)) for a, b in o["variants"].items()}, "\n   对照", {a: round(b, 5) if isinstance(b, float) else b for a, b in o["control"].items()})
    json.dump(R, open(os.path.join(HERE, "results103.json"), "w"), ensure_ascii=False, indent=1, default=str)
