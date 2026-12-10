# -*- coding: utf-8 -*-
"""
生成 reports/ 下 3 份条目档案、FAILURE_REPORT.md、README.md 和 entry.json。数字全部来自 results/expected.json，不手抄。
用法：  py tools/make_reports.py
合集总仓库 README 里 38–40 的表格行和小节也由这里生成：设环境变量 MAIN_ROWS=<文件路径>、MAIN_SECTION=<文件路径> 再运行。
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import specs               # noqa: E402

REPO = "h1_calendar_failureprove"
URL = "https://github.com/runningshark/" + REPO
BLOB = URL + "/blob/master/"
ARCHIVE = "https://github.com/runningshark/quant-failure-archive"
CLONE = ["git clone " + URL, "cd " + REPO]
E = json.load(open(os.path.join(ROOT, "results", "expected.json"), encoding="utf-8"))
IDS = [s["id"] for s in specs.SPECS]
M = lambda s: s.replace("-", "−")
pc = lambda x, d=1: M("%+.*f%%" % (d, 100 * x))
pu = lambda x, d=1: M("%.*f%%" % (d, 100 * x))
pa = lambda x, d=1: "%.*f%%" % (d, 100 * abs(x))
nm = lambda x, d=2: M("%.*f" % (d, x if round(x, d) != 0 else 0.0))
bold = lambda s: "**" + s.replace("（", "**（", 1) if "（" in s else "**" + s + "**"
SLUG = {"G1": "cme_gap", "F1": "pre_fomc", "T1": "hours_21_23"}
FILE = {i: "reports/%d_%s_%s.md" % (E[i]["no"], i, SLUG[i]) for i in IDS}
TITLE = {"G1": "1 小时 · CME 缺口回补", "F1": "1 小时 · 议息前 24 小时做多", "T1": "1 小时 · 每天 21–23 点（UTC）做多"}
CONCL = {"G1": "确认失败（高胜率陷阱）", "F1": "确认失败（只有 2020 年有效）", "T1": "确认失败（被手续费吃光）"}
RULE = {
    "G1": "周五收盘时刻 = 周五芝加哥时间 16:00，周日开盘时刻 = 周日芝加哥时间 17:00；P_f、P_s 是这两个时刻 BTC 永续的价格，缺口 = P_s ÷ P_f − 1。缺口的绝对值 ≥ 1% 时在周日开盘时刻进场：向上的缺口做空，向下的做多。之后第一根触到 P_f 的小时线按 P_f 平仓（在缺口位置挂的限价单）；到下一个周五 16:00 还没触到，按当时的价格平。名义金额等于全部资金。",
    "F1": "对美联储每一次例行议息声明（会议第二天纽约时间 14:00，记作 T）：T − 24 小时做多 BTC 永续，T 平仓。名义金额等于全部资金。2020 年到 2026 年 11 月一共 54 次，临时会议和通讯表决不算。",
    "T1": "每天 UTC 21:00 做多 BTC 永续，UTC 23:00 平仓。名义金额等于全部资金。",
}
SRC = {
    "G1": "流行说法“CME 缺口必补”。CryptoSlate 的一份报告统计 2024 年 1 月到 2025 年 4 月的 68 个周末缺口有 66 个回补，称逆着缺口做的成功率是 97%；其他来源给的回补比例从 65% 到 95% 不等。",
    "F1": "Lucca、Moench《The Pre-FOMC Announcement Drift》（Journal of Finance，2015）；加密市场里的版本是“议息前一晚先上车”。",
    "T1": "Padyšák、Vojtko《Seasonality, Trend-following, and Mean reversion in Bitcoin》（2022），收录在 Quantpedia（Overnight Seasonality in Bitcoin）。",
}
CLAIMED = {"G1": "回补比例很高，所以周日开盘就往回补的方向做。", "F1": "原文：美股在例行议息声明前的 24 小时里平均上涨约 0.5%。", "T1": "21 点买、23 点卖，年化 33%，波动率 20.9%，最大回撤 −22.5%。"}
CLAIMDATA = {"G1": "只统计了回补的比例，没有给出把没回补的那几次和成本算进去之后的收益。", "F1": "原文用 1994–2011 年的美股。", "T1": "原文用 Gemini 交易所的现货价格，没有报告交易成本。"}
CLAIMCELL = {"G1": "回补比例 65%–97%", "F1": "—", "T1": "年化 33%（未扣成本）"}


def g(i):
    r = E[i]
    a, tr, te, q, d, st, va, yr = r["stats"]["all"], r["stats"]["train"], r["stats"]["test"], r["trades"], r["describe"], r["stress"], r["variants"], r["yearly"]
    z = d["zero_cost"]
    o = dict(ret=pc(a["ret"]), t=nm(a["t"]), sharpe=nm(a["sharpe"]), mdd=pu(a["mdd"]), tr=pc(tr["ret"]), t_tr=nm(tr["t"]), te=pc(te["ret"]), t_te=nm(te["t"]), ta=nm(a["t_alpha"]),
             n=q["n"], win=pu(q["win"], 0), mean=pc(q["mean"], 2), aw=pa(q["avg_win"]), al=pa(q["avg_loss"]), worst=pa(q["worst"]),
             zc=pc(z["ret"]), t_zc=nm(z["t"]), zc_ttr=nm(z["t_train"]), zc_tte=nm(z["t_test"]), zc_per=pc(z["per_trade"], 2), zc_abs=pa(z["per_trade"], 2), half=pc(st["成本减半"]["ret"]), dbl=pc(st["成本翻倍"]["ret"]),
             vars_="、".join(pc(v["ret"]) for v in va.values()), neg_years="、".join(y for y, v in yr.items() if v["ret"] < 0), n_neg=sum(1 for v in yr.values() if v["ret"] < 0), n_years=len(yr),
             start=r["start"], end=r["end"], total=pc(r["total"]))
    for y, v in yr.items():
        o["y" + y] = pc(v["ret"])
    vl = list(va.values())
    if i == "G1":
        od = d["other_days"]
        w = d["worst"]
        o.update(weekends=d["weekends"], gmed=pa(d["gap_median"], 2), share=pu(d["share_ge_th"], 0), fill=pu(d["fill_rate"], 0), fill24=pu(d["fill_24h"], 0), fhrs="%.0f" % d["fill_hours_median"],
                 mf=pa(d["mean_filled"]), mu=pa(d["mean_unfilled"]), nu=d["n_unfilled"], od_fill="%s 到 %s" % (pu(min(v["fill_rate"] for v in od.values()), 0), pu(max(v["fill_rate"] for v in od.values()), 0)),
                 od_ret="%s 到 %s" % (pc(min(v["ret"] for v in od.values())), pc(max(v["ret"] for v in od.values()))), v4="、".join(pc(v["ret"]) for v in vl[:4]), v_eth=pc(vl[4]["ret"]), t_eth=nm(vl[4]["t"]),
                 w0d=w[0]["day"], w0g=pa(w[0]["gap"]), w0n=pa(w[0]["net"]), w0dir="下" if w[0]["gap"] < 0 else "上", w1d=w[1]["day"], w1g=pa(w[1]["gap"]), w1n=pa(w[1]["net"]), w1dir="下" if w[1]["gap"] < 0 else "上",
                 up_mean=pc(d["up_mean"]), down_mean=pc(d["down_mean"]))
    elif i == "F1":
        ow = d["other_weeks"]
        o.update(up=pu(d["raw"]["up"], 0), raw_mean=pc(d["raw"]["mean"], 2), ow="、".join(pc(v["mean"], 2) for v in ow.values()), v_no2020=pc(va["去掉 2020 年"]["ret"]), t_no2020=nm(va["去掉 2020 年"]["t"]),
                 rest="、".join("%s %s" % (y, pc(v["ret"])) for y, v in yr.items() if y != "2020"))
    else:
        o.update(rank=d["rank_of_21_23"], nwin=d["n_windows"], maker=pc(d["maker"]["ret"]), maker_t=nm(d["maker"]["t"]), eth_zc=pc(d["eth_zero"]["ret"]), eth_t=nm(d["eth_zero"]["t"]),
                 h2022=pc(d["two_hour"]["20-22"]["ret"]), zc_bad="、".join("%s 年 %s" % (y, pc(v)) for y, v in z["yearly"].items() if v < 0), yearcost=pu(2 * 0.001 * 365, 0))
    return o


REASONS = {
    "G1": ["**回补比例没有流传的那么高，而且不回补的时候亏得多。** {weekends} 个周末里缺口不小于 1% 的有 {n} 个，一周内回补的占 {fill}（24 小时内 {fill24}）。回补的平均赚 {mf}，没回补的 {nu} 笔平均亏 {mu}。合起来赚钱的占 {win}，平均每笔却是 {mean}。",
           "**不是成本问题。** 全区间年化 {ret}（t = {t}），最大回撤 {mdd}；不扣成本也是 {zc}。{n_years} 年里 {n_neg} 年为负。",
           "**亏的那几笔都在大行情里。** {w0d} 那个周末向{w0dir}跳了 {w0g}，往回做之后一周亏 {w0n}；{w1d} 向{w1dir}跳了 {w1g}，亏 {w1n}。周末跳得大，往往是有事发生，行情接着走。",
           "**和 CME 关系不大。** 把“周五收盘”换成一周里别的日子，同样隔两天、同样的规则，回补比例是 {od_fill}，年化 {od_ret}。价格本来就来回波动，两天前的价位之后被碰到是常事。",
           "**变体。** 门槛 0.5%、门槛 2%、最多拿 48 小时、加止损，依次是 {v4}；换成 ETH 是 {v_eth}（t = {t_eth}），不显著，也和 BTC 的结果相反。"],
    "F1": ["**全靠 2020 年。** 54 次里上涨的占 {up}，不扣成本平均每次 {raw_mean}。分年看 2020 年 {y2020}，之后是 {rest}；去掉 2020 年，年化只剩 {v_no2020}（t = {t_no2020}）。",
           "**样本外为负。** 训练段年化 {tr}（t = {t_tr}），验证段 {te}（t = {t_te}）。",
           "**不是议息带来的。** 把同样的 24 小时挪到前一周、后一周、前两周、后两周（都不是议息的日子），不扣成本平均每次是 {ow}。这几年 BTC 本来就是涨的，随便哪个 24 小时平均都是正的。",
           "**统计上不显著。** 全区间年化 {ret}，t = {t}，对 BTC 回归后的超额 t = {ta}；4 个变体依次是 {vars_}。"],
    "T1": ["**手续费。** 每天一进一出，单边 0.10% 一年就是 {yearcost}。全区间年化 {ret}（t = {t}），每一年都亏，累计 {total}。",
           "**这个时段效应本身是真的。** 不扣成本年化 {zc}（t = {t_zc}），训练段 t = {zc_ttr}，验证段 t = {zc_tte}；在 {nwin} 个两小时时段里排第 {rank}，紧挨着的 20–22 点是 {h2022}；ETH 上也有（{eth_zc}，t = {eth_t}）。原文是 2022 年发表的，在它之后的年份里这个现象还在（不扣成本时 {zc_bad}，其余年份为正）。",
           "**但每笔只有 {zc_per}。** 来回的成本超过这个数就是亏的：单边 0.05% 是 {half}；按挂单费率单边 0.02% 算是 {maker}（t = {maker_t}），而且挂单不保证成交。",
           "**变体全部为负。** 20–22 点、22–24 点、只做周一到周五、换成 ETH，依次是 {vars_}。"],
}
ONE = {"G1": "赚钱的占 {win}，年化却是 {ret}，回撤 {mdd}：回补时小赚，不回补时大亏。", "F1": "年化 {ret}，t {t}；去掉 2020 年只剩 {v_no2020}。", "T1": "年化 {ret}（成本一年 {yearcost}）；不扣成本是 {zc}，t {t_zc}。"}
LEFT = {
    "G1": "没有。“多数缺口会回补”是真的（{fill}），但它不构成优势：回补时平均赚 {mf}，不回补时平均亏 {mu}。这和合集第 04 条（不止损的超卖接多）是同一种高胜率陷阱。",
    "F1": "没有。",
    "T1": "UTC 21 点到 23 点这两个小时，BTC 平均是涨的：不扣成本 t = {t_zc}，训练段和验证段各自都接近 3，ETH 上也成立，窗口是原文事先给定的，不是这里挑出来的。它不够付吃单的手续费，不能当成一个策略。能想到的用处是“反正要成交的时候挑时间”：同一笔买入放在 21 点比放在 23 点平均便宜约 {zc_abs}。这个用法没有单独检验过。",
}
KEYNUM = {"G1": "赚钱的占 {win}，年化 **{ret}**，回撤 {mdd}；回补的平均赚 {mf}，没回补的平均亏 {mu}；零成本也是 {zc}",
          "F1": "年化 {ret}，t **{t}**；验证段 {te}；去掉 2020 年只剩 {v_no2020}",
          "T1": "年化 **{ret}**（成本一年 {yearcost}）；零成本 {zc}（t {t_zc}），但每笔只有 {zc_per}"}
DEFECTS = [
    "G1 用的是币安永续的价格，不是 CME 期货自己的价格，两者的基差没有模拟；CME 的节假日休市没有单独处理。",
    "小时线看不到一小时之内的先后顺序。G1 的回补按“这一小时的最低价或最高价触到缺口价位”算，按缺口价位成交；另做了“要穿过 0.1% 才算”的压力测试。",
    "议息声明只有 54 次，样本小；只用了例行会议。",
    "成本按每次开平仓各 0.10% 计；另外报告了零成本、0.05%（T1 还有 0.02%）的结果，不参与判定。",
    "只用了币安一家的数据；ETH 只在邻近变体里用。没有模拟保证金和爆仓，名义金额按 1 倍。",
    "同一项研究累计登记了 36 个候选（其中第六轮的 5 个是合集第 41–45 条，公开得比这一轮晚），t 的门槛因此定在 3.2。",
]


def numbers(i):
    r, d = E[i], g(i)
    a, te, z = r["stats"]["all"], r["stats"]["test"], r["describe"]["zero_cost"]
    rows = [("全区间收益", CLAIMCELL[i], "累计 %s，年化 %s（%s 到 %s）" % (pc(r["total"]), pc(a["ret"]), r["start"], r["end"])),
            ("样本外收益", "—", "2024-01-01 以后：累计 %s，年化 %s，t = %s" % (pc(r["test_total"]), pc(te["ret"]), nm(te["t"]))),
            ("最大回撤", "−22.5%" if i == "T1" else "—", "%s（样本外 %s）" % (pu(a["mdd"]), pu(r["test_mdd"]))),
            ("夏普", "—", "%s（t = %s）" % (nm(a["sharpe"]), nm(a["t"]))),
            ("交易次数", "—", "%d 笔，有仓位的日子占 %s" % (r["trades"]["n"], pu(r["days_in_market"], 0))),
            ("胜率 / 盈亏比", "—", "赚钱的占 %s；平均赚 %s，平均亏 %s" % (d["win"], d["aw"], d["al"])),
            ("对 BTC 回归后的超额", "—", "年化 %s，t = %s" % (pc(a["alpha"]), nm(a["t_alpha"]))),
            ("不扣成本", "—", "年化 %s，t = %s" % (pc(z["ret"]), nm(z["t"])))]
    return "| 项目 | 原声称 | 复核结果 |\n|------|--------|----------|\n" + "\n".join("| %s | %s | %s |" % x for x in rows)


def entry_report(i):
    r, d = E[i], g(i)
    L = ["# %d · %s（%s）" % (r["no"], r["name"], i), "",
         "属于 [量化失败合集](%s)。这一条来自第七轮事先登记的研究（日历和时段类），和同一轮的其他条目共用代码和数据，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % ARCHIVE, "",
         "## 一句话结论", "", ONE[i].format(**d), "",
         "## 原始声称", "",
         "- 作者 / 出处：" + SRC[i],
         "- 声称的收益、回撤、样本外区间：" + CLAIMED[i],
         "- 声称使用的数据与成本假设：" + CLAIMDATA[i], "",
         "## 复核方法", "",
         "- 被检验的规则：" + RULE[i],
         "- 数据来源与区间：币安 BTCUSDT 永续合约的 1 小时 K 线和每次结算的资金费率（币安合约的官方公开接口）；议息日来自美联储网站公布的会议日程。回测区间 %s 到 %s。" % (r["start"], r["end"]),
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第七轮.md》](../事先登记_第七轮.md)，文件的 SHA-256 记在 [登记哈希.txt](../登记哈希.txt)；之后没有改过。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：每次开仓、平仓各付名义金额的 0.10%；持仓跨过结算时刻的计入资金费。另做成本翻倍、晚一小时执行的压力测试。",
         "- 是否样本外：是。训练段到 2023-12-31，验证段从 2024-01-01 起；通过标准要求两段各自 t ≥ 2、全区间 t ≥ %.1f。t 用按日汇总的净收益计算。" % specs.HURDLE, "",
         "## 实际数字", "", numbers(i), "",
         "## 失败原因", ""]
    L += ["%d. %s" % (k + 1, s.format(**d)) for k, s in enumerate(REASONS[i])]
    miss = [k for k, v in r["checks"].items() if not v]
    L += ["", "按《事先登记_第七轮.md》第 4 节，没有满足的标准：" + "；".join(miss) + "。", "",
          "## 剩下的东西", "", LEFT[i].format(**d), "",
          "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py %s" % i, "```", "",
          "归档时的完整输出在 [results/output.txt](../results/output.txt)。", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in DEFECTS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def overview():
    rows = ["| # | 编号 | 策略 | 结论 | 年化净收益 | 夏普 | t | 样本外 t | 最大回撤 | 不扣成本的 t | 档案 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i in IDS:
        r = E[i]
        a = r["stats"]["all"]
        rows.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | [详情](%s) |" % (
            r["no"], i, r["name"], CONCL[i], pc(a["ret"]), nm(a["sharpe"]), nm(a["t"]), nm(r["key"]["t_test"]), pu(a["mdd"]), nm(r["describe"]["zero_cost"]["t"]), FILE[i]))
    return "\n".join(rows)


def failure_report():
    d1, d2, d3 = g("G1"), g("F1"), g("T1")
    L = ["# 第七轮：日历和时段（3 个候选，全部失败）", "",
         "属于 [量化失败合集](%s) 的第 %d 到 %d 条。每一条单独的档案在 [reports/](reports/)，这份是总览。" % (ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "## 一句话结论", "", "CME 缺口回补、议息前埋伏、每天固定两小时买入：3 个全部失败。前两个没有信号，第三个有信号但不够付手续费。", "",
         "## 原始声称", "",
         "- 作者 / 出处：三种“到了某个时刻就该做什么”的说法。CME 缺口必补（流行说法）；议息前漂移（Lucca、Moench，2015）；每天 UTC 21 点买、23 点卖（Padyšák、Vojtko，2022，Quantpedia）。",
         "- 声称的收益、回撤、样本外区间：分别见三份档案。",
         "- 声称使用的数据与成本假设：三者都没有按零售成本算过。", "",
         "## 复核方法", "",
         "- 数据来源与区间：币安 BTCUSDT 永续的 1 小时 K 线和资金费率（官方公开接口），2020-01-01 到 %s；议息日来自美联储网站。" % specs.DATA_END.date(),
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。测之前把 3 个候选的规则和通过标准写进[《事先登记_第七轮.md》](事先登记_第七轮.md)，并记下文件的 SHA-256（[登记哈希.txt](登记哈希.txt)）。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：每次开仓、平仓各付名义金额的 0.10%；持仓跨过结算时刻的计入资金费。",
         "- 是否样本外：是。训练段到 2023 年底，验证段从 2024 年起。",
         "- 门槛：累计 36 个主检验，Bonferroni 校正后是 3.20，取 t ≥ %.1f。" % specs.HURDLE,
         "- 自检（`selftest.py`）：截短行情后，截止日之前的日收益完全不变；三个候选的每一笔交易都用另一种写法重算，净收益一致；夏令时前后的时刻换算核对过。", "",
         "## 实际数字", "", overview(), "",
         "## 失败原因", "",
         "1. **CME 缺口：高胜率陷阱。** 一周内回补的占 {fill}，赚钱的交易占 {win}，但回补时平均赚 {mf}、不回补时平均亏 {mu}，年化 {ret}，最大回撤 {mdd}。把周五换成别的日子，结果差不多。".format(**d1),
         "2. **议息前埋伏：只有 2020 年。** 年化 {ret}（t = {t}），验证段 {te}；去掉 2020 年只剩 {v_no2020}。不是议息的同一时段，平均收益也差不多。".format(**d2),
         "3. **21 到 23 点：信号是真的，手续费更大。** 不扣成本年化 {zc}（t = {t_zc}），每笔 {zc_per}；每天一进一出的成本是一年 {yearcost}，扣完是 {ret}。".format(**d3), "",
         "## 剩下的东西", "", "- " + LEFT["T1"].format(**d3), "",
         "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py       # 3 条全部；末尾一行是 “3 / 3 条和归档数字一致”", "py verify.py G1    # 只跑一条", "py selftest.py     # 自检，几秒钟", "```", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in DEFECTS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def readme():
    L = ["# " + REPO, "",
         "**日历和时段类的 3 个候选，全部失败**。属于 [量化失败合集 quant-failure-archive](%s) 的第 %d 到 %d 条。" % (ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "这 %d 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。" % len(IDS), "", overview(), "",
         "- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)",
         "- 测之前写下的规则和通过标准：[事先登记_第七轮.md](事先登记_第七轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)",
         "- 复现：`py verify.py`（需要 pandas、numpy）；单条用 `py verify.py G1`",
         "- 代码：`specs.py`（三个候选的交易清单、判定）、`engine.py`（读小时线、按交易清单算每天的净收益、统计）、`selftest.py`（自检）、`tools/make_reports.py`",
         "- 数据：`data/`，币安 BTCUSDT、ETHUSDT 永续的 1 小时 K 线和资金费率，截至 %s；`download_data.py` 可以重新下载" % specs.DATA_END.date(), "",
         "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py", "```", "", "不构成任何投资建议。", ""]
    return "\n".join(L)


SHORT = {"G1": "CME 的比特币期货周五收盘、周日开盘，中间价格跳开的那一段叫缺口。缺口不小于 1% 时，周日开盘就往回补的方向做（向上的缺口做空，向下的做多），碰到周五收盘价就平，一周没碰到也平。",
         "F1": "美联储每次例行议息声明前 24 小时做多 BTC，声明发布时平仓。股票上有名的“议息前漂移”搬到 BTC 上。",
         "T1": "每天 UTC 21 点买入 BTC、23 点卖出。出处是 Quantpedia 收录的一篇论文，称这两个小时的收益明显更高。"}


def main_section():
    n, first, last = len(IDS), E[IDS[0]]["no"], E[IDS[-1]]["no"]
    L = ["### %d–%d · 第七轮事先登记的研究：日历和时段（共用一个仓库）" % (first, last), "",
         "这一轮测要用小时线才能检验的三种说法，都是“到了某个时刻就该做什么”。规则和通过标准同样是事先登记的（[事先登记_第七轮.md](%s事先登记_第七轮.md)）。**%d 个全部失败。**" % (BLOB, n), "",
         "- 累计 36 个候选（其中第六轮的 5 个是下面的第 41–45 条，公开得晚），门槛是 t ≥ %.1f。用 BTC 永续的 1 小时线，每次开仓、平仓各付 0.10%%，计入资金费。" % specs.HURDLE,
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
    json.dump(dict(study="第七轮事先登记：日历和时段", threshold_t=specs.HURDLE, registered=len(IDS), failed=sum(1 for i in IDS if E[i]["verdict"] == "失败"), cumulative_registered=36,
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
