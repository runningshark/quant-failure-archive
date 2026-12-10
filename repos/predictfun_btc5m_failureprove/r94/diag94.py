# -*- coding: utf-8 -*-
"""第九十四轮的登记外描述（不参与判定）：
  A. abrownfox001 在 Polymarket 上每月的开盘前挂单参数（买价、卖价、时点、开盘前卖掉的比例）
  B. 他 11 月只做一边的那些期：做的那一边和成交前 BTC 涨跌的关系、那一边赢的比例（用币安收盘价代替 Polymarket 的结算）
  C. predict.fun 11-02 到 11-15：两边都挂 0.50 / 0.48、谁先成交算谁，先成交那一边和前 5 分钟涨跌的关系
  D. 本轮两条挂单规则开盘前卖掉的比例
用法：python diag94.py <abrownfox001_activity.json> <本轮数据目录> <第九十二轮数据目录>
"""
import os, sys, json, math, time, collections
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import eng94

ACT, D94, D92 = sys.argv[1], sys.argv[2], sys.argv[3]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
R = {}; lines = []
def say(*a):
    s = " ".join(str(x) for x in a); print(s); lines.append(s)

A = json.load(open(ACT))
T = [r for r in A if r["type"] == "TRADE" and (r.get("event_slug") or "").startswith("btc-updown-5m-")]
by = collections.defaultdict(list)
for r in T: by[int(r["event_slug"].split("-")[-1])].append(r)

