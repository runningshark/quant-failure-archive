# -*- coding: utf-8 -*-
"""
生成 reports/ 下 4 份条目档案、FAILURE_REPORT.md、README.md 和 entry.json。数字全部来自 results/expected.json，不手抄。
用法：  py tools/make_reports.py
合集总仓库 README 里 31–34 的表格行和小节也由这里生成：设环境变量 MAIN_ROWS=<文件路径>、MAIN_SECTION=<文件路径> 再运行。
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import specs               # noqa: E402

REPO = "w1_short_straddle_failureprove"
URL = "https://github.com/runningshark/" + REPO
BLOB = URL + "/blob/master/"
ARCHIVE = "https://github.com/runningshark/quant-failure-archive"
CLONE = ["git clone " + URL, "cd " + REPO]
E = json.load(open(os.path.join(ROOT, "results", "expected.json"), encoding="utf-8"))
IDS = [s["id"] for s in specs.SPECS]
pc = lambda x, d=1: ("%+.*f%%" % (d, 100 * x)).replace("-", "−")
pu = lambda x, d=1: ("%.*f%%" % (d, 100 * x)).replace("-", "−")
nm = lambda x, d=2: ("%.*f" % (d, x if round(x, d) != 0 else 0.0)).replace("-", "−")
bold = lambda s: "**" + s.replace("（", "**（", 1) if "（" in s else "**" + s + "**"
SLUG = {"V1": "btc_short_straddle", "V2": "eth_short_straddle", "V3": "btc_short_straddle_hedged", "V4": "eth_short_straddle_hedged"}
FILE = {i: "reports/%d_%s_%s.md" % (E[i]["no"], i, SLUG[i]) for i in IDS}
TITLE = {"V1": "周 · 每周卖出 BTC 平值跨式（不对冲）", "V2": "周 · 每周卖出 ETH 平值跨式（不对冲）", "V3": "周 · 每周卖出 BTC 平值跨式（每天对冲）", "V4": "周 · 每周卖出 ETH 平值跨式（每天对冲）"}
CONCL = {"V1": "确认失败（权利金刚好抵掉赔付）", "V2": "确认失败（权利金抵不掉赔付）", "V3": "确认失败（对冲后仍不显著）", "V4": "确认失败（对冲后仍为负）"}
PAIR = {"V1": "V3", "V2": "V4", "V3": "V1", "V4": "V2"}


def g(i):
    r = E[i]
    a, tr, te, k, d, st, va, yr = r["stats"]["all"], r["stats"]["train"], r["stats"]["test"], r["risk"], r["desc"], r["stress"], r["variants"], r["yearly"]
    o = E[PAIR[i]]
    out = dict(cur=r["cur"], ret=pc(a["ret"]), t=nm(a["t"]), sharpe=nm(a["sharpe"]), mdd=pu(a["mdd"]), tr=pc(tr["ret"]), t_tr=nm(tr["t"]), te=pc(te["ret"]), t_te=nm(te["t"]),
               ta=nm(a["t_alpha"]), prem=pu(d["prem"], 2), payoff=pu(d["payoff"], 2), iv=pu(d["iv"], 0), rv=pu(d["realized"], 0), worst=pu(-k["worst_week"]),
               worst_day=k["worst5"][0][0], win=pu(k["win"], 0), skew=nm(k["skew"]), weeks=k["weeks"], traded=k["weeks_traded"],
               sum_all=pc(k["sum_all"], 0), sum5=pc(k["sum_worst5"], 0), s95=pc(st["权利金打 95 折"]["ret"]), s90=pc(st["权利金打 90 折"]["ret"]), sfee=pc(st["费用翻倍"]["ret"]),
               v_pm=pc(va["进场窗口 12:30–16:30"]["ret"]), v_pm_t=nm(va["进场窗口 12:30–16:30"]["t"]), v_all=pc(va["全部成交均价打 97 折"]["ret"]),
               v_str=pc(va["宽跨式（±10%）"]["ret"]), v_str_t=nm(va["宽跨式（±10%）"]["t"]), hpnl=pc(d["hedge_pnl"]), hcost=pu(d["hedge_cost"]),
               o_ret=pc(o["stats"]["all"]["ret"]), o_t=nm(o["stats"]["all"]["t"]), o_mdd=pu(o["stats"]["all"]["mdd"]), o_worst=pu(-o["risk"]["worst_week"]),
               neg_years="、".join(y for y, v in yr.items() if v < 0), n_trades="%.0f" % d["n_trades"], start=r["start"], end=r["end"])
    for y, v in yr.items():
        out["y" + y] = pc(v)
    return out


RULE = ("每个周五 08:30 到 12:30 UTC 之间，卖出下一个周五 08:00 UTC 到期的 {cur} 看涨和看跌期权各一张，行权价相同，取离指数价最近、两条腿都有“主动卖出”成交的那个（偏离超过 3% 就跳过这一周）。"
        "成交价用窗口内全部主动卖出成交的成交量加权均价（卖给买一价，等于卖方实际拿得到的价格）。持有到期，按 Deribit 的交割价结算。每周卖出的名义金额等于全部资金，不加杠杆，按美元计。")
HEDGE = "进场时和之后每天 08:00 UTC，用永续合约把跨式的 delta 对冲掉（Black-Scholes，波动率固定用进场时成交的隐含波动率），到期按交割价平掉；每次调整付 0.05% 的成本。"
SRC = ("期权卖方收波动率溢价的经典说法。传统市场上的出处是 Carr、Wu《Variance Risk Premiums》（Review of Financial Studies，2009）：隐含波动率平均高于之后实现的波动率，卖方收这个差。"
       "加密市场里流行的版本是“每周卖跨式（或宽跨式）收租”。")
REASONS = {
    "V1": ["**收到的权利金和赔出去的几乎一样多。** 平均每周收权利金 {prem}，到期平均赔付 {payoff}（都按进场时的现货价计）。按买一价卖出时，成交的隐含波动率平均 {iv}，而之后一周实际走出来的波动率是 {rv}：在周度平值期权上，“隐含高于实现”这个前提在这段样本里不成立。",
           "**亏损集中在少数几周。** {weeks} 周里赚钱的周占 {win}，但全部加起来只有 {sum_all}，其中最差的 5 周合计 {sum5}。最差的一周（{worst_day} 到期）亏 {worst}，最大回撤 {mdd}。",
           "**对成交价极其敏感。** 权利金打 95 折（成交价再差 5%），年化变成 {s95}；打 90 折是 {s90}；费用翻倍是 {sfee}。",
           "**全区间 t = {t}。** 训练段年化 {tr}（t = {t_tr}），验证段 {te}（t = {t_te}）；{neg_years} 年为负。"],
    "V2": ["**权利金抵不掉赔付。** 平均每周收权利金 {prem}，到期平均赔付 {payoff}。成交的隐含波动率平均 {iv}，之后一周实际的波动率是 {rv}。",
           "**两段都是负的。** 全区间年化 {ret}（t = {t}），训练段 {tr}，验证段 {te}；{neg_years} 年为负，最大回撤 {mdd}。",
           "**变体全部为负。** 下午进场 {v_pm}，全部成交均价打 97 折 {v_all}，宽跨式 {v_str}。",
           "**成交稀疏。** {weeks} 周里只有 {traded} 周找得到两条腿都有主动卖出成交的行权价，每周用到的成交笔数中位数只有 {n_trades} 笔。"],
    "V3": ["**对冲把风险降下来了，收益仍然不显著。** 每天对冲之后，最差的一周从 {o_worst} 降到 {worst}，最大回撤从 {o_mdd} 降到 {mdd}，年化 {ret}，但 t 只有 {t}（训练段 {t_tr}，验证段 {t_te}）。",
           "**对冲本身要花钱。** 每天调一次，对冲成本每年约 {hcost}。",
           "**对成交价同样敏感。** 权利金打 95 折，年化变成 {s95}；打 90 折 {s90}；费用翻倍 {sfee}。",
           "**变体不稳。** 下午进场 {v_pm}（t = {v_pm_t}），全部成交均价打 97 折 {v_all}，宽跨式 {v_str}（t = {v_str_t}）：同一个策略换个进场时间差一倍，说明结果很依赖成交价的细节。"],
    "V4": ["**对冲之后还是负的。** 年化 {ret}（t = {t}），训练段 {tr}，验证段 {te}；最大回撤 {mdd}。",
           "**权利金本来就不够。** 平均每周收 {prem}，赔 {payoff}；对冲成本每年还要约 {hcost}。",
           "**压力测试和多数变体为负。** 权利金打 95 折 {s95}，费用翻倍 {sfee}；全部成交均价打 97 折 {v_all}，宽跨式 {v_str}。"],
}
ONE = {"V1": "年化 {ret}，t {t}，回撤 {mdd}；每周收 {prem}、赔 {payoff}。", "V2": "年化 {ret}，t {t}，回撤 {mdd}；权利金抵不掉赔付。",
       "V3": "对冲后年化 {ret}，t {t}；权利金打 95 折就转负（{s95}）。", "V4": "对冲后年化 {ret}，t {t}，两段都为负。"}
LEFT = {
    "V1": "卖方的优势如果存在，也薄到被买卖价差吃掉：用全部成交的均价（接近中间价）再打 97 折是 {v_all}，按买一价是 {ret}，差别就在这几个点的成交价上。对做市商（挂单、赚价差）和对散户（吃单、付价差）来说，这是两个不同的策略。",
    "V2": "没有。",
    "V3": "每天对冲的 BTC 版本是四个里唯一为正的（年化 {ret}，下午进场的变体 t = {v_pm_t}），但没有过任何一条门槛，而且下午进场是事后看到的。要判断它需要更细的数据（挂单价、盘口深度），日线级别的回测判断不了。",
    "V4": "没有。",
}
KEYNUM = {"V1": "年化 **{ret}**，t {t}，回撤 **{mdd}**；每周收权利金 {prem}、赔 {payoff}；最差一周亏 {worst}",
          "V2": "年化 **{ret}**，t {t}，回撤 **{mdd}**；每周收 {prem}、赔 {payoff}",
          "V3": "年化 {ret}，t **{t}**；对冲成本每年 {hcost}；权利金打 95 折 → **{s95}**",
          "V4": "年化 **{ret}**，t {t}；训练段、验证段都为负"}
DEFECTS = [
    "按美元计算，忽略了 Deribit 期权用币结算这件事：权利金和保证金是 BTC、ETH，真实账户还会多出一份对币价的敞口。",
    "没有模拟保证金和强平。每周卖出的名义金额等于全部资金，最差的一周亏不到本金，但实际交易中保证金不足时会被提前强平。",
    "成交价来自逐笔成交，没有剔除大宗交易和组合单的分腿成交，它们的单腿价格可能偏离盘口。自检里核对过：看涨、看跌的价差符合平价关系，实收权利金和按成交隐含波动率算出来的理论价相差不到 1%。",
    "“主动卖出”的成交价当作可以卖到的价格。小资金大体如此；没有盘口深度数据，不能说明大一点的单能不能按这个价成交。",
    "对冲版本用固定波动率的 Black-Scholes delta，每天只调一次，对冲价用永续合约 08:00 那根小时线的开盘价。",
    "只有 Deribit 一家。逐笔成交不随仓库分发，仓库里带的是每周选出的行权价和成交均价（`data/selected.csv.gz`）；运行 `download_data.py` 可以重新下载逐笔成交并从头算起（约 40 分钟）。",
    "同一项研究累计登记了 25 个候选，t 的门槛因此定在 3.1。",
]


def numbers(i):
    r, d = E[i], g(i)
    a, te, k = r["stats"]["all"], r["stats"]["test"], r["risk"]
    rows = [("全区间收益", "卖方长期赚波动率溢价", "年化 {ret}（{start} 到 {end}，{weeks} 周），t = {t}"),
            ("样本外收益", "—", "2024-01-01 以后：年化 {te}，t = {t_te}"),
            ("最大回撤", "—", "{mdd}；最差的一周亏 {worst}"),
            ("夏普", "—", "{sharpe}"),
            ("交易次数", "—", "{traded} 周有成交（共 {weeks} 周），每周用到的成交笔数中位数 {n_trades}"),
            ("胜率 / 盈亏比", "胜率高", "赚钱的周占 {win}；收益的偏度 {skew}（亏的那几周亏得大）"),
            ("权利金和赔付", "权利金高于赔付", "平均每周收 {prem}，赔 {payoff}；隐含波动率 {iv}，之后实现的 {rv}")]
    return "| 项目 | 原声称 | 复核结果 |\n|------|--------|----------|\n" + "\n".join("| %s | %s | %s |" % (x, y, z.format(**d)) for x, y, z in rows)


def entry_report(i):
    r, d = E[i], g(i)
    L = ["# %d · %s（%s）" % (r["no"], r["name"], i), "",
         "属于 [量化失败合集](%s)。这一条来自第四轮事先登记的研究，和同一轮的其他条目共用代码和数据，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % ARCHIVE, "",
         "## 一句话结论", "", ONE[i].format(**d), "",
         "## 原始声称", "",
         "- 作者 / 出处：" + SRC,
         "- 声称的收益、回撤、样本外区间：卖方靠时间价值稳定赚钱，胜率高。流行的说法没有统一的数字。",
         "- 声称使用的数据与成本假设：通常用隐含波动率和实现波动率的差来说明，不是用真实能成交的价格，也不算买卖价差。", "",
         "## 复核方法", "",
         "- 被检验的规则：" + RULE.format(**d) + (HEDGE if r["hedge"] else ""),
         "- 数据来源与区间：Deribit 期权的历史逐笔成交（含成交价、当时的指数价、主动方方向、隐含波动率）、每天的交割价、永续合约小时线。到期日从 {start} 到 {end}。".format(**d),
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。规则、参数、通过标准在下载成交数据之前写进了[《事先登记_第四轮.md》](../事先登记_第四轮.md)，文件的 SHA-256 记在 [登记哈希.txt](../登记哈希.txt)；之后没有改过。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：开仓每条腿 0.03%，交割 0.015%，合计每周 0.075%（按标的名义计）；成交价本身已经是买一侧的价格。" + ("对冲每次调整付 0.05%。" if r["hedge"] else ""),
         "- 是否样本外：是。训练段是 2023-12-31 及以前到期的，验证段是 2024-01-01 及以后到期的。通过标准要求两段各自 t ≥ 2、全区间 t ≥ %.1f。" % specs.HURDLE, "",
         "## 实际数字", "", numbers(i), "",
         "## 失败原因", ""]
    L += ["%d. %s" % (k + 1, s.format(**d)) for k, s in enumerate(REASONS[i])]
    miss = [k for k, v in r["checks"].items() if not v]
    L += ["", "按《事先登记_第四轮.md》第 5 节，没有满足的标准：" + "；".join(miss) + "。", "",
          "## 剩下的东西", "", LEFT[i].format(**d), "",
          "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py %s" % i, "```", "",
          "归档时的完整输出在 [results/output.txt](../results/output.txt)，每周的收益在 [results/weekly_returns.csv](../results/weekly_returns.csv)。", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in DEFECTS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def overview():
    rows = ["| # | 编号 | 策略 | 结论 | 年化净收益 | 夏普 | t | 样本外 t | 最大回撤 | 最差一周 | 档案 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i in IDS:
        r = E[i]
        a = r["stats"]["all"]
        rows.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | [详情](%s) |" % (r["no"], i, r["name"], CONCL[i], pc(a["ret"]), nm(a["sharpe"]), nm(a["t"]),
                                                                              nm(r["stats"]["test"]["t"]), pu(a["mdd"]), pu(r["risk"]["worst_week"]), FILE[i]))
    return "\n".join(rows)


def failure_report():
    d1, d2, d3 = g("V1"), g("V2"), g("V3")
    L = ["# 第四轮：每周卖出平值跨式（4 个候选，全部失败）", "",
         "属于 [量化失败合集](%s) 的第 %d 到 %d 条。每一条单独的档案在 [reports/](reports/)，这份是总览。" % (ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "## 一句话结论", "",
         "用 Deribit 的真实成交价每周卖出平值跨式：BTC、ETH，对冲和不对冲，4 个全部失败。", "",
         "## 原始声称", "",
         "- 作者 / 出处：" + SRC,
         "- 声称的收益、回撤、样本外区间：卖方靠时间价值稳定赚钱，胜率高。",
         "- 声称使用的数据与成本假设：通常用隐含波动率和实现波动率的差来说明，不是用真实能成交的价格。", "",
         "## 复核方法", "",
         "- 数据来源与区间：Deribit 期权的历史逐笔成交、交割价、永续合约小时线。2019-07 到 2026-11，每个周五进场一次，BTC 和 ETH 各 %d 周左右。" % E["V1"]["risk"]["weeks"],
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。测之前把 4 个候选的规则和通过标准写进[《事先登记_第四轮.md》](事先登记_第四轮.md)，并记下文件的 SHA-256（[登记哈希.txt](登记哈希.txt)）。",
         "- 成交价：每条腿取进场窗口内全部“主动卖出”成交的成交量加权均价，也就是卖给买一价，卖方实际拿得到的价格。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：开仓每条腿 0.03%，交割 0.015%；对冲每次调整 0.05%。",
         "- 是否样本外：是。训练段到 2023 年底，验证段从 2024 年起。",
         "- 门槛：累计 25 个主检验，Bonferroni 校正后是 3.09，取 t ≥ %.1f。" % specs.HURDLE,
         "- 自检（`selftest.py`）：8 个周五用循环从逐笔成交重算，结果一致；看涨、看跌的价差符合平价关系；实收权利金和按成交隐含波动率算的理论价相差不到 1%；价格不动时对冲盈亏为 0。", "",
         "## 实际数字", "", overview(), "",
         "## 失败原因", "",
         "1. **按买得到的价格算，溢价不存在。** BTC 平均每周收权利金 {prem}、赔 {payoff}；成交的隐含波动率平均 {iv}，之后一周实际的波动率 {rv}。".format(**d1) + "ETH 是收 {prem}、赔 {payoff}。".format(**d2),
         "2. **亏损集中在少数几周。** BTC 不对冲时 {weeks} 周合计 {sum_all}，最差的 5 周合计 {sum5}；最差的一周亏 {worst}。".format(**d1),
         "3. **对成交价极其敏感。** BTC 每天对冲的版本年化 {ret}，权利金打 95 折就变成 {s95}。这种策略赚不赚钱取决于几个点的成交价，回测里的一点乐观就足以把结论翻过来。".format(**d3), "",
         "## 剩下的东西", "",
         "- " + LEFT["V3"].format(**d3),
         "- " + LEFT["V1"].format(**d1), "",
         "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py       # 4 条全部；末尾一行是 “4 / 4 条和归档数字一致”",
                                             "py verify.py V1    # 只跑一条", "py selftest.py     # 自检", "```", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in DEFECTS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def readme():
    L = ["# " + REPO, "",
         "**每周卖出平值跨式（卖波动率）的 4 个候选，全部失败**。属于 [量化失败合集 quant-failure-archive](%s) 的第 %d 到 %d 条。" % (ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "这 %d 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。" % len(IDS), "",
         overview(), "",
         "- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)",
         "- 测之前写下的规则和通过标准：[事先登记_第四轮.md](事先登记_第四轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)",
         "- 复现：`py verify.py`（需要 pandas、numpy）；单条用 `py verify.py V1`",
         "- 代码：`specs.py`（选价、收益、对冲、判定）、`selftest.py`（自检）、`download_data.py`（从 Deribit 的公开接口重新下载）、`tools/make_reports.py`",
         "- 数据：`data/selected.csv.gz` 是每周选出的行权价、成交均价、到期交割价和对冲价；逐笔成交不随仓库分发，运行 `download_data.py` 可以重新下载", "",
         "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py", "```", "", "不构成任何投资建议。", ""]
    return "\n".join(L)


SHORT = {"V1": "每个周五在 Deribit 上卖出下周五到期的 BTC 平值看涨和看跌各一张（按买一侧的真实成交价），持有到期，每周的名义金额等于全部资金。检验的是“卖期权收波动率溢价”。",
         "V2": "和 31 一样，换成 ETH。", "V3": "和 31 一样，另外每天用永续合约把 delta 对冲掉，只留下波动率的敞口。", "V4": "和 33 一样，换成 ETH。"}


def main_section():
    n, first, last = len(IDS), E[IDS[0]]["no"], E[IDS[-1]]["no"]
    L = ["### %d–%d · 第四轮事先登记的研究：卖波动率（共用一个仓库）" % (first, last), "",
         "前三轮没有一个通过，这一轮测机构里最经典的“有人付钱给你”的收益：期权的波动率溢价。数据是 Deribit 期权的历史逐笔成交，成交价用“主动卖出”的成交（卖给买一价）。规则和通过标准同样是事先登记的（[事先登记_第四轮.md](%s事先登记_第四轮.md)）。**%d 个全部失败。**" % (BLOB, n), "",
         "- 累计 25 个候选，门槛是 t ≥ %.1f。" % specs.HURDLE,
         "- 这 %d 条共用一个仓库 [%s](%s)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](%sFAILURE_REPORT.md)。" % (n, REPO, URL, BLOB), ""]
    for i in IDS:
        d = g(i)
        L += ["### %d · %s" % (E[i]["no"], TITLE[i].split(" · ", 1)[1]), "", "%s（[档案](%s%s)）" % (SHORT[i], BLOB, FILE[i]), ""]
        L += ["- " + s.format(**d) for s in REASONS[i]]
        if not LEFT[i].startswith("没有"):
            L.append("- 剩下的线索：" + LEFT[i].format(**d))
        L += ["", "```bash"] + CLONE + ["py verify.py %s" % i, "```", ""]
    return "\n".join(L)


def main():
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    for i in IDS:
        open(os.path.join(ROOT, FILE[i]), "w", encoding="utf-8").write(entry_report(i))
    open(os.path.join(ROOT, "FAILURE_REPORT.md"), "w", encoding="utf-8").write(failure_report())
    open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8").write(readme())
    json.dump(dict(study="第四轮事先登记：每周卖出平值跨式", threshold_t=specs.HURDLE, registered=len(IDS), failed=sum(1 for i in IDS if E[i]["verdict"] == "失败"), cumulative_registered=25,
                   entries=[dict(no=E[i]["no"], id=i, name=E[i]["name"], verdict=E[i]["verdict"], conclusion=CONCL[i], report=FILE[i]) for i in IDS]),
              open(os.path.join(ROOT, "entry.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    rows = ["| %d | %s | %s | %s | [%s · %s](%s%s) |" % (E[i]["no"], TITLE[i], bold(CONCL[i]), KEYNUM[i].format(**g(i)), REPO, i, BLOB, FILE[i]) for i in IDS]
    if os.environ.get("MAIN_ROWS"):
        open(os.environ["MAIN_ROWS"], "w", encoding="utf-8").write("\n".join(rows) + "\n")
    if os.environ.get("MAIN_SECTION"):
        open(os.environ["MAIN_SECTION"], "w", encoding="utf-8").write(main_section())
    print("写好了 %d 份 reports、FAILURE_REPORT.md、README.md、entry.json" % len(IDS))


if __name__ == "__main__":
    main()
