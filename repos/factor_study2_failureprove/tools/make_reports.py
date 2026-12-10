# -*- coding: utf-8 -*-
"""
生成 reports/ 下 5 份条目档案、FAILURE_REPORT.md、README.md 和 entry.json。
数字全部来自 results/expected.json（verify.py --update 写出的归档数字），不手抄。
用法：  py tools/make_reports.py
合集总仓库（quant-failure-archive）README 里 25–29 的表格行和小节也由这里生成：
设环境变量 MAIN_ROWS=<文件路径>、MAIN_SECTION=<文件路径> 再运行，就会写到这两个文件里。
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import study as S          # noqa: E402
import specs               # noqa: E402

REPO = "factor_study2_failureprove"
URL = "https://github.com/runningshark/" + REPO
BLOB = URL + "/blob/master/"
ROUND1 = "https://github.com/runningshark/factor_study_failureprove"
ARCHIVE = "https://github.com/runningshark/quant-failure-archive"
CLONE = ["git clone " + URL, "cd " + REPO]
E = json.load(open(os.path.join(S.RES, "expected.json"), encoding="utf-8"))
IDS = [s["id"] for s in specs.SPECS]

pc = lambda x, d=1: "—" if x is None else ("%+.*f%%" % (d, 100 * x)).replace("-", "−")
pu = lambda x, d=1: "—" if x is None else ("%.*f%%" % (d, 100 * x)).replace("-", "−")
nm = lambda x, d=2: "—" if x is None else ("%.*f" % (d, x)).replace("-", "−")
bold = lambda s: "**" + s.replace("（", "**（", 1) if "（" in s else "**" + s + "**"

SLUG = {"N1": "new_listing_short_7_90", "N2": "new_listing_short_91_365", "P1": "retail_ls_ratio", "P2": "top_trader_ratio", "P3": "oi_growth"}
FILE = {i: "reports/%d_%s_%s.md" % (E[i]["no"], i, SLUG[i]) for i in IDS}
TITLE = {"N1": "周线 · 做空新上线的币（第 7–90 天）", "N2": "周线 · 做空新上线的币（第 91–365 天）", "P1": "周线 · 散户多空比（反向）",
         "P2": "周线 · 大户持仓多空比（跟随）", "P3": "周线 · 持仓量增速（反向）"}
CONCL = {"N1": "确认失败（新币会跌，但做空不赚钱）", "N2": "确认失败（牛市里被逼空）", "P1": "确认失败（样本外反转）",
         "P2": "确认失败（跟着大户反而亏）", "P3": "确认失败（方向相反）"}

NEWDEF = "“新币”指 2020 年以后上线、币安现货上线不早于合约上线前 30 天、不在人工排除名单里的 U 本位永续（完整定义见《事先登记_第二轮.md》第 3 节）。"
POS = "每周日收盘（周一 00:00 UTC），在成交额最高的 30 个有永续合约的币里，%s，等权，多空各占资金的 50%%，持有一周。信号取周日当天全部 5 分钟样本的平均；当周有数据的币不足 24 个时空仓。"
RULE = {
    "N1": "每周日收盘（周一 00:00 UTC），做空全部满足条件的新币永续合约：上线第 7 到 90 天、当天有价格、最近 7 天日成交额中位数不低于 1000 万美元；每个币占资金的 min(5%, 50% ÷ 个数)，不足 3 个时空仓。同时等额做多 20 个最活跃的老币（现货历史不少于 365 天）的永续合约，等权。" + NEWDEF,
    "N2": "和第 25 条相同，币龄窗口换成上线第 91 到 365 天，成交额条件换成此前 30 天中位数不低于 1000 万美元。" + NEWDEF,
    "P1": POS % "按“全部账户多空人数比”（币安公布的 Long/Short Ratio，归档字段 `count_long_short_ratio`）排序，做多比值最低的 10 个、做空最高的 10 个",
    "P2": POS % "按“大户持仓多空比”（Top Trader Long/Short Ratio (Positions)，归档字段 `sum_toptrader_long_short_ratio`）排序，做多比值最高的 10 个、做空最低的 10 个",
    "P3": POS % "按持仓量一周的增速（本周日平均持仓量 ÷ 上周日平均持仓量 − 1，按币的数量计，归档字段 `sum_open_interest`）排序，做多增速最低的 10 个、做空最高的 10 个",
}
REPORTS = "行业报告：Animoca Research（2024）统计五家交易所 773 个新上线代币，中位数表现 −40% 到 −70%；Messari 对 2025 年币安全部新上线现货的模拟组合到 2026 年 3 月为 −71%。"
CLAIM = {
    "N1": dict(src="流行说法“上币即巅峰”“新币上线就该做空”。数据依据是" + REPORTS,
               ret="这些报告说的是买入新币会亏，没有说做空能赚。“做空新币”是由此推出来的流行做法，本条检验的就是这一步推论。",
               data="报告用的是买入持有的原始涨跌幅，没有对冲大盘，没有算做空要付的资金费和交易成本。"),
    "N2": dict(src="同第 25 条。行业报告统计的下跌大多发生在上线后的几个月到一年里。",
               ret="同第 25 条。本条检验的是把做空的时间放到上线三个月以后（避开最初的炒作和逼空）是否可行。",
               data="同第 25 条。"),
    "P1": dict(src="流行说法“币安多空比是反向指标，散户扎堆做多就该做空”（各类行情网站和交易教程）。学术上，Dunbar、Owusu-Amoako《Predictability of crypto returns: The impact of trading behavior》（2023）报告散户投机者的净空头行为能显著预测加密货币收益。",
               ret="多空比处在极端时，价格倾向于向相反方向走。没有一个统一的收益数字。",
               data="流行说法通常只举个别时点的例子；论文的样本和这里不同，没有在这里复核。"),
    "P2": dict(src="流行说法“跟着大户走”：币安公布的“大户持仓多空比”常被当作聪明钱的方向。没有找到可以直接对照的正式出处，这是本次研究自己登记的假设。",
               ret="大户偏多的币之后表现更好。",
               data="—"),
    "P3": dict(src="流行说法“持仓量暴增说明杠杆过热，容易连环爆仓，应该回避或做空”。商品期货上的文献方向相反：Hong、Yogo《What does futures market interest tell us about the macroeconomy and asset prices?》（Journal of Financial Economics，2012）报告持仓量增长预示之后上涨。",
               ret="这里登记的是流行说法的方向：做空持仓量增长最快的。",
               data="—"),
}


def g(i):
    """把一条的归档数字整理成写文字时好用的样子。"""
    r = E[i]
    a, tr, te, ex, st, va, yr, p = r["stats"]["all"], r["stats"]["train"], r["stats"]["test"], r["extras"], r["stress"], r["variants"], r["yearly"], r["parts"]
    d = dict(ret=pc(a["ret"]), t=nm(a["t"]), sharpe=nm(a["sharpe"]), mdd=pu(a["mdd"]), tr=pc(tr["ret"]), t_tr=nm(tr["t"]), te=pc(te["ret"]), t_te=nm(te["t"]),
             zc=pc(st["零成本"]["ret"]), t_zc=nm(st["零成本"]["t"]), turn="%.0f" % ex["turnover"], cost=pu(-p["cost"]), ww=pu(-ex["worst_week"]),
             short_price=pc(p["short_price"]), short_fund=pc(p["short_fund"]), long_price=pc(p["long_price"]), long_fund=pc(p["long_fund"]),
             fund=pc(p["short_fund"] + p["long_fund"]), price=pc(p["short_price"] + p["long_price"]),
             vmin=nm(min(v["t"] for v in va.values())), vmax=nm(max(v["t"] for v in va.values())), nvar=len(va),
             weeks_active=r["coverage"]["weeks_active"], weeks=r["coverage"]["weeks"], active_start=r["active"]["start"])
    for y, v in yr.items():
        d["y" + y] = pc(v["ret"])
    if "event" in r:
        e = r["event"]
        d.update(coins=e["coins"], down=pu(e["bh_down"], 0), med=pc(e["bh_median"]), mean=pc(e["bh_mean"]), funding_ann=pu(-e["funding_ann"]),
                 btc=pc(va["只用 BTC 对冲"]["ret"]))
        for y, v in r["parts_yearly"].items():
            d["spa" + y], d["sfa" + y] = pu(abs(v["short_price"])), pu(abs(v["short_fund"]))
    if "reverse" in r:
        q = r["reverse"]
        d.update(rz=pc(q["ret_zero_cost"]), rtz=nm(q["t_zero_cost"]), rn=pc(q["ret"]), rt=nm(q["t"]), rte=pc(q["ret_test"]), rtte=nm(q["t_test"]))
    if i == "P1":
        d.update(alt=pc(va["信号换一种算法"]["ret"]), t_alt=nm(va["信号换一种算法"]["t"]), v6=nm(va["每边 6 个"]["t"]))
    return d


REASONS = {
    "N1": ["**新币确实跌，但做空吃不到这个跌幅。** 不经过回测直接统计：{coins} 个新币从上线第 7 天持有到第 90 天，{down} 下跌，中位数 {med}，平均却是 {mean}，因为少数暴涨的币把平均数拉成了正的。做空吃的是平均数，不是中位数：空头一侧的价格盈亏是每年 {short_price}。见 `verify.py` 输出里“不经过回测、直接统计”一行。",
           "**牛市里被逼空。** 2021 年和 2024 年，空头一侧在价格上分别亏掉 {spa2021} 和 {spa2024}（按日盈亏相加，占资金的比例）；最差的一周组合亏 {ww}，最大回撤 {mdd}。",
           "**新币下跌的年份，资金费把利润吃掉。** 2025、2026 年空头一侧在价格上赚了 {spa2025}、{spa2026}，但付出的资金费是 {sfa2025}、{sfa2026}（同样按日相加）。窗口内做空平均每年要付约 {funding_ann} 的资金费，说明做空新币的人已经很多了。",
           "**对冲和变体都救不了。** 全区间年化 {ret}（t = {t}），训练段 {tr}，验证段 {te}；只用 BTC 对冲是 {btc}；5 个邻近变体全部为负。"],
    "N2": ["**同样是少数暴涨拉高平均。** {coins} 个新币从上线第 91 天持有到第 365 天，{down} 下跌，中位数 {med}，平均却是 {mean}。空头一侧的价格盈亏是每年 {short_price}。",
           "**2021 年一年亏掉近一半。** 组合 2021 年 {y2021}：上线不到一年的币在牛市里涨得比老币多得多，空头一侧的亏损远大于多头一侧的盈利。",
           "**两段都是负的。** 训练段年化 {tr}（t = {t_tr}），验证段 {te}（t = {t_te}）；5 个邻近变体、3 项压力测试全部为负。",
           "**这个窗口里资金费不是问题**（空头一侧每年 {short_fund}），亏在价格上。"],
    "P1": ["**样本外反过来了。** 训练段（到 2023 年底）年化 {tr}（t = {t_tr}），验证段 {te}（t = {t_te}）；2023 年一年 {y2023}，之后三年是 {y2024}、{y2025}、{y2026}。",
           "**赚的主要是资金费，不是指标。** 拆开看：两侧的资金费合计约每年 {fund}，价格盈亏合计约 {price}，成本 {cost}。散户扎堆做多的币正好是资金费高的币，这个指标大体上是资金费的另一种读法。见 `verify.py` 输出里“收益拆分”一行。",
           "**换一种算法就变号。** 信号改成一周的变化，年化 {alt}（t = {t_alt}）；每边 6 个时 t = {v6}。",
           "**全区间不显著。** t = {t}，零成本也只有 {t_zc}。"],
    "P2": ["**方向是负的。** 年化 {ret}（t = {t}），训练段 {tr}、验证段 {te} 都亏；{nvar} 个邻近变体全部为负（t 从 {vmin} 到 {vmax}）。",
           "**跟着大户还要倒贴资金费。** 两侧资金费合计每年约 {fund}：大户持仓偏多的币资金费更高，做多它们要付钱。",
           "**可用的数据很短。** 归档里这个字段 2022 年几乎是空的，{weeks} 周里实际有仓位的只有 {weeks_active} 周，主要在 2023 年以后，训练段只有一年左右。"],
    "P3": ["**方向和流行说法相反。** 做空持仓量增长最快的、做多最慢的：年化 {ret}（t = {t}），零成本也是 {zc}（t = {t_zc}）；有仓位以来每一年都亏。",
           "**亏在多头一侧。** 持仓量增长最慢（常常是在减少）的币之后继续走弱：多头一侧的价格盈亏每年 {long_price}，空头一侧 {short_price}。",
           "**换手高。** 年换手 {turn} 倍，成本每年 {cost}。",
           "**反过来做也不够。** 把方向反过来（不是登记的候选，只作说明）：零成本年化 {rz}（t = {rtz}），扣成本后 {rn}（t = {rt}），验证段 {rte}（t = {rtte}）。"],
}
ONE = {"N1": "新币 {down} 下跌，但做空年化 {ret}、回撤 {mdd}。", "N2": "年化 {ret}，t {t}；2021 年一年 {y2021}。",
       "P1": "训练段 t {t_tr}，验证段年化 {te}；全区间 t {t}。", "P2": "年化 {ret}，t {t}；两段都亏，{nvar} 个变体全负。",
       "P3": "方向反了：年化 {ret}，t {t}；反过来扣成本后 t {rt}。"}
LEFT = {
    "N1": "新币会跌这件事是真的：上线第 7 天买入、持有到第 90 天，{down} 的币是亏的，中位数 {med}。能用的结论是“别在上线头几个月买新币”，而不是“做空它”。负的资金费说明做空这个方向已经很拥挤。",
    "N2": "和第 25 条一样：上线第 91 天买入、持有到第 365 天，{down} 下跌，中位数 {med}。结论同样是不要买，而不是做空。",
    "P1": "没有可以单独拿出来用的东西。收益里主要是资金费；多空比本身没有带来额外的信息。",
    "P2": "没有。",
    "P3": "持仓量增长快的币之后表现更好，方向和商品期货上的文献（Hong、Yogo）一致。但扣成本后不显著，验证段接近零，而且这是事后看到的方向，不能当成结论。",
}
KEYNUM = {
    "N1": "新币第 7–90 天 {down} 下跌（中位数 {med}），做空却年化 **{ret}**、回撤 **{mdd}**；做空一年要付约 {funding_ann} 资金费",
    "N2": "年化 **{ret}**，t {t}；2021 年 **{y2021}**；5 个变体全负",
    "P1": "训练段 t {t_tr} → 验证段 **{te}**（t {t_te}）；全区间 t **{t}**；收益主要是资金费",
    "P2": "年化 **{ret}**，t **{t}**；两段都亏，{nvar} 个变体全负",
    "P3": "年化 **{ret}**，t **{t}**（方向相反）；反过来扣成本后 t {rt}，验证段 {rte}",
}

COMMON = ["只用了币安一家的数据。",
          "没有模拟强平、保证金占用、极端行情下无法成交的情况。",
          "同一项研究累计登记了 19 个候选（第一轮 14 个，这一轮 5 个），t 的门槛因此定在 3.1。只看这一条时，不要用 2.0 的门槛去读它。",
          "完整的重新下载（`download_data.py` 加 `download2.py`）没有从头到尾重跑过一遍；`data/` 里是下载当时生成的文件。"]
NEW_DEF = ["“新币”靠规则加一份人工排除名单来认，名单不全：例如 LEND→AAVE、ERD→EGLD、BTT→BTTC 这几次改名没有被排除，这几个币仍被当成新币。按登记不再修改名单；这类漏网会把效应冲淡，不会把它放大。",
           "新币的买卖价差很可能大于 0.10%；做了成本三倍的压力测试，没有用真实的盘口数据。",
           "做空一侧没有模拟逼空时被强平或追加保证金，只设了单币 5% 的上限。",
           "每个合约只用上线后 14 个月的数据；下架后重新上线的只算第一次。",
           "多头对冲篮子按现货成交额选币、用合约价格计算（没有合约价格的日子用现货）。"]
POS_DEF = ["官方归档的 metrics 在 2021 年 12 月以前只有 BTC 有数据，所以实际从 2021-12 才有仓位。登记的区间从 2020-10 起，前面一年多是空仓，全区间的年化和夏普因此被摊薄（t 基本不受影响）；“从第一次有仓位算起”的数字见 `verify.py` 的输出。",
           "每周只取周日一天的平均值作信号，没有用一周内的变化过程。",
           "盈亏用现货收盘价计算；`verify.py` 里有换成合约价格的重算，结论不变。",
           "没有核对币安对“多空比”“大户”的统计口径在这几年里有没有变过。"]
EXTRA = {"P2": ["“大户持仓多空比”这个字段在 2022 年的归档里几乎是空的，实际样本主要是 2023 年以后。"]}


def defects(i):
    return (NEW_DEF if E[i]["kind"] == "new" else EXTRA.get(i, []) + POS_DEF) + COMMON


def numbers_table(i):
    r = E[i]
    a, te, ex = r["stats"]["all"], r["stats"]["test"], r["extras"]
    claim0 = "买入新币的中位数表现 −40% 到 −70%（Animoca）；−71%（Messari）" if r["kind"] == "new" else "—"
    rows = [("全区间收益", claim0, "累计 %s，年化 %s（%s 到 %s）" % (pc(ex["total"]), pc(a["ret"]), r["start"], r["end"])),
            ("样本外收益", "—", "2024-01-01 以后：累计 %s，年化 %s，t = %s" % (pc(ex["total_test"]), pc(te["ret"]), nm(te["t"]))),
            ("最大回撤", "—", "%s（样本外 %s）" % (pu(a["mdd"]), pu(ex["mdd_test"]))),
            ("夏普", "—", "%s（t = %s）" % (nm(a["sharpe"]), nm(a["t"]))),
            ("交易次数", "—", "调仓 %d 次，年换手 %.1f 倍" % (ex["rebalances"], ex["turnover"])),
            ("胜率 / 盈亏比", "—", "按周：赚钱的周占 %s，平均赚 ÷ 平均亏 = %s" % (pu(ex["week_win"], 0), nm(ex["payoff"]))),
            ("对市场回归后的超额", "—", "年化 %s，t = %s" % (pc(a["alpha"]), nm(a["t_alpha"])))]
    return "| 项目 | 原声称 | 复核结果 |\n|------|--------|----------|\n" + "\n".join("| %s | %s | %s |" % x for x in rows)


def entry_report(i):
    r, c, d = E[i], CLAIM[i], g(i)
    new = r["kind"] == "new"
    L = ["# %d · %s（%s）" % (r["no"], r["name"], i), "",
         "属于 [量化失败合集](%s)。这一条来自第二轮事先登记的研究，和同一轮的其他条目共用代码和数据，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % ARCHIVE, "",
         "## 一句话结论", "", ONE[i].format(**d), "",
         "## 原始声称", "",
         "- 作者 / 出处：" + c["src"],
         "- 声称的收益、回撤、样本外区间：" + c["ret"],
         "- 声称使用的数据与成本假设：" + c["data"], "",
         "## 复核方法", "",
         "- 被检验的规则：" + RULE[i],
         "- 数据来源与区间：" + ("币安 U 本位永续合约的日线、成交额和资金费率（官方归档，**含已下架的合约**，共 %d 个，其中按定义算新币的 %d 个）；对冲篮子用第一轮的现货面板选币。回测区间 %s 到 %s。" % (len(specs.NEW), len(specs.NEWCOINS), r["start"], r["end"]) if new else
                          "币安官方归档的 `metrics`（每 5 分钟一条的持仓量和多空比）；币池用第一轮的现货面板（**含已下架的币**）；资金费率来自官方归档。登记的区间 %s 到 %s，实际从 %s 起才有仓位。" % (r["start"], r["end"], r["active"]["start"])),
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。规则、参数、通过标准在看到任何结果之前写进了[《事先登记_第二轮.md》](../事先登记_第二轮.md)，文件的 SHA-256 记在 [登记哈希.txt](../登记哈希.txt)；之后没有改过，也没有调参。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：单边 0.10%（手续费加滑点）；永续合约持仓计入每天的资金费（多头付、空头收）。另做成本翻倍、晚一天执行、" + ("成本三倍" if new else "下架惩罚") + "的压力测试。",
         "- 是否样本外：是。训练段到 2023-12-31，验证段从 2024-01-01 起；通过标准要求两段各自 t ≥ 2、全区间 t ≥ %.1f。" % specs.HURDLE, "",
         "## 实际数字", "", numbers_table(i), "",
         "## 失败原因", ""]
    L += ["%d. %s" % (k + 1, s.format(**d)) for k, s in enumerate(REASONS[i])]
    miss = [k for k, v in r["checks"].items() if not v]
    L += ["", "按《事先登记_第二轮.md》第 5 节，没有满足的标准：" + "；".join(miss) + "。", "",
          "## 剩下的东西", "", LEFT[i].format(**d), "",
          "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py %s" % i, "```", "",
          "输出里的“核对”一行会把这次算出来的数字和归档时的数字逐项比较。归档时的完整输出在 [results/%s.txt](../results/%s.txt)。" % (i, i), "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in defects(i)]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def overview_table():
    rows = ["| # | 编号 | 策略 | 结论 | 年化净收益 | 夏普 | t | 样本外 t | 最大回撤 | 档案 |", "|---|---|---|---|---|---|---|---|---|---|"]
    for i in IDS:
        r = E[i]
        a = r["stats"]["all"]
        rows.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s | [详情](%s) |" % (
            r["no"], i, r["name"], CONCL[i], pc(a["ret"]), nm(a["sharpe"]), nm(a["t"]), nm(r["key"]["t_test"]), pu(a["mdd"]), FILE[i]))
    return "\n".join(rows)


def failure_report():
    n, d1, d2, p1, p3 = len(IDS), g("N1"), g("N2"), g("P1"), g("P3")
    first, last = E[IDS[0]]["no"], E[IDS[-1]]["no"]
    L = ["# 第二轮事先登记的 5 个候选：全部失败", "",
         "属于 [量化失败合集](%s) 的第 %d 到 %d 条。每一条单独的档案在 [reports/](reports/)，这份是总览。第一轮（14 个候选，11 个失败）在 [factor_study_failureprove](%s)。" % (ARCHIVE, first, last, ROUND1), "",
         "## 一句话结论", "",
         "第二轮事先登记 5 个候选、门槛 t ≥ %.1f：没有一个通过，也没有一个进入“待观察”，%d 个全部失败。" % (specs.HURDLE, n), "",
         "## 原始声称", "",
         "- 作者 / 出处：这不是某一个人的策略。第一轮的失败集中在成本、样本外衰减、收益来自大盘三种，所以这一轮只挑换手低、说得出是谁在付钱、多空对冲的做法：做空新上线的币（两个时间窗口），以及三个持仓拥挤度指标（散户多空比、大户持仓多空比、持仓量增速）。每一条各自的出处见 reports/ 里对应的档案。",
         "- 声称的收益、回撤、样本外区间：各条不同。新币效应来自行业报告（买入新币的中位数表现 −40% 到 −70%）；拥挤度指标来自流行说法，没有统一的收益数字。",
         "- 声称使用的数据与成本假设：行业报告用买入持有的原始涨跌幅，不对冲、不算资金费和成本。", "",
         "## 复核方法", "",
         "- 数据来源与区间：币安 U 本位永续合约的日线、成交额和资金费率（官方归档，**含已下架的合约**，共 %d 个，其中按定义算新币的 %d 个）；官方归档的 `metrics`（持仓量、多空比）；选币池沿用第一轮的现货面板（含已下架的币）。数据截至 %s。" % (len(specs.NEW), len(specs.NEWCOINS), specs.DATA_END.date()),
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。测之前把 5 个候选的规则、参数和通过标准写进[《事先登记_第二轮.md》](事先登记_第二轮.md)，并记下文件的 SHA-256（[登记哈希.txt](登记哈希.txt)），之后不改、不调参。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：单边 0.10%；永续合约持仓计入每天的资金费。压力测试：成本翻倍、晚一天执行；新币两条另做成本三倍，拥挤度三条另做下架惩罚。",
         "- 是否样本外：是。训练段到 2023-12-31，验证段从 2024-01-01 起。",
         "- 门槛：累计 19 个主检验（第一轮 14 个，这一轮 5 个），Bonferroni 校正后是 3.01，取 t ≥ %.1f；另外要求训练段、验证段各自 t ≥ 2.0，对市场回归后的超额 t ≥ 2.0，邻近变体全部为正，压力测试后仍为正。" % specs.HURDLE,
         "- 自检（`selftest.py`）：把数据截短后重算，截止日之前的仓位完全不变；200 个随机信号在零成本下 t 值平均 −0.01、标准差 1.03；持仓量增速的多空组合和新币空头一侧各用另一种写法独立重算，和回测引擎逐周对得上。", "",
         "## 实际数字", "",
         overview_table(), "",
         "## 失败原因", "",
         "按重要性排序的三个共同原因。每一条各自的原因见它的档案。", "",
         "1. **观察是对的，由它推出来的交易是错的。** 新币确实跌：上线第 7 到 90 天，{down} 的新币下跌，中位数 {med}。但平均是 {mean}，少数暴涨的币让空头在牛市里被逼空（N1 最大回撤 {mdd}）；新币下跌的年份，空头又要付很高的资金费（窗口内平均每年约 {funding_ann}）。“买了会亏”不等于“做空能赚”。".format(**d1),
         "2. **拥挤度指标要么没有独立的信息，要么方向相反。** 散户多空比的收益主要是资金费（两侧合计每年约 {fund}，价格盈亏约 {price}）；跟随大户持仓是负的；持仓量增速的方向和流行说法相反（t = {t3}）。".format(t3=p3["t"], **p1),
         "3. **样本外。** 散户多空比训练段 t = {t_tr}，验证段年化 {te}（t = {t_te}）。".format(**p1), "",
         "## 剩下的东西", "",
         "- 对普通人有用的一条：别在上线的头一年买新币（第 7–90 天持有 {down} 下跌；".format(**d1) + "第 91–365 天持有 {down} 下跌，中位数 {med}）。这是“不要做什么”，不是一个能赚钱的策略。".format(**d2),
         "- 持仓量增长快的币之后表现更好（和商品期货上的文献方向一致），但扣成本后不显著（t = {rt}），验证段接近零，而且是事后看到的方向。".format(**p3),
         "- 两轮累计 19 个事先登记的候选，没有一个通过。", "",
         "## 复现命令", "",
         "```bash"] + CLONE + ["pip install pandas numpy",
         "py verify.py                  # 5 条全部，约半分钟；末尾一行是 “5 / 5 条和归档数字一致”",
         "py verify.py N1               # 只跑一条",
         "py selftest.py                # 自检，约 2 分钟", "```", "",
         "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in COMMON[:2] + NEW_DEF[:3] + POS_DEF[:2] + EXTRA["P2"] + COMMON[3:]]
    L += ["- 设计候选时已经读过相关的行业报告和流行说法；新币效应的依据来自 2024–2025 年，这段时间在验证段里。", "", "不构成任何投资建议。", ""]
    return "\n".join(L)


def readme():
    first, last = E[IDS[0]]["no"], E[IDS[-1]]["no"]
    L = ["# " + REPO, "",
         "**第二轮事先登记的 5 个候选，全部失败**。属于 [量化失败合集 quant-failure-archive](%s) 的第 %d 到 %d 条。" % (ARCHIVE, first, last), "",
         "这 %d 条来自同一次研究，共用一套代码和数据，所以放在同一个仓库里。门槛 t ≥ %.1f 是按两轮累计 19 个候选定的，拆开会丢掉这个前提。" % (len(IDS), specs.HURDLE), "",
         overview_table(), "",
         "- 总览和共同的方法：[FAILURE_REPORT.md](FAILURE_REPORT.md)",
         "- 每一条的档案（按合集模板）：[reports/](reports/)",
         "- 测之前写下的规则和通过标准：[事先登记_第二轮.md](事先登记_第二轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)",
         "- 复现：`py verify.py`（需要 pandas、numpy），结果写到 `results/output.txt`；单条用 `py verify.py N1`",
         "- 代码：`study.py`（读数据、选币池、回测引擎、统计，和第一轮相同）、`specs.py`（5 个条目的定义和判定）、`selftest.py`（自检）、`tools/make_reports.py`（把归档数字填进各份档案）",
         "- 数据：`data/`。第一轮的现货面板（币安现货日线，含已下架的币，截至 %s）；这一轮新增的 `perp2_*`（全部 U 本位永续上线后 14 个月的日线、成交额、资金费）和 `metrics_weekly`（持仓量、多空比）" % specs.DATA_END.date(),
         "- 重新下载：`download_data.py`（现货面板）和 `download2.py`（这一轮新增的数据）",
         "- 归档时的原始输出：`results/`", "",
         "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py", "```", "",
         "不构成任何投资建议。", ""]
    return "\n".join(L)


SHORT_RULE = {
    "N1": "每周日收盘，做空上线第 7 到 90 天、日成交额不低于 1000 万美元的新币永续（每个最多占资金的 5%，合计最多 50%），同时等额做多 20 个最活跃的老币对冲。检验的是“新币上线后都会跌，所以做空它”。",
    "N2": "和 25 一样，换成上线第 91 到 365 天的币，避开刚上线时的炒作。",
    "P1": "每周日收盘，在成交额最高的 30 个有永续合约的币里，做多“全部账户多空人数比”最低的 10 个、做空最高的 10 个，等权，持有一周。检验的是“多空比是反向指标”。",
    "P2": "和 27 一样，信号换成“大户持仓多空比”，方向是跟随：做多大户最偏多的 10 个、做空最偏空的 10 个。",
    "P3": "和 27 一样，信号换成持仓量一周的增速：做多增长最慢的 10 个、做空增长最快的 10 个。检验的是“持仓量暴增说明杠杆过热”。",
}


def main_section():
    """总仓库 README 里 25–29 的小节：一段共同说明，然后每条一节，写法和合集里其他条目一致。"""
    n, first, last = len(IDS), E[IDS[0]]["no"], E[IDS[-1]]["no"]
    L = ["### %d–%d · 第二轮事先登记的研究（共用一个仓库）" % (first, last), "",
         "14–24 的失败集中在成本、样本外衰减、收益来自大盘三种，所以第二轮只挑换手低、说得出是谁在付钱、多空对冲的做法：做空新上线的币，以及三个持仓拥挤度指标。测之前同样把规则、参数和通过标准写死（[事先登记_第二轮.md](%s事先登记_第二轮.md)，并记下文件的 SHA-256）。**%d 个全部失败**，没有一个进入“待观察”。" % (BLOB, n), "",
         "- **门槛随累计个数提高到 t ≥ %.1f。** 两轮累计 19 个候选。下面每一条的 t 都按这个门槛读。" % specs.HURDLE,
         "- 数据是币安全部 U 本位永续（含已下架的）的日线、成交额、资金费，加上官方归档的持仓量和多空比；成本单边 0.10%，计入资金费；训练段到 2023 年底，验证段从 2024 年起。",
         "- 这 %d 条共用一个仓库 [%s](%s)（需要 pandas、numpy），每条用自己的编号单独复现。总览见 [FAILURE_REPORT.md](%sFAILURE_REPORT.md)。" % (n, REPO, URL, BLOB), ""]
    for i in IDS:
        d = g(i)
        L += ["### %d · %s" % (E[i]["no"], TITLE[i].split(" · ", 1)[1]), "",
              "%s（[档案](%s%s)）" % (SHORT_RULE[i], BLOB, FILE[i]), ""]
        L += ["- " + s.format(**d).replace("见 `verify.py` 输出里“不经过回测、直接统计”一行。", "").replace("见 `verify.py` 输出里“收益拆分”一行。", "") for s in REASONS[i]]
        if not LEFT[i].startswith("没有"):
            L.append("- 剩下的线索：" + LEFT[i].format(**d))
        L += ["", "```bash"] + CLONE + ["py verify.py %s" % i, "```", ""]
    return "\n".join(L)


def main():
    root = S.HERE
    os.makedirs(os.path.join(root, "reports"), exist_ok=True)
    for i in IDS:
        open(os.path.join(root, FILE[i]), "w", encoding="utf-8").write(entry_report(i))
    open(os.path.join(root, "FAILURE_REPORT.md"), "w", encoding="utf-8").write(failure_report())
    open(os.path.join(root, "README.md"), "w", encoding="utf-8").write(readme())
    entry = dict(study="第二轮事先登记的 5 个候选", data_end=str(specs.DATA_END.date()), cost_per_side=S.COST, split=str(S.SPLIT.date()),
                 threshold_t=specs.HURDLE, registered=len(IDS), failed=sum(1 for i in IDS if E[i]["verdict"] == "失败"), cumulative_registered=19,
                 entries=[dict(no=E[i]["no"], id=i, name=E[i]["name"], verdict=E[i]["verdict"], conclusion=CONCL[i], report=FILE[i]) for i in IDS])
    json.dump(entry, open(os.path.join(root, "entry.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    rows = ["| %d | %s | %s | %s | [%s · %s](%s%s) |" % (E[i]["no"], TITLE[i], bold(CONCL[i]), KEYNUM[i].format(**g(i)), REPO, i, BLOB, FILE[i]) for i in IDS]
    if os.environ.get("MAIN_ROWS"):
        open(os.environ["MAIN_ROWS"], "w", encoding="utf-8").write("\n".join(rows) + "\n")
    if os.environ.get("MAIN_SECTION"):
        open(os.environ["MAIN_SECTION"], "w", encoding="utf-8").write(main_section())
    print("写好了 %d 份 reports、FAILURE_REPORT.md、README.md、entry.json" % len(IDS))


if __name__ == "__main__":
    main()