# A. 每月参数
say("A. 他每月的 BTC 5 分钟盘（开盘前 = 成交时间早于这一期开始）")
R["monthly"] = {}
mon = collections.defaultdict(list)
for s, L in by.items(): mon[time.strftime("%Y-%m", time.gmtime(s))].append((s, L))
for m in sorted(mon):
    S = mon[m]
    pb = [(r["timestamp"] - s, r["price"], r["size"]) for s, L in S for r in L if r["side"] == "BUY" and r["timestamp"] < s]
    ps = [(r["timestamp"] - s, r["price"], r["size"]) for s, L in S for r in L if r["side"] == "SELL" and r["timestamp"] < s]
    sh = lambda x: sum(v[2] for v in x)
    wp = lambda x: sum(v[1] * v[2] for v in x) / sh(x) if x else None
    med = lambda x, k: float(np.median([v[k] for v in x])) if x else None
    days = len(set(s // 86400 for s, _ in S))
    row = dict(slots=len(S), days=days, slots_per_day=len(S) / days, pre_buy_shares=sh(pb), pre_buy_vwap=wp(pb), pre_buy_median_px=med(pb, 1),
               pre_buy_median_t=med(pb, 0), pre_sell_shares=sh(ps), pre_sell_vwap=wp(ps), pre_sell_median_px=med(ps, 1), pre_sell_median_t=med(ps, 0),
               sold_before_open=sh(ps) / sh(pb) if pb else None, shares_per_slot=sh(pb) / len(S))
    R["monthly"][m] = row
    say("  %s 期数 %4d（每天 %.0f）开盘前买 %7.0f 股 均价 %.3f 中位时点 %5.0f 秒 | 卖 均价 %.3f 中位时点 %4.0f 秒 | 开盘前卖掉 %.0f%% | 每期 %.0f 股" %
        (m, len(S), row["slots_per_day"], row["pre_buy_shares"], row["pre_buy_vwap"], row["pre_buy_median_t"], row["pre_sell_vwap"] or float("nan"),
         row["pre_sell_median_t"] or float("nan"), 100 * (row["sold_before_open"] or 0), row["shares_per_slot"]))

# B. 11 月只做一边的期
BN = [eng94.load_binance(D94), eng94.load_binance(D92)]
def close(k):
    for b in BN:
        i = k - b["t0"]
        if 0 <= i < len(b["close"]) and b["close"][i] > 0: return float(b["close"][i])
    return None
rows = []
for s, L in sorted(by.items()):
    if close(s - 700) is None or close(s + 300) is None: continue
    b = [r for r in L if r["side"] == "BUY" and r["timestamp"] < s]
    if not b: continue
    sh = collections.Counter()
    for r in b: sh[r["outcome"]] += r["size"]
    first = min(b, key=lambda r: r["timestamp"])
    main = "Up" if sh["Up"] >= sh["Down"] else "Down"
    m5 = math.log(close(first["timestamp"] - 1) / close(first["timestamp"] - 301))
    m60 = math.log(close(first["timestamp"] - 1) / close(first["timestamp"] - 61))
    out = "Up" if close(s + 299) > close(s - 1) else "Down"
    rows.append(dict(two=bool(sh["Up"] and sh["Down"]), main=main, m5=m5, m60=m60, out=out))
def frac(x):
    x = [v for v in x if v is not None]; n = len(x); p = float(np.mean(x)) if n else float("nan")
    return dict(n=n, p=p, z=(p - 0.5) / math.sqrt(0.25 / n) if n else None)
one = [r for r in rows if not r["two"]]
R["his_nov"] = dict(slots=len(rows), both_sides=frac([r["two"] for r in rows]),
                    follows_5m=frac([((r["main"] == "Up") == (r["m5"] > 0)) if r["m5"] != 0 else None for r in one]),
                    follows_60s=frac([((r["main"] == "Up") == (r["m60"] > 0)) if r["m60"] != 0 else None for r in one]),
                    side_wins_binance_proxy=frac([r["main"] == r["out"] for r in one]))
say("B. 他 11-01 到 11-29 有开盘前买入的 %d 期：" % len(rows), json.dumps(R["his_nov"], ensure_ascii=False))

# C. predict.fun 两边都挂、谁先成交算谁
B94 = BN[0]; S, info = eng94.load_slots(D94)
R["pf_first_fill"] = {}
for bp in (0.50, 0.48):
    for strict in (True, False):
        res = []
        for s in S:
            for Tt in range(-299, -5):
                rr = s["pre"].get(Tt)
                if not rr: continue
                u = eng94.hit(rr, "bu", bp, strict); d = eng94.hit(rr, "bd", bp, strict)
                if u or d:
                    if u and d: break
                    side = 1 if u else 2
                    i1 = s["start"] + Tt - 1 - B94["t0"]
                    mom = math.log(B94["close"][i1] / B94["close"][i1 - 300])
                    if mom != 0: res.append(((side == 1) == (mom < 0), (side == 1) == (s["up"] == 1.0)))
                    break
        r = np.array(res, float); k = "b%.2f_%s" % (bp, "cons" if strict else "opt")
        R["pf_first_fill"][k] = dict(n=len(r), contrarian_5m=float(r[:, 0].mean()), side_wins=float(r[:, 1].mean()))
        say("C. predict.fun 两边挂 %.2f（%s）：先成交 %d 期，和前 5 分钟涨跌反向 %.3f，先成交那一边赢 %.3f" %
            (bp, "保守" if strict else "乐观", len(r), r[:, 0].mean(), r[:, 1].mean()))

# D. 本轮挂单规则开盘前卖掉的比例
R["sold_ratio"] = {}
for kind, code in (("F", "350_OF"), ("R", "351_OR")):
    for strict in (True, False):
        bs = ss = 0.0
        for s in S:
            lg = []; eng94.sim_os(s, eng94.sides_of(s, B94, kind), strict, log=lg)
            bs += sum(x[4] for x in lg if x[1] == "buy"); ss += sum(x[4] for x in lg if x[1] == "sell")
        R["sold_ratio"]["%s_%s" % (code, "cons" if strict else "opt")] = dict(bought_per_slot=bs / len(S), sold_per_slot=ss / len(S), ratio=ss / bs)
        say("D. %s %s：每期买 %.1f 股、开盘前卖掉 %.1f 股（%.0f%%）" % (code, "保守" if strict else "乐观", bs / len(S), ss / len(S), 100 * ss / bs))
json.dump(R, open(os.path.join(OUT, "diag94.json"), "w"), indent=1, ensure_ascii=False)
open(os.path.join(OUT, "diag94.txt"), "w").write("\n".join(lines) + "\n")
