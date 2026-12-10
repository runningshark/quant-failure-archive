# -*- coding: utf-8 -*-
from core.indicators import sma, atr
from ._common import last_done, point

META = dict(
    id="s04_meanrev", name="均值回归（连跌接多）", timeframe="1d", family="均值回归", verdict="偏弱", order=4,
    summary="上升趋势里连跌几天后买入，反弹一点就卖。胜率高，但每笔赚得很少。",
    logic=[("方向", "收盘价高于 200 日均线（只在上升趋势里接）"), ("入场", "连续 3 天收盘下跌，次日开盘买入"),
           ("止损", "入场价减 3 倍 ATR（放宽，否则反复被扫）"), ("仓位", "每笔最多亏账户的 1%"),
           ("出场", "收盘价回到 5 日均线之上，或持满 5 天")],
    params=[dict(key="ma", name="方向均线天数", value=200, min=1, max=400, desc="填 1 表示不看大方向（结果会变差）"),
            dict(key="down", name="连跌天数", value=3, min=2, max=6, desc="连续几天收盘下跌才买"),
            dict(key="exit_ma", name="出场均线天数", value=5, min=2, max=20, desc="收盘回到这条均线之上就卖"),
            dict(key="max_hold", name="最长持有天数", value=5, min=1, max=30, desc="到期不管盈亏都卖"),
            dict(key="atr", name="ATR 天数", value=20, min=5, max=60, desc="计算平均波动幅度"),
            dict(key="stop_atr", name="止损倍数", value=3.0, min=0.5, max=8, step=0.5, desc="止损放在入场价下方几倍 ATR")],
    finding="第 3 课：胜率 65%，每笔只赚约 0.25R，7 年合计 +5R；去掉方向过滤后转负。",
)


def build(B, P):
    c, n = B["c"], len(B["c"])
    ma = sma(c, int(P["ma"])) if P["ma"] > 1 else [0.0] * n
    xm, a, d = sma(c, int(P["exit_ma"])), atr(B["h"], B["l"], c, int(P["atr"])), int(P["down"])
    enter = [False] * n
    for i in range(d, n):
        if ma[i] is None or a[i] is None:
            continue
        enter[i] = c[i] > ma[i] and all(c[i - j] < c[i - j - 1] for j in range(d))
    k = -2 if not B["done"][-1] else -1
    streak = 0
    j = n + k
    while j > 0 and c[j] < c[j - 1]:
        streak += 1; j -= 1
    return dict(enter=enter, exit=[xm[i] is not None and c[i] > xm[i] for i in range(n)],
                stop_dist=[P["stop_atr"] * a[i] if a[i] else None for i in range(n)], sizing="risk",
                max_hold=int(P["max_hold"]), warmup=max(int(P["ma"]), int(P["atr"])) + 1, exit_name="回到均线上方",
                points=dict(long=point(c[n + k], "今天收盘价低于（昨日收盘）", stop=c[n + k] - P["stop_atr"] * a[k], size=min(1.0, 0.01 / (P["stop_atr"] * a[k] / c[n + k])),
                                       note="已连跌 %d 天，需要 %d 天%s" % (streak, d, "；今天再收跌就触发" if streak >= d - 1 else "")), short=None),
                levels=[("方向均线", ma[k] if P["ma"] > 1 else None), ("已连跌天数", "%d 天（需要 %d 天）" % (streak, d)), ("出场均线", xm[k])])
