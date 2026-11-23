# -*- coding: utf-8 -*-
"""套息：买现货 + 做空等量永续合约，价格涨跌互相抵消，只收资金费。它不走通用引擎，自己记账。"""
from core import data
from core.data import stamp

META = dict(
    id="s06_carry", name="资金费套息", timeframe="1d", family="套息", verdict="收益变薄", order=6,
    summary="不赌方向：买入现货并做空等量的永续合约，收取多头付给空头的资金费。",
    logic=[("方向", "不判断方向，多空对冲"), ("入场", "近 N 天平均资金费率（折成年化）高于门槛时建仓"),
           ("止损", "没有价格止损；真实操作中要盯合约保证金，价格大涨时空单可能被强平"),
           ("仓位", "账户的一半买现货，另一半做合约保证金（名义仓位 = 账户的 50%）"),
           ("出场", "近 N 天平均资金费率低于门槛时平仓")],
    params=[dict(key="days", name="平均天数", value=7, min=1, max=60, desc="用最近几天的资金费率取平均"),
            dict(key="enter", name="建仓门槛（年化 %）", value=10.0, min=0, max=100, step=1, desc="平均资金费率年化高于它才建仓"),
            dict(key="exit", name="平仓门槛（年化 %）", value=0.0, min=-20, max=50, step=1, desc="平均资金费率年化低于它就平仓"),
            dict(key="notional", name="名义仓位占账户 %", value=50, min=10, max=100, step=5, desc="现货和空单各占的比例")],
    finding="第 3 课：ETH 全期年化资金费约 +13.7%，但 2021 年 +37%、2022 年 +0.8%、2025 年 +4.9%、2026 年 +2.1%，做的人多了，收益在变薄。回测没有计入合约强平风险和交易所风险。",
)


def custom_run(B, P, cost, risk, start_i, equity0, symbol):
    f = data.funding(symbol)
    per_day = {}
    for t, r in zip(f["t"], f["r"]):
        k = t // 86400000
        per_day[k] = per_day.get(k, 0.0) + r
    n, days, w = len(B["c"]), int(P["days"]), P["notional"] / 100.0
    fd = [per_day.get(B["t"][i] // 86400000) for i in range(n)]
    avg = [None] * n
    for i in range(n):
        win = fd[max(0, i - days + 1):i + 1]
        if len(win) == days and all(x is not None for x in win):
            avg[i] = sum(win) / days * 365 * 100                       # 年化 %
    equity, pos, pend, trades, curve = float(equity0), None, None, [], []
    for i in range(start_i, n):
        if pos is not None and pend == "out":
            fee = pos["eq0"] * w * 2 * cost                            # 平仓：卖现货 + 平空单
            equity -= fee; pos["acc"] -= fee
            trades.append(dict(entry_t=stamp(pos["t"], "1d"), exit_t=stamp(B["t"][i], "1d"), entry=pos["px"], exit=B["o"][i],
                               w=w, pct=pos["acc"] / pos["eq0"], pnl=pos["acc"], r=None, bars=i - pos["i"],
                               reason="资金费转低", worst=pos["worst"]))
            pos = None
        elif pos is None and pend == "in":
            fee = equity * w * 2 * cost                                # 建仓：买现货 + 开空单
            pos = dict(i=i, t=B["t"][i], px=B["o"][i], eq0=equity, acc=-fee, worst=0.0)
            equity -= fee
        pend = None
        if pos is not None and fd[i] is not None and B["done"][i]:
            inc = pos["eq0"] * w * fd[i]                               # 当天收到（或付出）的资金费
            equity += inc; pos["acc"] += inc
            pos["worst"] = min(pos["worst"], pos["acc"] / pos["eq0"])
        if B["done"][i] and avg[i] is not None:
            if pos is None and avg[i] > P["enter"]:
                pend = "in"
            elif pos is not None and avg[i] < P["exit"]:
                pend = "out"
        curve.append((B["t"][i], equity, 1 if pos else 0))
    k = -2 if not B["done"][-1] else -1
    out_pos = None
    if pos:
        out_pos = dict(i=pos["i"], t=pos["t"], px=pos["px"], w=w, eq0=pos["eq0"], stop=None, tp=None, exit_next=pend == "out", acc=pos["acc"])
    return dict(trades=trades, curve=curve, pos=out_pos, pending=pend == "in", equity=equity,
                levels=[("近 %d 天资金费率（年化）" % days, "%+.1f%%" % avg[k] if avg[k] is not None else "无数据"),
                        ("建仓门槛 / 平仓门槛", "%.0f%% / %.0f%%" % (P["enter"], P["exit"]))],
                warmup=days)


def build(B, P):          # 只为了让通用代码能取到预热长度
    return dict(warmup=int(P["days"]) + 1)
