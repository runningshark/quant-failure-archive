# -*- coding: utf-8 -*-
"""
生成 reports/ 下 3 份条目档案、FAILURE_REPORT.md、README.md 和 entry.json。数字全部来自 results/expected.json 和 results/diagnostics.json，不手抄。
用法：  py tools/make_reports.py        （先跑 py verify.py 和 py tools/diagnostics.py）
合集总仓库 README 里 96–98 的表格行和小节也由这里生成：设环境变量 MAIN_ROWS=<文件路径>、MAIN_SECTION=<文件路径> 再运行。
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
REPO = "d1_btc_cycle_seasonality_failureprove"
URL = "https://github.com/runningshark/" + REPO
BLOB = URL + "/blob/master/"
ARCHIVE = "https://github.com/runningshark/quant-failure-archive"
CLONE = ["git clone " + URL, "cd " + REPO]
E = json.load(open(os.path.join(ROOT, "results", "expected.json"), encoding="utf-8"))
DG = json.load(open(os.path.join(ROOT, "results", "diagnostics.json"), encoding="utf-8"))
IDS = ["P1", "P3", "S1"]
N_REG, N_CUM, HURDLE = 6, 93, 3.5
M = lambda s: s.replace("-", "−")
tt = lambda x: "—" if x is None else M("%.2f" % x)
pc = lambda x, d=1: M("%+.*f%%" % (d, 100 * x)) if round(100 * x, d) != 0 else "%.*f%%" % (d, 0.0)
pu = lambda x, d=0: "%.*f%%" % (d, 100 * x)
n0 = lambda x: "{:,}".format(int(round(x)))
x1 = lambda x: "{:,.0f}".format(x) if x >= 100 else "%.1f" % x
bold = lambda s: "**" + s.replace("（", "**（", 1) if "（" in s else "**" + s + "**"
SLUG = {"P1": "mayer_multiple", "P3": "two_year_ma_multiplier", "S1": "sell_in_may"}
FILE = {i: "reports/%d_%s_%s.md" % (E[i]["no"], i, SLUG[i]) for i in IDS}
TITLE = {"P1": "择时 · 梅耶倍数（BTC）", "P3": "择时 · 两年均线乘数（BTC）", "S1": "择时 · 五月卖出（Sell in May，BTC）"}
CONCL = {"P1": "确认失败（卖早了、买贵了）", "P3": "确认失败（2021 年没碰到线）", "S1": "确认失败（没有择时超额）"}

# ---------- 结论用到的方向，先核对 ----------
P1, P3, S1 = (E[i] for i in IDS)
assert all(E[i]["verdict"] == "失败" for i in IDS)
assert 0 < P1["all"]["t"] < 1.5 and abs(P1["test"]["t"]) < 0.5 and P1["shift"]["p"] > 0.1 and P1["switches"] == 10
T1 = {(x["day"], x["to"]): x["price"] for x in P1["trades"]}
assert T1[("2017-06-07", 0)] < T1[("2018-02-06", 1)] and T1[("2021-01-04", 0)] < T1[("2021-05-20", 1)]
assert 0 < P3["all"]["t"] < 1.5 and P3["switches"] == 4 and P3["test"]["t"] is None and abs(P3["test"]["alpha"]) < 1e-12
assert max(x["day"] for x in P3["trades"]) < "2019-01-01" and P3["trades"][-1]["to"] == 1
assert abs(S1["all"]["t"]) < 0.5 and S1["train"]["alpha"] < 0 and S1["shift"]["p"] > 0.3
assert S1["variants"]["10 月到 4 月"]["alpha"] > 0.1 and S1["variants"]["12 月到 4 月"]["alpha"] < -0.05
assert all(x["t"] < 2 for i in IDS for x in DG["start_dates"][i]) and all(abs(x["t"]) < 2 for i in IDS for x in DG["leave_out"][i])

SRC = {
    "P1": "Trace Mayer 提出的梅耶倍数（Mayer Multiple）= 价格 ÷ 200 日均线；他统计过去的数据，说倍数高于 2.4 的时候买入，长期结果最差。流行的用法是：高于 2.4 是过热，该卖；回到 1 以下（价格回到 200 日均线以下）再买。",
    "P3": "Philip Swift（LookIntoBitcoin）的两年均线乘数（2-Year MA Multiplier）：价格高于两年均线的 5 倍是周期顶，低于两年均线是周期底。",
    "S1": "股票里有名的“五月卖出，万圣节回来”（Sell in May and go away；Bouman 和 Jacobsen，American Economic Review，2002）：11 月到 4 月的收益明显好于 5 月到 10 月。加密货币里也有人这么说。",
}
CLAIMED = {
    "P1": "一般只有历史图上的几次顶底，没有扣成本、按风险调整的统计。",
    "P3": "一般只有历史图上 2011、2013、2017 年的几次顶底。",
    "S1": "股票里有几十个国家、几百年的统计；BTC 只有十几年。",
}
RULE = {
    "P1": "梅耶倍数 = 价格 ÷ 200 日均线。2013-01-01 开始时满仓；满仓时倍数 ≥ 2.4 就空仓；空仓时倍数 ≤ 1.0 就重新满仓。第 t 天收盘做决定，只用到第 t−1 天的价格。",
    "P3": "2013-01-01 开始时满仓；满仓时价格 ≥ 5 × 730 日均线就空仓；空仓时价格 ≤ 730 日均线就重新满仓。第 t 天收盘做决定，只用到第 t−1 天的价格。",
    "S1": "第 t 天收盘时：第 t+1 天在 11 月到 4 月就满仓，在 5 月到 10 月就空仓。",
}


def g(i):
    r = E[i]
    a = r["all"]
    o = dict(alpha=pc(a["alpha"]), t=tt(a["t"]), beta="%.2f" % a["beta"], tr=pc(r["train"]["alpha"]), tr_t=tt(r["train"]["t"]),
             te=pc(r["test"]["alpha"]), te_t=tt(r["test"]["t"]), p="%.2f" % r["shift"]["p"], ns=n0(r["shift"]["n"]), inm=pu(r["in_market"]),
             sw=n0(r["switches"]), r1=x1(1 + r["rule"]["total"]), h1=x1(1 + r["hold"]["total"]), rs=tt(r["rule"]["sharpe"]), hs=tt(r["hold"]["sharpe"]),
             rmdd=pc(r["rule"]["mdd"], 0), hmdd=pc(r["hold"]["mdd"], 0), rin=pc(r["ret_in"]), rout=pc(r["ret_out"]),
             rt1=x1(1 + r["rule_test"]["total"]), ht1=x1(1 + r["hold_test"]["total"]))
    for k, (lab, v) in enumerate(r["variants"].items(), 1):
        o["v%dlab" % k], o["v%d" % k], o["v%dt" % k] = lab, pc(v["alpha"]), tt(v["t"])
    for k, (lab, v) in enumerate(r["stress"].items(), 1):
        o["s%dlab" % k], o["s%d" % k], o["s%dt" % k] = lab, pc(v["alpha"]), tt(v["t"])
    o["trades"] = "；".join("%s %s（%s 美元）" % (x["day"], "买" if x["to"] else "卖", "{:,.0f}".format(x["price"])) for x in r["trades"])
    sd = DG["start_dates"][i]
    o["sd"] = "、".join("%s 年 t %s" % (x["start"][:4], tt(x["t"])) for x in sd)
    lo = DG["leave_out"][i]
    o["lo"] = "、".join("拿掉 %s t %s" % (x["drop"], tt(x["t"])) for x in lo)
    return o


VAR = "{v1lab} {v1}（t {v1t}），{v2lab} {v2}（t {v2t}），{v3lab} {v3}（t {v3t}），{v4lab} {v4}（t {v4t}）"
STR = "{s1lab} {s1}（t {s1t}），{s2lab} {s2}（t {s2t}）"


def reasons(i):
    o = g(i)
    L = ["**择时超额 {alpha}（年化，t {t}）。** 满仓 {inm} 的时间，2013 年到 2026-05 进出 {sw} 次；一块钱变成 {r1}，一直持有是 {h1}；夏普 {rs} 对 {hs}，最大回撤 {rmdd} 对 {hmdd}。".format(**o)]
    if i == "P1":
        L.append("**卖早了、买贵了。** 进出：{trades}。2017 年和 2021 年两次都是卖出以后价格继续涨，买回来比卖出的价格高。".format(**o))
        L.append("**验证段（2020 年起）没有超额：** {te}（t {te_t}）；训练段 {tr}（t {tr_t}）；平移检验 p = {p}（{ns} 种平移）。".format(**o))
    elif i == "P3":
        L.append("**2021 年价格没有碰到两年均线的 5 倍，2018-11 以后一直满仓。** 进出：{trades}。验证段（2020 年起）和一直持有完全一样（所以没有 t）；训练段 {tr}（t {tr_t}）；平移检验 p = {p}（{ns} 种平移）。".format(**o))
    else:
        L.append("**冬半年和夏半年差不多。** 持有的日子 BTC 年化 {rin}，空仓的日子 {rout}，但按承担的波动算没有超额；训练段 {tr}（t {tr_t}），验证段 {te}（t {te_t}）；平移检验（去掉月份又对齐的平移）p = {p}（{ns} 种）。".format(**o))
    L.append(("**邻近变体：** " + VAR + "；压力测试 " + STR + "。").format(**o))
    L.append("**换起点、拿掉一段时期都不显著（登记之外）：** {sd}；{lo}。".format(**o))
    return L


ONE = {
    "P1": "择时超额 {alpha}（t {t}），验证段 {te}；13 年里 5 次出场有 2 次卖早了、买回来更贵。一块钱变成 {r1}，一直持有是 {h1}。",
    "P3": "择时超额 {alpha}（t {t}）；2021 年价格没到两年均线的 5 倍，2018 年以后一直满仓，验证段和一直持有完全一样。",
    "S1": "择时超额 {alpha}（t {t}）；11 月到 4 月持有和 5 月到 10 月持有差不多，把区间挪一个月结论就变。",
}
KEYNUM = {
    "P1": "择时超额 **{alpha}**，t {t}；验证段 {te}；1 → {r1}（持有 {h1}）",
    "P3": "择时超额 **{alpha}**，t {t}；2018 年以后一直满仓",
    "S1": "择时超额 **{alpha}**，t {t}；平移检验 p {p}",
}
LEFT = {"P1": "没有。", "P3": "没有。", "S1": "没有。"}
OWN_DEFECT = {
    "P1": "只测了梅耶本人的 2.4 和常见的 1.0 回场线（变体是 2.0、2.8、0.8、1.2）；梅耶本人说的是“低于 2.4 时定投”，不是择时卖出。",
    "P3": "两年均线乘数原本是看图的工具，这里把它写成了满仓 / 空仓的规则。",
    "S1": "BTC 只有 13 个冬半年和夏半年；股票里的效应是几百年的平均。",
}
DEFECTS = [
    "价格是 Coin Metrics 的每日参考价，不是某一家交易所的成交价；每次进出 0.10%，没有滑点；空仓时的现金不计利息。",
    "状态型规则（P1、P3）在 2013 年到 2026 年只进出 4 到 10 次，统计上很难有把握；平移检验就是为这个准备的。",
    "写登记之前算过各条规则什么时候换仓（没有算收益），也大致知道 BTC 这几年的走势。",
    "这一轮登记了 %d 个候选，另外 3 个（Pi 周期、减半周期、十月必涨）没有被判为失败（2 个通过登记的标准、1 个待观察），不在失败档案里，这里不放它们的代码和结果。" % N_REG,
    "累计登记了 %d 个候选，t 的门槛因此定在 %.1f。" % (N_CUM, HURDLE),
    "数据来自 Coin Metrics 社区数据，按 CC BY-NC 4.0 使用，见 [data/README.md](%sdata/README.md)；这个仓库和 Coin Metrics 没有关系。",
]


def link(s, prefix):
    return s.replace("%sdata/", prefix + "data/")


def numbers(i):
    o = g(i)
    rows = [("仓位", "—", "满仓 {inm} 的时间，2013-01 到 2026-05 进出 {sw} 次".format(**o)),
            ("择时超额（对 BTC 回归的截距，年化）", "择时能多赚", "**{alpha}**，t = {t}；对 BTC 的贝塔 {beta}".format(**o)),
            ("平移检验", "—", "p = {p}（{ns} 种平移）".format(**o)),
            ("一块钱变成", "—", "规则 {r1}，一直持有 {h1}；夏普 {rs} 对 {hs}；最大回撤 {rmdd} 对 {hmdd}".format(**o)),
            ("样本外（2020 年起）", "—", "择时超额 {te}（t = {te_t}）；一块钱变成 {rt1}，一直持有 {ht1}".format(**o))]
    return "| 项目 | 原声称 | 复核结果 |\n|------|--------|----------|\n" + "\n".join("| %s | %s | %s |" % x for x in rows)


def yearly(i):
    rows = ["| 年份 | 规则 | 一直持有 | 满仓的时间 |", "|---|---|---|---|"]
    for y, v in E[i]["yearly"].items():
        rows.append("| %s | %s | %s | %s |" % (y, pc(v["rule"], 0), pc(v["hold"], 0), pu(v["in_market"])))
    return "\n".join(rows)


METHOD = ("- 判定用的统计量（和第九轮相同）：把规则每天的净收益对 BTC 当天的涨跌回归，截距（年化）就是择时超额，看它的 t（Newey-West，滞后 10 天）；"
          "平移检验：把整条仓位序列相对于价格首尾相接地平移（180 天到 N−180 天的每一种；五月卖出不用离 365.25 天整数倍 60 天以内的平移），"
          "p = 平移后的超额不低于真实超额的比例。通过要求 t ≥ %.1f、训练段和验证段各自 t ≥ 2、p ≤ 0.001、变体全部为正、压力测试为正。" % HURDLE)


def entry_report(i):
    r = E[i]
    L = ["# %d · %s（%s）" % (r["no"], r["name"], i), "",
         "属于 [量化失败合集](%s)。这一条来自第十六轮事先登记的研究（BTC 周期指标和月份季节性），和同一轮的其他条目共用代码和数据，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % ARCHIVE, "",
         "## 一句话结论", "", ONE[i].format(**g(i)), "",
         "## 原始声称", "",
         "- 作者 / 出处：" + SRC[i],
         "- 声称的收益、回撤、样本外区间：" + CLAIMED[i],
         "- 声称使用的数据与成本假设：没有成本假设。", "",
         "## 复核方法", "",
         "- 被检验的规则：" + RULE[i],
         "- 数据来源与区间：Coin Metrics 社区数据的 BTC 每日参考价格（CC BY-NC 4.0，见 [data/README.md](../data/README.md)），2013-01-01 到 2026-05-23（均线用到 2010-07-18 以来的价格）。",
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。规则、参数、通过标准在写模拟代码和计算任何收益之前写进了[《事先登记_第十六轮.md》](../事先登记_第十六轮.md)，文件的 SHA-256 记在 [登记哈希.txt](../登记哈希.txt)；之后没有改过。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：每次进出 0.10%；空仓时的现金不计利息。另做成本翻倍和晚一天两项压力测试。",
         "- 是否样本外：是。训练段到 2019-12-31，验证段从 2020-01-01 起（这些说法大多是 2018–2019 年看着之前的图提出来的）。",
         METHOD, "",
         "## 实际数字", "", numbers(i), "", "分年度：", "", yearly(i), "",
         "## 失败原因", ""]
    L += ["%d. %s" % (k + 1, s) for k, s in enumerate(reasons(i))]
    miss = [k for k, v in r["checks"].items() if not v]
    L += ["", "按《事先登记_第十六轮.md》第 6 节，没有满足的标准：" + "；".join(miss) + "。", "",
          "## 剩下的东西", "", LEFT[i], "",
          "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py %s" % i, "```", "",
          "归档时的完整输出在 [results/output.txt](../results/output.txt)，每天的仓位和收益在 [results/detail_%s.csv.gz](../results/detail_%s.csv.gz)，登记之外的诊断在 [results/diagnostics.txt](../results/diagnostics.txt)。" % (i, i), "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in [OWN_DEFECT[i]] + [link(d, "../") for d in DEFECTS]]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def overview():
    rows = ["| # | 编号 | 做法 | 结论 | 择时超额 | t | 训练段 / 验证段 t | 平移检验 p | 1 块钱变成（规则 / 持有） | 档案 |", "|---|---|---|---|---|---|---|---|---|---|"]
    for i in IDS:
        o = g(i)
        rows.append("| %d | %s | %s | %s | %s | %s | %s / %s | %s | %s / %s | [详情](%s) |" % (E[i]["no"], i, E[i]["name"], CONCL[i], o["alpha"], o["t"], o["tr_t"], o["te_t"], o["p"], o["r1"], o["h1"], FILE[i]))
    return "\n".join(rows)


def failure_report():
    L = ["# 第十六轮：BTC 周期指标和月份季节性（登记 %d 个候选，%d 个失败）" % (N_REG, len(IDS)), "",
         "属于 [量化失败合集](%s) 的第 %d 到 %d 条。每一条单独的档案在 [reports/](reports/)，这份是总览。" % (ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "## 一句话结论", "",
         "梅耶倍数（2.4 卖、1.0 买）、两年均线乘数（5 倍卖、1 倍买）、五月卖出：3 个都没有择时超额。梅耶倍数两次卖早了、买贵了；两年均线乘数的 5 倍线 2021 年没碰到，之后一直满仓；冬半年和夏半年差不多。", "",
         "## 原始声称", "",
         "- 作者 / 出处：梅耶倍数（Trace Mayer）、两年均线乘数（Philip Swift）、五月卖出（股票里的 Sell in May，Bouman 和 Jacobsen，2002）。",
         "- 声称的收益、回撤、样本外区间：前两个一般只有历史图上的几次顶底；五月卖出在股票里有长期的统计。",
         "- 声称使用的数据与成本假设：没有成本假设。", "",
         "## 复核方法", "",
         "- 数据来源与区间：Coin Metrics 社区数据的 BTC 每日参考价格（CC BY-NC 4.0，见 [data/README.md](data/README.md)），2013-01-01 到 2026-05-23。",
         "- 复现方式：重写。写模拟代码和算收益之前，把 6 个候选的规则和通过标准写进[《事先登记_第十六轮.md》](事先登记_第十六轮.md)，并记下文件的 SHA-256（[登记哈希.txt](登记哈希.txt)）。",
         "- 成本假设：每次进出 0.10%，空仓时的现金不计利息。只做 BTC，满仓或空仓；第 t 天收盘做决定，价格指标只用到第 t−1 天。",
         "- 是否样本外：是。训练段到 2019 年底，验证段从 2020 年起。",
         METHOD,
         "- 门槛：累计 %d 个主检验，Bonferroni 校正后是 3.46，取 t ≥ %.1f。" % (N_CUM, HURDLE),
         "- 自检（`selftest.py`）：截短数据后截止日以前的仓位完全不变；不用 numpy、pandas 另写一遍，均线用分数精确地算，3 条规则和全部变体、压力测试的每一个仓位都一致；"
         "择时超额的 t 和矩阵写法、statsmodels 一致，平移检验用另一种写法全部重算，p 一致；安慰剂（只换几次仓的随机仓位）：t 以 0 为中心、标准差约 1，平移检验的 p 大致均匀。", "",
         "## 实际数字", "", overview(), "",
         "## 失败原因", ""]
    for k, i in enumerate(IDS, 1):
        L.append("%d. **%s（%s）：%s。** %s" % (k, E[i]["name"], i, CONCL[i].replace("确认失败（", "").rstrip("）"), ONE[i].format(**g(i))))
    L += ["", "## 剩下的东西", "", "没有。", "",
          "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py          # 3 条全部，约 10 秒；末尾一行是 “3 / 3 条和归档数字一致”",
                                                  "py verify.py P1       # 只跑一条", "py selftest.py        # 自检，约 30 秒", "py tools/diagnostics.py   # 登记之外的诊断",
                                                  "py download_data.py   # 可选：从 Coin Metrics 重新下载数据", "```", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + link(d, "") for d in DEFECTS]
    L += ["- 第 %d 条（%s）：%s" % (E[i]["no"], i, OWN_DEFECT[i]) for i in IDS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def readme():
    L = ["# " + REPO, "",
         "**BTC 周期指标和月份季节性：登记的 %d 个候选里失败的 %d 个**。属于 [量化失败合集 quant-failure-archive](%s) 的第 %d 到 %d 条。" % (N_REG, len(IDS), ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "这 %d 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。检验的问题是：梅耶倍数、两年均线乘数、“五月卖出”能不能用来决定该不该持有比特币。" % len(IDS), "",
         overview(), "",
         "择时超额：规则每天的净收益对 BTC 当天涨跌回归后的截距（年化）。1 块钱：从 2013 年初到 2026 年 5 月变成多少。",
         "这一轮另外 3 个候选（Pi 周期、减半周期、十月必涨）没有被判为失败，不在这里。", "",
         "- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)",
         "- 测之前写下的规则和通过标准：[事先登记_第十六轮.md](事先登记_第十六轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)",
         "- 复现：`py verify.py`（需要 pandas、numpy，约 10 秒）；单条用 `py verify.py P1`；自检 `py selftest.py`；登记之外的诊断 `py tools/diagnostics.py`",
         "- 代码：`sim.py`（均线、仓位、净收益、择时超额、平移检验）、`specs.py`（3 条规则、变体、压力测试、判定）、`tools/make_reports.py`",
         "- 数据：`data/coinmetrics_btc_price.csv`，Coin Metrics 社区数据的 BTC 每日价格，到 2026-05-23 为止；`download_data.py` 可以重新下载", "",
         "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py", "```", "",
         "## 数据的来源和许可", "",
         "数据来自 [Coin Metrics](https://coinmetrics.io) 的社区数据（<https://github.com/coinmetrics/data>），许可是 [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)（署名、非商业使用）。"
         "`data/` 里的数据，以及这个仓库里由它算出来的结果和报告，同样按 CC BY-NC 4.0 提供，署名 Coin Metrics；细节见 [data/README.md](data/README.md)。这个仓库和 Coin Metrics 没有关系，也没有得到它的认可。", "",
         "不构成任何投资建议。", ""]
    return "\n".join(L)


SHORT = {
    "P1": "“梅耶倍数（价格 ÷ 200 日均线）高于 2.4 是过热”。规则：高于 2.4 卖出，回到 1.0 以下买回。",
    "P3": "“价格高于两年均线的 5 倍是顶，低于两年均线是底”（Philip Swift）。规则：5 倍卖出，回到两年均线以下买回。",
    "S1": "“五月卖出，十一月回来”（Sell in May）。规则：只在 11 月到 4 月持有 BTC。",
}


def main_section():
    n, first, last = len(IDS), E[IDS[0]]["no"], E[IDS[-1]]["no"]
    L = ["### %d–%d · 第十六轮事先登记的研究：BTC 周期指标和月份季节性（共用一个仓库）" % (first, last), "",
         "只用价格算的“周期顶底”指标（梅耶倍数、Pi 周期、两年均线乘数、减半周期）和月份季节性（五月卖出、十月必涨），都是 BTC 满仓 / 空仓的择时规则。"
         "规则和通过标准同样是事先登记的（[事先登记_第十六轮.md](%s事先登记_第十六轮.md)）。**登记 %d 个，%d 个失败**；另外 3 个（Pi 周期、减半周期、十月必涨）没有被判为失败，不在合集里。" % (BLOB, N_REG, n), "",
         "- 累计 %d 个候选，门槛是 t ≥ %.1f。Coin Metrics 社区数据的 BTC 每日价格，2013-01 到 2026-05，训练段到 2019 年底。每次进出 0.10%%。统计量和第 49–53 条相同：择时超额和平移检验。" % (N_CUM, HURDLE),
         "- 梅耶倍数两次卖早了、买贵了；两年均线乘数的 5 倍线 2021 年没碰到，之后一直满仓；冬半年和夏半年差不多。",
         "- 这 %d 条共用一个仓库 [%s](%s)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](%sFAILURE_REPORT.md)。数据来自 Coin Metrics（CC BY-NC 4.0）。" % (n, REPO, URL, BLOB), ""]
    for i in IDS:
        L += ["### %d · %s" % (E[i]["no"], TITLE[i].split(" · ", 1)[1]), "", "%s（[档案](%s%s)）" % (SHORT[i], BLOB, FILE[i]), ""]
        L += ["- " + s for s in reasons(i)]
        L += ["", "```bash"] + CLONE + ["py verify.py %s" % i, "```", ""]
    return "\n".join(L)


def main():
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    for i in IDS:
        open(os.path.join(ROOT, FILE[i]), "w", encoding="utf-8").write(entry_report(i))
    open(os.path.join(ROOT, "FAILURE_REPORT.md"), "w", encoding="utf-8").write(failure_report())
    open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8").write(readme())
    json.dump(dict(study="第十六轮事先登记：BTC 周期指标和月份季节性", threshold_t=HURDLE, registered=N_REG, failed=len(IDS), cumulative_registered=N_CUM,
                   data="Coin Metrics Community Data (github.com/coinmetrics/data), CC BY-NC 4.0",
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
