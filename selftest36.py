"""第三十六轮 · 自检和要报告的附加数字。"""
import json, os, numpy as np, pandas as pd
import events36 as E, run36 as R
HERE = os.path.dirname(os.path.abspath(__file__)); out = {}; lines = []
def say(ok, s): lines.append(("通过 " if ok else ("没通过 " if ok is False else "   ")) + s)
T = {g: pd.read_csv(os.path.join(HERE, "results", f"trades36_{g}.csv"), parse_dates=["t0"]) for g in "AB"}
EV = {g: pd.read_csv(os.path.join(HERE, "data", f"events_{g}.csv"), parse_dates=["t0"]) for g in "AB"}
# 1. 未来函数：把 1 小时数据截到信号那一根为止，入场位置不变
rng = np.random.default_rng(36); bad = n = 0
for g in "AB":
    for e in EV[g].sample(40, random_state=36).itertuples():
        h1 = E.hourly(E.load(e.symbol)); w, _ = R.window(h1, e.t0); i0 = w.index.get_loc(e.t0); full = R.entries(w, i0, g)
        for cut in rng.integers(i0, i0 + 25, size=6):
            w2 = w.iloc[: cut + 1]
            try: part = R.entries(w2, i0, g)
            except IndexError: part = None
            for k, b in full.items():
                n += 1
                if b is not None and b <= cut:
                    # 截到 cut 为止重算：凡是 ≤ cut 的入场都应该原样出现
                    O, C = w2.open.to_numpy(), w2.close.to_numpy(); r = R.rsi(C)
                    if k.startswith("A1"): got = next((j for j in range(i0 + 1, min(cut, i0 + 24) + 1) if C[j] > O[j]), None)
                    elif k.startswith("A2"): got = next((j for j in range(i0, min(cut, i0 + 24) + 1) if r[j - 1] <= 30 < r[j]), None)
                    else: got = i0
                    bad += got != b
say(bad == 0, f"1. 未来函数：80 个事件、{n} 个（入场, 截断时刻）重算，不一致 {bad} 个")
# 2. 换一种写法逐笔核对（pandas 直接取数，不用主程序的函数）
def alt(g, row):
    d = E.load(row.symbol); h = d.reindex(pd.date_range(d.index[0], d.index[-1], freq="h")); c = h.close.ffill()
    rule, hold = row.rule.split(" · 持有 "); hold = int(hold.split()[0]); t_b = row.t0 + pd.Timedelta(hours=int(row.delay))
    pe = c[t_b]; t_x = t_b + pd.Timedelta(hours=hold); px = c[t_x]
    if "止损" in rule:
        seg = h.loc[t_b + pd.Timedelta(hours=1): t_x]; lo = seg.low.fillna(c); op = seg.open.fillna(c); hit = lo[lo <= pe * 0.85]
        if len(hit): t_x = hit.index[0]; px = min(pe * 0.85, op[t_x])
    f = E.load_funding(row.symbol); t_in, t_out = t_b + pd.Timedelta(hours=1), t_x + pd.Timedelta(hours=1); fp = 0.0
    for ft, rate in f.items():
        fr = ft.round("min")
        if t_in <= fr < t_out: fp += rate * c[fr.floor("h") - pd.Timedelta(hours=1)] / pe
    return (px - pe) / pe - 0.002 - fp
mx = 0.0; k = 0
for g in "AB":
    for row in T[g][T[g].traded].sample(150, random_state=7).itertuples(): mx = max(mx, abs(alt(g, row) - row.ret)); k += 1
say(mx < 1e-9, f"2. 换一种写法逐笔核对：{k} 笔，最大差 {mx:.1e}")
# 3. RSI 和 pandas 的 Wilder 写法核对
c = E.load("BTCUSDT").close.to_numpy()[:3000] if os.path.exists(os.path.join(HERE, "data", "h1", "BTCUSDT.csv")) else E.load(EV["A"].symbol[0]).close.to_numpy()[:3000]
d = pd.Series(c).diff(); up, dn = d.clip(lower=0), (-d).clip(lower=0)
au = pd.concat([pd.Series([up[1:15].mean()], index=[14]), up[15:]]).ewm(alpha=1 / 14, adjust=False).mean(); ad = pd.concat([pd.Series([dn[1:15].mean()], index=[14]), dn[15:]]).ewm(alpha=1 / 14, adjust=False).mean()
ref = 100 - 100 / (1 + au / ad); mine = R.rsi(c); dmax = float(np.nanmax(np.abs(mine[14:] - ref.to_numpy())))
say(dmax < 1e-9, f"3. RSI(14) 和另一种写法核对：最大差 {dmax:.1e}")
# 4. 手工 K 线
idx = pd.date_range("2025-01-01", periods=24 * 30 + 97, freq="h"); i0 = 24 * 30
C = np.full(len(idx), 100.0); C[i0] = 40; C[i0 + 1] = 38; C[i0 + 2] = 39; C[i0 + 3] = 45; C[i0 + 4:] = 50
O = np.roll(C, 1); O[0] = 100; w = pd.DataFrame({"open": O, "high": np.maximum(O, C), "low": np.minimum(O, C), "close": C}, index=idx)
ent = R.entries(w, i0, "A"); t = R.trade(w, pd.Series(dtype=float), i0, 24, None, 0.001); t2 = R.trade(w, pd.Series(dtype=float), i0, 24, 0.15, 0.001)
ok = ent["A0 触发就买"] == i0 and ent["A1 第一根阳线"] == i0 + 2 and abs(t["ret"] - (50 / 40 - 1 - 0.002)) < 1e-12
w.iloc[i0 + 1, w.columns.get_loc("low")] = 33; t3 = R.trade(w, pd.Series(dtype=float), i0, 24, 0.15, 0.001)
ok = ok and t3["stopped"] and abs(t3["ret"] - (-0.15 - 0.002)) < 1e-12 and not t2["stopped"]
say(ok, f"4. 手工 K 线：第一根阳线在第 {ent['A1 第一根阳线'] - i0} 根（应为 2）；买 40 卖 50 净收益 {t['ret']:+.4f}（应为 +0.2480）；止损单 {t3['ret']:+.4f}（应为 -0.1520）")
# 5. 事件定义重数一遍
for g in "AB":
    ev, _ = E.find_events(g); same = len(ev) == len(EV[g]) and (ev.t0.values == EV[g].t0.values).all()
    say(bool(same), f"5{g}. 事件重找一遍：{len(ev)} 个，和登记的 {dict(A=203, B=1215)[g]} 个{'一致' if len(ev) == dict(A=203, B=1215)[g] else '不一致'}")
