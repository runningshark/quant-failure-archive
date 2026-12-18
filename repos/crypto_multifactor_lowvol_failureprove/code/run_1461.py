"""第 1461 条主程序：独立重写 → 和原作者结果比 → 我们的检验。输出 results/。

用法：python run_1461.py <原作者仓库目录（含解压后的 data/raw 与已提交的 artifacts）> <前向数据目录> <输出目录>
（get_data.py 会准备好前两个目录：work/author 和 work/fwd）
"""
from __future__ import annotations

import hashlib
import warnings
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r1461_core as C  # noqa: E402

warnings.filterwarnings("ignore", category=RuntimeWarning)  # 早期全空行的 median 警告

AUTH = Path(sys.argv[1]).resolve()
FWD = Path(sys.argv[2]).resolve()
OUT = Path(sys.argv[3]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
R: dict = {}

# 1. 冻结数据哈希（自己算，不用原作者的 verify.py）
man = pd.read_csv(AUTH / "data/metadata/freeze_manifest.csv")
raw_rows = man[man["path"].str.startswith("raw/")]
bad = 0
for _, r in raw_rows.iterrows():
    p = AUTH / "data" / r["path"]
    if not p.exists() or hashlib.sha256(p.read_bytes()).hexdigest() != r["sha256"]:
        bad += 1
R["freeze_raw_files"] = int(len(raw_rows))
R["freeze_raw_mismatch"] = bad
print("freeze raw files", len(raw_rows), "mismatch", bad)

# 2. 独立重写
kl, fund = C.read_raw(AUTH / "data/raw")
P = C.panels(kl, fund)
uni = C.universe(kl)
alpha, fz = C.scores(P)
dates = P["close"].index[P["close"].index >= pd.Timestamp("2020-09-01")]
dates = dates[dates <= pd.Timestamp("2026-10-31")]
T = C.targets(alpha, fz, uni, dates)
bt = C.backtest(T, P, dates)
bt.to_csv(OUT / "nav_rewrite.csv")

# 2b. 和原作者已提交的结果比
au = pd.read_csv(AUTH / "artifacts/stage0_data/universe/monthly_universe.csv")
au = au[au["universe_flag"] == 1].groupby("month")["symbol"].apply(set).to_dict()
months = sorted(set(au) & {str(d.to_period("M")) for d in dates})
same = sum(len(au[m] & set(uni.get(m, []))) for m in months)
tot = sum(len(au[m]) for m in months)
R["universe_overlap"] = {"months": len(months), "author_slots": tot, "same": same,
                         "months_identical": sum(au[m] == set(uni.get(m, [])) for m in months)}
an = pd.read_csv(AUTH / "artifacts/stage2_portfolio/final/nav.csv", parse_dates=["date"]).set_index("date")
j = pd.concat([bt["net"], an["net_ret"]], axis=1, keys=["mine", "author"]).dropna()
R["vs_author_nav"] = {
    "days": int(len(j)),
    "corr": float(j.corr().iloc[0, 1]),
    "max_abs_diff": float((j["mine"] - j["author"]).abs().max()),
    "nav_end_mine": float(bt["nav"].iloc[-1]),
    "nav_end_author": float(an["nav"].iloc[-1]),
}
print("vs author", R["vs_author_nav"], R["universe_overlap"])

# 3. 我们的检验
net = bt["net"]
btc = P["close"]["BTCUSDT"].pct_change(fill_method=None).reindex(dates).fillna(0.0)
ew = C.ew_pool(P, uni, dates)
pd.DataFrame({"btc": btc, "ew_pool": ew}).to_csv(OUT / "benchmarks.csv")
R["full"] = C.summ(net)
R["btc_hold"] = C.summ(btc)
R["ew_pool_hold"] = C.summ(ew)
R["alpha_vs_ew_pool"] = C.nw_alpha(net, ew)
R["alpha_vs_btc"] = C.nw_alpha(net, btc)
R["mean_net"] = C.nw_alpha(net, None)
cut = pd.Timestamp("2024-07-01")
for nm, m in (("train", net.index < cut), ("valid", net.index >= cut)):
    R[nm] = C.summ(net[m])
    R[nm]["alpha_vs_ew_pool"] = C.nw_alpha(net[m], ew[m])
    R[nm]["alpha_vs_btc"] = C.nw_alpha(net[m], btc[m])
    R[nm]["btc_total_ret"] = float((1 + btc[m]).prod() - 1)
    R[nm]["ew_pool_total_ret"] = float((1 + ew[m]).prod() - 1)
R["valid_from_2025"] = C.summ(net[net.index >= pd.Timestamp("2025-01-01")])
R["cost_x2"] = C.summ(C.backtest(T, P, dates, cost_rate=0.0018)["net"])
R["delay_1d"] = C.summ(C.backtest(T, P, dates, delay=2)["net"])
yr = {}
for y, g in net.groupby(net.index.year):
    yr[int(y)] = {"strategy": float((1 + g).prod() - 1), "btc": float((1 + btc[g.index]).prod() - 1),
                  "ew_pool": float((1 + ew[g.index]).prod() - 1)}
R["yearly"] = yr
R["cost_total"] = float(bt["cost"].sum())
R["funding_total"] = float(bt["funding"].sum())

TL = C.targets(alpha, fz, uni, dates, side="ls")
ls = C.backtest(TL, P, dates)
ls.to_csv(OUT / "nav_long_short.csv")
R["long_short"] = C.summ(ls["net"])
R["long_short"]["mean"] = C.nw_alpha(ls["net"], None)
R["long_short"]["valid"] = C.summ(ls["net"][ls.index >= cut])

# 4. 前向（2026-11，只报告）
if (FWD / "klines").exists():
    kl2, fund2 = C.read_raw(FWD)
    for s, df in kl2.items():
        if s in kl:
            kl2[s] = pd.concat([kl[s], df]).drop_duplicates("ts").sort_values("ts").reset_index(drop=True)
    for s, df in kl.items():
        kl2.setdefault(s, df)
    fund2 = pd.concat([fund, fund2]).drop_duplicates(["symbol", "calc_time"])
    P2 = C.panels(kl2, fund2)
    uni2 = C.universe(kl2)
    a2, fz2 = C.scores(P2)
    d2 = P2["close"].index[P2["close"].index >= pd.Timestamp("2020-09-01")]
    T2 = C.targets(a2, fz2, uni2, d2)
    b2 = C.backtest(T2, P2, d2)
    seg = b2["net"][b2.index >= pd.Timestamp("2026-11-01")]
    btc2 = P2["close"]["BTCUSDT"].pct_change(fill_method=None).reindex(seg.index).fillna(0.0)
    ew2 = C.ew_pool(P2, uni2, seg.index)
    R["forward_2026_11"] = {"days": int(len(seg)), "strategy": float((1 + seg).prod() - 1),
                            "btc": float((1 + btc2).prod() - 1), "ew_pool": float((1 + ew2).prod() - 1),
                            "same_as_frozen_until_oct": float((b2["net"].reindex(net.index) - net).abs().max())}

# 判定
R["verdict"] = {
    "A_alpha_vs_ew_pool_t_lt_3": R["alpha_vs_ew_pool"]["t"] < 3.0,
    "B_alpha_vs_btc_t_lt_3": R["alpha_vs_btc"]["t"] < 3.0,
    "C_valid_net_le_0": R["valid"]["total_ret"] <= 0,
}
R["verdict"]["failed"] = any(R["verdict"].values())
(OUT / "results.json").write_text(json.dumps(R, ensure_ascii=False, indent=2, default=float))
print("verdict", R["verdict"])
