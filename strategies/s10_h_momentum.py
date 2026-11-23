# -*- coding: utf-8 -*-
from ._common import SHORT, last_done, point

META = dict(
    id="s10_h_momentum", name="小时动量", timeframe="1h", family="趋势", verdict="对成本敏感", order=10,
    summary="过去 K 小时是涨的就持有，是跌的就空仓（或做空）。每小时判断一次。",
    logic=[("方向", "默认只做多；打开做空后，过去 K 小时是跌的就持有空单"), ("入场", "当前收盘价高于 K 小时前的收盘价，下一小时开盘买入"),
           ("止损", "没有，靠出场规则"), ("仓位", "满仓，不加杠杆"), ("出场", "信号反过来时，下一小时开盘平仓")],
    params=[dict(key="k", name="回看小时数", value=168, min=1, max=1000, desc="越短换仓越频繁，手续费越多"), SHORT],
    finding="第 6 课：这类规则不计成本是赚的，但换仓太频繁，18 条里扣费后只有 1 条为正（168 小时那条）。是'手续费决定生死'的典型例子。",
)


def build(B, P, sign=1):
    c, n, K, sh = B["c"], len(B["c"]), int(P["k"]), P["short"] >= 1
    up = [i >= K and (c[i] - c[i - K]) * sign > 0 for i in range(n)]
    dn = [i >= K and (c[i] - c[i - K]) * sign < 0 for i in range(n)]
    k = last_done(B)
    ref = c[k + 1 - K]                                   # 下一根收盘时要比较的那个价格
    a, b = ("高于", "低于") if sign > 0 else ("低于", "高于")
    return dict(enter=up, exit=[i >= K and not up[i] for i in range(n)], enter_s=dn if sh else None,
                exit_s=[i >= K and not dn[i] for i in range(n)] if sh else None, sizing="full", warmup=K + 1, exit_name="信号反转",
                points=dict(long=point(ref, "下一根小时收盘价" + a, size=1.0, note="比较的是 %d 小时前的收盘价，每小时都会变" % K),
                            short=point(ref, "下一根小时收盘价" + b, size=1.0, note="比较的是 %d 小时前的收盘价，每小时都会变" % K) if sh else None),
                levels=[("过去 %d 小时涨跌" % K, "%+.1f%%" % ((c[k] / c[k - K] - 1) * 100))])