# ---- 附加数字 ----
a = T["A"][T["A"].rule == "A0 触发就买 · 持有 24 小时"].sort_values("ret")
out["A_top"] = [(r.symbol, str(r.t0), round(r.ret, 3)) for r in a.tail(8).itertuples()]; out["A_bottom"] = [(r.symbol, str(r.t0), round(r.ret, 3)) for r in a.head(5).itertuples()]
x = a.ret.to_numpy(); out["A0_24_trim"] = {"去掉最好的 5 笔后的平均": float(np.sort(x)[:-5].mean()), "去掉最好的 10 笔": float(np.sort(x)[:-10].mean()), "最好 5 笔占总和": float(np.sort(x)[-5:].sum() / x.sum()), "超过 +100% 的笔数": int((x > 1).sum())}
say(None, f"A0 持有 24 小时：最好的几笔 {out['A_top']}")
say(None, f"A0 持有 24 小时：{out['A0_24_trim']}；最差的几笔 {out['A_bottom']}")
# 数据提前结束的 2 次
rows = []
for f in sorted(os.listdir(os.path.join(HERE, "data", "h1"))):
    sym = f[:-4]; d = E.load(sym)
    if len(d) < 50: continue
    h = E.hourly(d); tr = E.triggers(h, "A")
    for t0 in tr:
        if E.START <= t0 <= E.END and not ((tr < t0) & (tr > t0 - E.GAP)).any() and t0 - E.listing(sym) >= E.HIST and d.index[-1] < t0 + E.POST:
            rows.append((sym, str(t0), float(h.close[t0]), str(d.index[-1]), float(d.close.iloc[-1]), round(float(d.close.iloc[-1] / h.close[t0] - 1), 3)))
out["A_ended_early"] = rows; say(None, f"A 组数据提前结束的：（合约, 触发, 触发收盘价, 最后一根, 最后收盘价, 之后涨跌）{rows}")
# B：之后 72 小时内有没有翻倍触发；和 268 次的重叠
ev24 = pd.read_csv(os.path.join(HERE, "data", "events24.csv"), parse_dates=["t0"]); dbl = 0; ov = []
for e in EV["B"].itertuples():
    h = E.hourly(E.load(e.symbol)); c = h.close; seg = c.loc[e.t0: e.t0 + pd.Timedelta(hours=72)]; prev = c.shift(24).loc[seg.index]
    d2 = bool((seg >= 2 * prev).any()); dbl += d2
    m = ev24[(ev24.symbol == e.symbol) & (ev24.t0 >= e.t0) & (ev24.t0 <= e.t0 + pd.Timedelta(hours=72))]
    ov.append(len(m) > 0)
ov = np.array(ov); out["B_double_share"] = dbl / len(EV["B"]); out["B_overlap268"] = int(ov.sum())
Mb = R.matrix(T["B"], "ret", "B"); t0b = pd.DatetimeIndex(Mb.index.get_level_values("t0"))
key = pd.MultiIndex.from_frame(EV["B"][["t0", "symbol"]]); ovs = pd.Series(ov, index=key).reindex(Mb.index).to_numpy()
out["B_ex_overlap"] = {c: (float(Mb[c][~ovs].mean()), float(R.cluster_t(Mb[c][~ovs].to_numpy()[:, None], R.weeks(t0b[~ovs]))[2][0])) for c in Mb.columns}
out["B_overlap_only"] = {c: float(Mb[c][ovs].mean()) for c in Mb.columns}
say(None, f"B 组：之后 72 小时内出现“24 小时翻倍”的占 {out['B_double_share']:.1%}；和 268 次翻倍事件重叠 {out['B_overlap268']} 个")
say(None, f"B 组去掉重叠的以后（平均, t）：{ {k: (round(v[0], 4), round(v[1], 2)) for k, v in out['B_ex_overlap'].items()} }")
say(None, f"B 组只看重叠的那些（平均）：{ {k: round(v, 4) for k, v in out['B_overlap_only'].items()} }")
bad = [l for l in lines if l.startswith("没通过")]; lines.append("自检：" + ("全部通过" if not bad else f"{len(bad)} 项没通过"))
open(os.path.join(HERE, "results", "selftest36.log"), "w", encoding="utf-8").write("\n".join(lines) + "\n"); json.dump(out, open(os.path.join(HERE, "results", "extra36.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n".join(lines))
