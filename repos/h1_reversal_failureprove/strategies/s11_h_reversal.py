# -*- coding: utf-8 -*-
from . import s10_h_momentum as mom
from ._common import SHORT

META = dict(
    id="s11_h_reversal", name="小时反转", timeframe="1h", family="均值回归", verdict="反面教材", order=11,
    summary="和小时动量相反：过去 K 小时是跌的就持有，是涨的就空仓（或做空）。机械版的'跌了就买、涨了就空'。",
    logic=[("方向", "默认只做多；打开做空后，过去 K 小时是涨的就持有空单"), ("入场", "当前收盘价低于 K 小时前的收盘价，下一小时开盘买入"),
           ("止损", "没有"), ("仓位", "满仓，不加杠杆"), ("出场", "信号反过来时，下一小时开盘平仓")],
    params=[dict(key="k", name="回看小时数", value=24, min=1, max=1000, desc="过去多少小时的涨跌"), SHORT],
    finding="第 6 课：18 条反转规则在 2024–2026 年扣费后全部亏损，中位数 −97%。",
)


def build(B, P):
    return mom.build(B, P, sign=-1)
