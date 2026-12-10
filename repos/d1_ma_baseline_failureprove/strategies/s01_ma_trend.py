# -*- coding: utf-8 -*-
from core.indicators import sma
from ._common import SHORT, last_done, point

META = dict(
    id="s01_ma_trend", name="均线择时", timeframe="1d", family="趋势", verdict="对照", order=1,
    summary="最简单的趋势规则，用来当基准：价格在均线之上就持有，之下就空仓（或做空）。",
    logic=[("方向", "默认只做多；打开做空后，均线之下持有空单"), ("入场", "收盘价高于 N 日均线，次日开盘买入（做空相反）"),
           ("止损", "没有单独的止损，靠出场规则"), ("仓位", "满仓，不加杠杆"), ("出场", "收盘价回到均线另一侧，次日开盘平仓")],
    params=[dict(key="ma", name="均线天数", value=100, min=5, max=400, desc="越短越灵敏、换仓越多；越长越迟钝"), SHORT],
    finding="第 1 课：7 年里不同均线长度的夏普从 0.75 到 1.07，差别大多是噪声。它的作用是少亏（熊市、震荡市），牛市会跑输一直持有。",
)


def build(B, P):
    c, n = B["c"], len(B["c"])
    ma = sma(c, int(P["ma"]))
    up = [ma[i] is not None and c[i] > ma[i] for i in range(n)]
    dn = [ma[i] is not None and c[i] < ma[i] for i in range(n)]
    k, sh = last_done(B), P["short"] >= 1
    return dict(enter=up, exit=dn, enter_s=dn if sh else None, exit_s=up if sh else None, sizing="full", warmup=int(P["ma"]),
                exit_name="穿越均线",
                points=dict(long=point(ma[k], "收盘价高于", size=1.0), short=point(ma[k], "收盘价低于", size=1.0) if sh else None),
                levels=[("%d 日均线" % P["ma"], ma[k])])
