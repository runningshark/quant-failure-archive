# -*- coding: utf-8 -*-
"""
生成 reports/ 下 3 份条目档案、FAILURE_REPORT.md、README.md 和 entry.json。数字全部来自 results/expected.json，不手抄。
用法：  py tools/make_reports.py
合集总仓库 README 里 35–37 的表格行和小节也由这里生成：设环境变量 MAIN_ROWS=<文件路径>、MAIN_SECTION=<文件路径> 再运行。
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import specs               # noqa: E402

REPO = "pairs_trading_failureprove"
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
SLUG = {"S1": "distance_pairs", "S2": "cointegration_pairs", "S3": "ethbtc_ratio"}
FILE = {i: "reports/%d_%s_%s.md" % (E[i]["no"], i, SLUG[i]) for i in IDS}
TITLE = {"S1": "日线 · 距离法配对交易", "S2": "日线 · 协整配对交易", "S3": "日线 · ETH/BTC 比值回归"}
CONCL = {"S1": "确认失败（零成本也不赚）", "S2": "确认失败（方向相反）", "S3": "确认失败（没有信号）"}
POOL = "币池是有永续合约、连续历史不少于 180 天、成交额最高的 30 个币；多空都用永续合约。"
RULE = {
    "S1": "每 4 周重新选一次配对：形成期是此前 180 天，把每个币的价格换算成从 1 开始的净值，取两条净值曲线之差的平方和最小的 10 对（同一个币最多出现在 2 对里）。交易期是接下来的 4 周：价差（两个币的净值之差，交易期开始时重新从 1 算起）的绝对值超过形成期标准差的 2 倍时，做空高的、做多低的，两条腿各占资金的 5%；价差变号时平仓，交易期结束强制平仓。" + POOL,
    "S2": "选对的时间、币池和交易期与第 35 条相同。形成期里对每一对币用对数价格回归 log A = a + b·log B，对残差做单位根检验，取检验值最负的 10 对（b 在 0.5 到 2 之间）。交易期里残差的绝对值超过形成期标准差的 2 倍时开仓：A 一侧占资金的 5%，B 一侧占 5%×b，方向相反；残差变号平仓。" + POOL,
    "S3": "z = (log(ETH/BTC) − 过去 90 天的均值) ÷ 过去 90 天的标准差。z > 2 时做空 ETH、做多 BTC，各占资金的 50%；z < −2 时反过来；z 变号时平仓。两条腿都用永续合约。",
}
SRC = {
    "S1": "Gatev、Goetzmann、Rouwenhorst《Pairs Trading: Performance of a Relative-Value Arbitrage Rule》（Review of Financial Studies，2006），配对交易最常被引用的出处，这里用的就是它的“距离法”。",
    "S2": "配对交易的协整版本（Engle、Granger 的协整检验用来选对），量化教材和教程里的标准做法。",
    "S3": "流行说法“ETH/BTC 汇率偏离了就会回来”。没有找到可以直接对照的正式出处，这是本次研究自己登记的假设。",
}
CLAIMED = {"S1": "原文报告美股上配对组合的年化超额收益最高约 11%。", "S2": "走势相近（协整）的两个资产，价差拉开之后会收回来。", "S3": "比值围绕一个均值波动，偏离大了做回归。"}


def g(i):
    r = E[i]
    a, tr, te, ex, st, va, yr, p, cv = r["stats"]["all"], r["stats"]["train"], r["stats"]["test"], r["extras"], r["stress"], r["variants"], r["yearly"], r["parts"], r["coverage"]
    d = dict(ret=pc(a["ret"]), t=nm(a["t"]), sharpe=nm(a["sharpe"]), mdd=pu(a["mdd"]), tr=pc(tr["ret"]), t_tr=nm(tr["t"]), te=pc(te["ret"]), t_te=nm(te["t"]),
             zc=pc(st["零成本"]["ret"]), t_zc=nm(st["零成本"]["t"]), turn="%.0f" % ex["turnover"], cost=pu(-p["cost"]), spa=pu(abs(p["short_price"])), lp=pc(p["long_price"]),
             opens=cv["opens"], inmkt=pu(cv["days_in_market"], 0), vars_="、".join(pc(v["ret"]) for v in va.values()), nneg=sum(1 for v in va.values() if v["ret"] < 0), nvar=len(va),
             neg_years="、".join(y for y, v in yr.items() if v["ret"] < 0), n_years=len(yr), start=r["start"], end=r["end"])
    short = {"开仓阈值 1.5σ": "v15", "开仓阈值 2.5σ": "v25", "形成期 90 天": "v90", "取 20 对": "v20"}
    for k, v in va.items():
        if k in short:
            d[short[k]] = pc(v["ret"])
    for y, v in yr.items():
        d["y" + y] = pc(v["ret"])
    if "reverse" in r:
        q = r["reverse"]
        d.update(rz=pc(q["ret_zero_cost"]), rtz=nm(q["t_zero_cost"]), rn=pc(q["ret"]), rt=nm(q["t"]), rttr=nm(q["t_train"]), rtte=nm(q["t_test"]))
    return d


REASONS = {
    "S1": ["**零成本也不赚。** 全区间年化 {ret}（t = {t}），不扣成本也是 {zc}（t = {t_zc}）：价差拉开之后并没有收回来的倾向。",
           "**两段都为负。** 训练段年化 {tr}，验证段 {te}；{n_years} 年里 {neg_years} 年为负。",
           "**4 个邻近变体全部为负。** 依次是 {vars_}（阈值 1.5σ、阈值 2.5σ、形成期 90 天、取 20 对）。",
           "**拆开看。** 做空的一侧（涨得多的那个币）每年在价格上亏 {spa}，做多的一侧赚 {lp}，合起来接近零，再扣成本每年 {cost}。"],
    "S2": ["**方向是反的，而且显著。** 全区间年化 {ret}（t = {t}），零成本也是 {zc}（t = {t_zc}），{n_years} 年里每一年都亏，最大回撤 {mdd}。",
           "**形成期里看起来协整，到了交易期继续拉开。** 做空的一侧每年在价格上亏 {spa}，做多的一侧只赚 {lp}：被判成“偏高”的币之后继续跑赢。",
           "**变体。** 开仓阈值 1.5σ 是 {v15}，2.5σ 是 {v25}，取 20 对是 {v20}，形成期 90 天是 {v90}。",
           "**反过来做是事后的方向，也没到门槛。** 把方向反过来（赌价差继续拉开；不是登记的候选，只作说明）：零成本年化 {rz}（t = {rtz}），扣成本后 {rn}（t = {rt}），训练段 t {rttr}，验证段 t {rtte}。"],
    "S3": ["**没有信号。** 全区间年化 {ret}（t = {t}），零成本 {zc}（t = {t_zc}）。",
           "**样本外为负。** 训练段年化 {tr}，验证段 {te}；2025 年一年 {y2025}。",
           "**变体有正有负。** 窗口 60 天、180 天，阈值 1.5、2.5，依次是 {vars_}。",
           "**次数太少。** 六年多只开仓 {opens} 次，就算有效果，统计上也说明不了。"],
}
ONE = {"S1": "年化 {ret}，t {t}；零成本也是 {zc}，价差不回归。", "S2": "方向反了：年化 {ret}，t {t}，每年都亏。", "S3": "年化 {ret}，t {t}；六年多只开仓 {opens} 次。"}
LEFT = {
    "S1": "没有。",
    "S2": "在成交额最高的这批币里，价差拉开之后更常见的是继续拉开，而不是收回来。这和合集第 14 条（一周动量在零成本下为正）、第 18 条（一日反转零成本也亏）是同一件事的不同侧面。反过来做扣成本后 t = {rt}，没到门槛，而且是事后看到的方向，需要新数据确认，不能当成结论。",
    "S3": "没有。这几年 ETH/BTC 的比值是有趋势的，不是围绕一个固定的均值波动；用 90 天的滚动均值去追，开仓次数又太少。",
}
KEYNUM = {"S1": "年化 **{ret}**，t {t}；零成本也是 {zc}；4 个变体全负",
          "S2": "年化 **{ret}**，t **{t}**（方向相反），每年都亏；反过来扣成本后 t {rt}，没到门槛",
          "S3": "年化 {ret}，t **{t}**；验证段 {te}；六年多只开仓 {opens} 次"}
DEFECTS = [
    "盈亏用现货收盘价计算，没有用永续合约自己的价格；`verify.py` 里有换成合约价格的重算，结论不变。",
    "开着的仓位每天调回目标大小（调仓付成本），和“开仓后不动”的做法略有不同。",
    "配对只在成交额最高的 30 个币里选。原文在几百上千只股票里选对，可选的范围大得多；在小币里的结果这里没有测。",
    "协整检验用的是最简单的形式（不带滞后项），只按检验值排序取前 10 对，没有用临界值筛选。",
    "没有模拟强平、保证金占用、极端行情下无法成交的情况。只用了币安一家的数据。",
    "同一项研究累计登记了 28 个候选，t 的门槛因此定在 3.2。",
    "完整的重新下载（`download_data.py`）没有从头到尾重跑过一遍；`data/` 里是下载当时生成的文件。",
]


def numbers(i):
    r, d = E[i], g(i)
    a, te, ex = r["stats"]["all"], r["stats"]["test"], r["extras"]
    rows = [("全区间收益", "显著为正", "累计 %s，年化 %s（%s 到 %s）" % (pc(ex["total"]), pc(a["ret"]), r["start"], r["end"])),
            ("样本外收益", "—", "2024-01-01 以后：累计 %s，年化 %s，t = %s" % (pc(ex["total_test"]), pc(te["ret"]), nm(te["t"]))),
            ("最大回撤", "—", "%s（样本外 %s）" % (pu(a["mdd"]), pu(ex["mdd_test"]))),
            ("夏普", "—", "%s（t = %s）" % (nm(a["sharpe"]), nm(a["t"]))),
            ("交易次数", "—", "开仓 %d 次，年换手 %.0f 倍，有仓位的日子占 %s" % (r["coverage"]["opens"], ex["turnover"], d["inmkt"])),
            ("胜率 / 盈亏比", "—", "按周：赚钱的周占 %s，平均赚 ÷ 平均亏 = %s" % (pu(ex["week_win"], 0), nm(ex["payoff"]))),
            ("对 BTC 回归后的超额", "—", "年化 %s，t = %s" % (pc(a["alpha"]), nm(a["t_alpha"])))]
    return "| 项目 | 原声称 | 复核结果 |\n|------|--------|----------|\n" + "\n".join("| %s | %s | %s |" % x for x in rows)


def entry_report(i):
    r, d = E[i], g(i)
    L = ["# %d · %s（%s）" % (r["no"], r["name"], i), "",
         "属于 [量化失败合集](%s)。这一条来自第五轮事先登记的研究（配对交易），和同一轮的其他条目共用代码和数据，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % ARCHIVE, "",
         "## 一句话结论", "", ONE[i].format(**d), "",
         "## 原始声称", "",
         "- 作者 / 出处：" + SRC[i],
         "- 声称的收益、回撤、样本外区间：" + CLAIMED[i],
         "- 声称使用的数据与成本假设：" + ("原文用 1962–2002 年的美股日线。" if i == "S1" else "—"), "",
         "## 复核方法", "",
         "- 被检验的规则：" + RULE[i],
         "- 数据来源与区间：币安现货全部 USDT 交易对的日线（**包含已下架的币**）和永续合约的资金费率。回测区间 %s 到 %s。" % (r["start"], r["end"]),
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第五轮.md》](../事先登记_第五轮.md)，文件的 SHA-256 记在 [登记哈希.txt](../登记哈希.txt)；之后没有改过。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：单边 0.10%；永续合约持仓计入每天的资金费。另做成本翻倍、晚一天执行、下架惩罚的压力测试。",
         "- 是否样本外：是。训练段到 2023-12-31，验证段从 2024-01-01 起；通过标准要求两段各自 t ≥ 2、全区间 t ≥ %.1f。" % specs.HURDLE, "",
         "## 实际数字", "", numbers(i), "",
         "## 失败原因", ""]
    L += ["%d. %s" % (k + 1, s.format(**d)) for k, s in enumerate(REASONS[i])]
    miss = [k for k, v in r["checks"].items() if not v]
    L += ["", "按《事先登记_第五轮.md》第 4 节，没有满足的标准：" + "；".join(miss) + "。", "",
          "## 剩下的东西", "", LEFT[i].format(**d), "",
          "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py %s" % i, "```", "",
          "归档时的完整输出在 [results/output.txt](../results/output.txt)。", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in DEFECTS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def overview():
    rows = ["| # | 编号 | 策略 | 结论 | 年化净收益 | 夏普 | t | 样本外 t | 最大回撤 | 档案 |", "|---|---|---|---|---|---|---|---|---|---|"]
    for i in IDS:
        r = E[i]
        a = r["stats"]["all"]
        rows.append("| %d | %s | %s | %s | %s | %s | %s | %s | %s | [详情](%s) |" % (r["no"], i, r["name"], CONCL[i], pc(a["ret"]), nm(a["sharpe"]), nm(a["t"]), nm(r["key"]["t_test"]), pu(a["mdd"]), FILE[i]))
    return "\n".join(rows)


def failure_report():
    d1, d2, d3 = g("S1"), g("S2"), g("S3")
    L = ["# 第五轮：配对交易（3 个候选，全部失败）", "",
         "属于 [量化失败合集](%s) 的第 %d 到 %d 条。每一条单独的档案在 [reports/](reports/)，这份是总览。" % (ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "## 一句话结论", "", "距离法、协整法、ETH/BTC 比值回归：3 个全部失败。在大币里，价差拉开之后并不倾向于收回来。", "",
         "## 原始声称", "",
         "- 作者 / 出处：" + SRC["S1"] + "协整法是它在教材里的标准变体；“ETH/BTC 汇率会回来”是加密市场里流行的版本。",
         "- 声称的收益、回撤、样本外区间：" + CLAIMED["S1"],
         "- 声称使用的数据与成本假设：原文用 1962–2002 年的美股日线。", "",
         "## 复核方法", "",
         "- 数据来源与区间：币安现货全部 USDT 交易对的日线（**包含已下架的币**）和永续合约资金费率，2020-07-01 到 %s。" % specs.DATA_END.date(),
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。测之前把 3 个候选的规则和通过标准写进[《事先登记_第五轮.md》](事先登记_第五轮.md)，并记下文件的 SHA-256（[登记哈希.txt](登记哈希.txt)）。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：单边 0.10%；永续合约持仓计入每天的资金费。",
         "- 是否样本外：是。训练段到 2023 年底，验证段从 2024 年起。",
         "- 门槛：累计 28 个主检验，Bonferroni 校正后是 3.12，取 t ≥ %.1f。" % specs.HURDLE,
         "- 自检（`selftest.py`）：截短数据后仓位完全不变；ETH/BTC 那一条用逐日循环重写，仓位逐日相同；距离法的一次选对用逐对循环重算，10 对完全相同；把选对换成随机挑，t 值在 0 附近。", "",
         "## 实际数字", "", overview(), "",
         "## 失败原因", "",
         "1. **价差不回归。** 距离法零成本年化 {zc}（t = {t_zc}），扣成本 {ret}。".format(**d1) + "协整法是显著的负数：年化 {ret}（t = {t}），每一年都亏。".format(**d2),
         "2. **选出来的“相近”和“协整”不延续。** 形成期里走得近的两个币，到了交易期各走各的；被判成偏高的那个币之后继续跑赢（协整法做空一侧每年在价格上亏 {spa}）。".format(**d2),
         "3. **ETH/BTC 这一对没有信号。** 年化 {ret}（t = {t}），六年多只开仓 {opens} 次。".format(**d3), "",
         "## 剩下的东西", "", "- " + LEFT["S2"].format(**d2), "",
         "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py       # 3 条全部；末尾一行是 “3 / 3 条和归档数字一致”", "py verify.py S2    # 只跑一条", "py selftest.py     # 自检，约 1 分钟", "```", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in DEFECTS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def readme():
    L = ["# " + REPO, "",
         "**配对交易的 3 个候选，全部失败**。属于 [量化失败合集 quant-failure-archive](%s) 的第 %d 到 %d 条。" % (ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "这 %d 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。" % len(IDS), "", overview(), "",
         "- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)",
         "- 测之前写下的规则和通过标准：[事先登记_第五轮.md](事先登记_第五轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)",
         "- 复现：`py verify.py`（需要 pandas、numpy）；单条用 `py verify.py S1`",
         "- 代码：`specs.py`（选对、仓位、判定）、`study.py`（读数据、回测引擎、统计）、`selftest.py`（自检）、`tools/make_reports.py`",
         "- 数据：`data/`，币安现货日线（含已下架的币）和永续合约资金费率的快照，截至 %s；`download_data.py` 可以重新下载" % specs.DATA_END.date(), "",
         "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py", "```", "", "不构成任何投资建议。", ""]
    return "\n".join(L)


SHORT = {"S1": "每 4 周在成交额最高的 30 个币里，挑过去 180 天走势最贴近的 10 对；之后 4 周里，一对的价差超过 2 倍标准差就做空高的、做多低的，价差收回来平仓。配对交易最经典的做法。",
         "S2": "和 35 一样，选对的方法换成协整检验：用对数价格回归，挑残差最像“会回到均值”的 10 对。",
         "S3": "ETH/BTC 的比值相对过去 90 天偏离超过 2 倍标准差，就赌它回来：偏高做空 ETH、做多 BTC，偏低反过来。"}


def main_section():
    n, first, last = len(IDS), E[IDS[0]]["no"], E[IDS[-1]]["no"]
    L = ["### %d–%d · 第五轮事先登记的研究：配对交易（共用一个仓库）" % (first, last), "",
         "前面测的都是单个币的择时、按指标排队的多空，或者卖期权。这一轮测“两个币之间的价差会收回来”这一类。规则和通过标准同样是事先登记的（[事先登记_第五轮.md](%s事先登记_第五轮.md)）。**%d 个全部失败。**" % (BLOB, n), "",
         "- 累计 28 个候选，门槛是 t ≥ %.1f。成本单边 0.10%%，多空都用永续合约并计入资金费。" % specs.HURDLE,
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
    json.dump(dict(study="第五轮事先登记：配对交易", threshold_t=specs.HURDLE, registered=len(IDS), failed=sum(1 for i in IDS if E[i]["verdict"] == "失败"), cumulative_registered=28,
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
