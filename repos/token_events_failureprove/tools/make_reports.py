# -*- coding: utf-8 -*-
"""
生成 reports/ 下 5 份条目档案、FAILURE_REPORT.md、README.md 和 entry.json。数字全部来自 results/expected.json，不手抄。
用法：  py tools/make_reports.py
合集总仓库 README 里 41–45 的表格行和小节也由这里生成：设环境变量 MAIN_ROWS=<文件路径>、MAIN_SECTION=<文件路径> 再运行。
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import specs               # noqa: E402

REPO = "token_events_failureprove"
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
SLUG = {"U1": "short_before_unlock", "U2": "short_after_unlock", "U3": "dilution_long_short", "D1": "short_after_delist_notice", "M1": "short_after_monitoring_tag"}
FILE = {i: "reports/%d_%s_%s.md" % (E[i]["no"], i, SLUG[i]) for i in IDS}
TITLE = {"U1": "日线 · 解锁前 14 天做空", "U2": "日线 · 解锁后 14 天做空", "U3": "周线 · 稀释多空（空临近解锁的，多已经放完的）", "D1": "日线 · 下架公告后做空", "M1": "日线 · 观察标签后做空"}
CONCL = {"U1": "确认失败（不显著，挑日子没有用）", "U2": "确认失败（前段是亏的）", "U3": "确认失败（不显著）", "D1": "确认失败（样本不足，放宽后亏损）", "M1": "确认失败（消息当天就消化完了）"}
NEED = {"U1": True, "U2": True, "U3": True, "D1": False, "M1": False}
HEDGE = "多头一侧是对冲篮子：第一轮现货面板里有永续合约、现货历史不少于 365 天、成交额最高的 20 个币（当天在做空的不算），等权，合计等于空头合计。"
LIQ = "流动性条件：合约此前 30 天日成交额的中位数不低于 1000 万美元。"
EVENT = "悬崖解锁事件：某个币的团队、顾问、投资人在 D 日解锁的数量 ≥ 15 天前流通量的 1%，并且至少是前一天解锁量的 10 倍（每天匀速释放的不算）。"
RULE = {
    "U1": EVENT + "对每个事件做空这个币的永续合约，吃 D−14 到 D−1 这 14 天的收益。每个币的权重 = −min(5%, 50% ÷ 个数)，不足 3 个空仓。" + HEDGE + LIQ,
    "U2": EVENT + "对每个事件做空这个币的永续合约，吃 D 到 D+13 这 14 天的收益（含解锁当天）。每个币的权重 = −min(5%, 50% ÷ 个数)，不足 3 个空仓。" + HEDGE + LIQ,
    "U3": "每周日收盘。空头：未来 30 天团队、顾问、投资人的解锁量 ≥ 当前流通量 1% 的币。多头：剩余待解锁的这类筹码不到流通量 1% 的币（已经放完，或者本来就没有）。两边各自等权，每个币最多 5%，每边合计最多 50%，任何一边不足 5 个空仓。都用永续合约。" + LIQ,
    "D1": "事件：币安下架目录里标题形如 “Binance Will Delist A, B and C on YYYY-MM-DD” 的公告，标题里的每个币是一个事件。从公告当天的日线收盘起做空这个币的永续合约，拿到合约的最后一根日线为止，最多 30 天。每个币的权重 = −min(5%, 50% ÷ 个数)。" + HEDGE + LIQ,
    "M1": "事件：币安标题里有 “Extend the Monitoring Tag to (Include) A, B & C” 的公告，被列入的每个币是一个事件。从公告当天的日线收盘起做空这个币的永续合约，吃 30 天的收益。每个币的权重 = −min(5%, 50% ÷ 个数)。" + HEDGE + LIQ,
}
KEYROCK = "做市商 Keyrock 的报告《From Locked to Liquidity: What 16,000+ Token Unlocks Teach Us》（2024）。"
SRC = {"U1": KEYROCK, "U2": KEYROCK, "U3": KEYROCK + "以及 2024 年以来流行的说法“低流通、高估值的币被解锁压着跌”。", "D1": "流行说法“被币安下架的币会暴跌，公告一出就做空”。没有找到可以直接对照的正式出处。",
       "M1": "流行说法“被币安打上观察标签的币是下架预备队，打标签就做空”。没有找到可以直接对照的正式出处。"}
CLAIMED = {"U1": "90% 的解锁带来价格压力，影响常常从解锁前 30 天开始，团队解锁最差（约 −25%）。", "U2": "同上；解锁之后价格继续承压。", "U3": "同上。", "D1": "—", "M1": "—"}
CLAIMDATA = {"U1": "原报告统计的是原始涨跌幅，没有对冲大盘，没有算做空要付的资金费和成本。", "U2": "同上。", "U3": "同上。", "D1": "—", "M1": "—"}


def g(i):
    r = E[i]
    a, tr, te, ex, st, va, yr, p, c, d = r["stats"]["all"], r["stats"]["train"], r["stats"]["test"], r["extras"], r["stress"], r["variants"], r["yearly"], r["parts"], r["coverage"], r["describe"]
    vl = list(va.values())
    o = dict(ret=pc(a["ret"]), t=nm(a["t"]), sharpe=nm(a["sharpe"]), mdd=pu(a["mdd"]), tr=pc(tr["ret"]), t_tr=nm(tr["t"]), te=pc(te["ret"]), t_te=nm(te["t"]), ta=nm(a["t_alpha"]),
             zc=pc(st["零成本"]["ret"]), t_zc=nm(st["零成本"]["t"]), c2=pc(st["成本翻倍"]["ret"]), c3=pc(st["成本三倍"]["ret"]), dl=pc(st["晚一天执行"]["ret"]),
             sp=pc(p["short_price"]), sf=pc(p["short_fund"]), lp=pc(p["long_price"]), lf=pc(p["long_fund"]), cost=pa(p["cost"]), turn="%.0f" % ex["turnover"],
             vars_="、".join(pc(v["ret"]) for v in vl), vmax="%s" % nm(max(v["t"] for v in vl)), events=d["events"], split=r["split"], start=r["start"], end=r["end"],
             inmkt=pu(c["days_in_market"], 0), nshort="%.1f" % c["avg_shorts_active"], worst_day=pa(ex["worst_day"]),
             sp_a=pa(p["short_price"]), sf_a=pa(p["short_fund"]), lp_a=pa(p["long_price"]), lf_a=pa(p["long_fund"]))
    if i == "U1":
        assert p["short_price"] > 0 and p["short_fund"] < 0 and p["long_price"] < 0 and p["long_fund"] < 0, "U1 的收益拆分方向变了，文字要跟着改"
    for y, v in yr.items():
        o["y" + y] = pc(v["ret"])
    for k, v in zip(("v1", "v2", "v3", "v4", "v5"), vl):
        o[k], o[k + "t"] = pc(v["ret"]), nm(v["t"])
    if "all_stats" in d:
        q = d["all_stats"]
        o.update(n_all=q["n"], down=pu(q["down"], 0), median=pc(q["median"]), mean=pc(q["mean"]), rel_down=pu(q["rel_down"], 0), rel_median=pc(q["rel_median"]), rel_mean=pc(q["rel_mean"]), tokens=d.get("tokens", 0))
    if "placebo" in d:
        q = d["placebo"]
        o.update(pl_n=q["n"], pl_mean=nm(q["mean"]), pl_ge=q["not_worse"], sizes="；".join("%s：%d 个，相对大盘平均 %s" % (k, v["n"], pc(v["rel_mean"])) for k, v in d["by_size"].items()))
    if "day0" in d:
        q, lo = d["day0"], d["loose"]
        o.update(d0_down=pu(q["down"], 0), d0_med=pc(q["median"]), held="%.0f" % d["held_days_median"], sq="、".join("%s %s" % (x["token"], pc(x["raw"], 0)) for x in d["squeezes"]),
                 lo_n=lo["events"], lo_ret=pc(lo["ret"]), lo_t=nm(lo["t"]), lo_day=pa(lo["worst_day"]), lo_week=pa(lo["worst_week"]))
    if i == "U3":
        o.update(nS="%.0f" % d["n_short"], nL="%.0f" % d["n_long"])
    return o


REASONS = {
    "U1": ["**多数会跌，但幅度很小。** {n_all} 个事件里，解锁前 14 天下跌的占 {down}（流传的说法是 90%），中位数 {median}；减去同期 30 币等权篮子之后，跑输的占 {rel_down}，平均只有 {rel_mean}。按解锁量占流通量分：{sizes}。",
           "**挑日子没有用。** 同样的币、同样多的事件，把日期换成随机的，重复 {pl_n} 次，t 平均 {pl_mean}；真实日期的 t 是 {t}，{pl_n} 次里有 {pl_ge} 次不比它差。那点正收益来自“这批还在解锁期的币整体跑输老币”，和解锁那一天无关。",
           "**不显著，也不稳定。** 全区间年化 {ret}（t = {t}），前段 t = {t_tr}，后段 t = {t_te}；2024 年 {y2024}、2025 年 {y2025}、2026 年 {y2026}。",
           "**做空一侧赚的被吃掉大半。** 空头一侧在价格上每年赚 {sp_a}，付资金费 {sf_a}；对冲篮子每年亏 {lp_a}，另付资金费 {lf_a}；成本每年 {cost}。成本三倍后只剩 {c3}。",
           "**变体。** 窗口 7 天、窗口 30 天、门槛 0.5%、门槛 5%、只用 BTC 对冲，依次是 {vars_}，t 最高 {vmax}。"],
    "U2": ["**解锁之后并没有明显多跌。** {n_all} 个事件里，解锁后 14 天下跌的占 {down}，中位数 {median}；减去同期 30 币等权篮子之后，平均只有 {rel_mean}。按解锁量占流通量分：{sizes}。",
           "**前段是亏的。** 2023 年底以前年化 {tr}（t = {t_tr}），2024 年以后 {te}（t = {t_te}）；全区间 t = {t}。",
           "**随机日期更好。** 同样的币、同样多的事件，日期换成随机的，重复 {pl_n} 次，t 平均 {pl_mean}，其中 {pl_ge} 次不比真实日期差。",
           "**经不起成本。** 成本翻倍 {c2}，成本三倍 {c3}，晚一天执行 {dl}。",
           "**变体。** 窗口 7 天、窗口 30 天、门槛 0.5%、门槛 5%、只用 BTC 对冲，依次是 {vars_}，t 最高 {vmax}。"],
    "U3": ["**方向和说法一致，但太吵。** 全区间年化 {ret}，t 只有 {t}，最大回撤 {mdd}；2021 年一年 {y2021}。前段 t = {t_tr}，后段 t = {t_te}。",
           "**收益来自多头那一组，不是来自做空解锁币。** 多头（筹码已经放完的币，平均 {nL} 个）每年在价格上赚 {lp}；空头（临近大额解锁的币，平均 {nS} 个）每年在价格上是 {sp}，做空它们本身是亏的。",
           "**把多头换成普通的对冲篮子就没有了。** 这个变体年化 {v4}（t = {v4t}）。",
           "**其余变体。** 空头门槛 0.5%、空头门槛 3%、改看未来 90 天，依次是 {v1}、{v2}、{v3}；对市场回归后的超额 t = {ta}。"],
    "D1": ["**跌在公告当天，这一段吃不到。** {n_all} 个当时有合约的下架事件，公告当天下跌的占 {d0_down}，中位数 {d0_med}。规则是公告当天收盘才进场，检验的是看到公告再动手的人。",
           "**之后多数继续跌，平均却是涨的。** 从公告当天收盘拿到合约下架（中位数 {held} 天），下跌的占 {down}，中位数 {median}，平均是 {mean}：少数被逼空暴涨的把平均数拉成了正的（{sq}）。",
           "**合格的事件太少。** 满足成交额条件、实际开仓的只有 {events} 个，按登记的规则直接记为失败（样本不足）。这 {events} 个的结果是年化 {ret}（t = {t}）。",
           "**放宽门槛就亏。** 成交额门槛降到 200 万美元有 {lo_n} 个事件，年化 {lo_ret}（t = {lo_t}），最差的一天亏 {lo_day}，最差的一周亏 {lo_week}。"],
    "M1": ["**消息当天就反映完了。** {n_all} 个事件，公告当天下跌的占 {d0_down}，中位数 {d0_med}，这一段吃不到。之后 30 天下跌的占 {down}，但减去同期 30 币等权篮子之后平均是 {rel_mean}，什么都不剩。",
           "**同样有逼空。** 打标签之后涨得最多的：{sq}。",
           "**不显著。** 实际开仓 {events} 个事件，全区间年化 {ret}（t = {t}），前段 t = {t_tr}，后段 t = {t_te}。",
           "**变体。** 拿 14 天、拿 60 天、成交额门槛 200 万美元、只用 BTC 对冲，依次是 {vars_}；门槛放宽后有 {lo_n} 个事件，最差的一周亏 {lo_week}。"],
}
ONE = {"U1": "年化 {ret}，t {t}；同样的币随机挑日子做空，效果一样。", "U2": "年化 {ret}，t {t}；前段是亏的，随机日期反而更好。", "U3": "年化 {ret}，t {t}；多头换成普通篮子就变成 {v4}。",
       "D1": "合格的事件只有 {events} 个；放宽门槛后年化 {lo_ret}，偶尔一次逼空亏掉很多。", "M1": "年化 {ret}，t {t}；公告当天跌完，之后相对大盘什么都不剩。"}
LEFT = {
    "U1": "还在解锁期的币整体跑输老币，这在真实日期和随机日期的结果里都看得到（t 在 1 上下），但没有到显著的程度，也和解锁的日子无关。“解锁前会跌”作为描述大体成立（{down} 下跌），作为交易依据不成立。",
    "U2": "和第 41 条相同：跑输是这批币的常态，不是解锁那一天带来的。",
    "U3": "方向和流传的说法一致（临近大额解锁的币跑输筹码已经放完的币），多空年化 {ret}，但 t 只有 {t}，而且主要来自多头那一组。需要更长的样本才能下结论。",
    "D1": "能用的结论是反过来的：别在下架公告之后去做空流动性差的币。多数时候小赚，偶尔一次被逼空亏掉很多，和合集第 25 条（做空新上线的币）是同一种死法。",
    "M1": "没有。",
}
KEYNUM = {"U1": "年化 {ret}，t **{t}**；解锁前下跌的占 {down}（不是 90%），相对大盘平均只跑输 {rel_abs}；随机日期的 t 平均 {pl_mean}",
          "U2": "年化 {ret}，t **{t}**；前段 {tr}；随机日期的 t 平均 {pl_mean}，比真实日期高",
          "U3": "年化 {ret}，t **{t}**，回撤 {mdd}；多头换成普通篮子变成 {v4}",
          "D1": "合格事件只有 **{events}** 个；公告当天中位数 {d0_med}（吃不到），之后平均 {mean}（逼空）；门槛放宽后年化 {lo_ret}",
          "M1": "年化 {ret}，t **{t}**；公告当天中位数 {d0_med}（吃不到），之后相对大盘平均 {rel_mean}"}
DEFECTS = [
    "**U1、U2、U3 不能只靠这个仓库复现。** 解锁时间表取自 DefiLlama（取数方式见登记文件第 1 节）。按它的使用条款数据不能转载，所以仓库里没有这份数据，也没有对应的下载脚本；有数据授权的人按 [data/README.md](%sdata/README.md) 的格式准备两个文件后可以重算。D1、M1 可以直接复现。" % BLOB,
    "解锁时间表是 2026-11-26 的版本，项目中途改过时间表的看不出来；DefiLlama 没有收录的项目不在样本里。",
    "“项目 → 合约”的价格核对规则误伤了两个对应关系（HFT、UXLINK：合约最后一个交易日的价格和现货差得远），按登记的规则没有改。",
    "币安公告的标题和发布时间取自币安网站的公告接口；`data/announcements.csv` 只保留了规则用到的 65 条。公告类只有 2024 年以后有像样的样本。",
    "日线回测：公告后几个小时内的走势、逼空时的滑点和爆仓都没有模拟。只用了币安一家的数据。",
    "登记时累计 33 个候选，t 的门槛是 3.2。这一轮（第六轮）做在第七轮之前，公开得晚，所以编号排在第七轮（38–40）后面。",
]


def numbers(i):
    r, d = E[i], g(i)
    a, te, ex = r["stats"]["all"], r["stats"]["test"], r["extras"]
    rows = [("全区间收益", "显著为正", "累计 %s，年化 %s（%s 到 %s）" % (pc(ex["total"]), pc(a["ret"]), r["start"], r["end"])),
            ("后段收益", "—", "%s 以后：累计 %s，年化 %s，t = %s" % (r["split"], pc(ex["total_test"]), pc(te["ret"]), nm(te["t"]))),
            ("最大回撤", "—", "%s（后段 %s）" % (pu(a["mdd"]), pu(ex["mdd_test"]))),
            ("夏普", "—", "%s（t = %s）" % (nm(a["sharpe"]), nm(a["t"]))),
            ("交易次数", "—", ("有仓位的周 %d 个" % r["describe"]["events"] if i == "U3" else "实际开仓的事件 %d 个" % r["describe"]["events"]) + "，年换手 %s 倍，有仓位的日子占 %s" % (d["turn"], d["inmkt"])),
            ("胜率 / 盈亏比", "—", "按周：赚钱的周占 %s，平均赚 ÷ 平均亏 = %s" % (pu(ex["week_win"], 0), nm(ex["payoff"]))),
            ("对市场回归后的超额", "—", "年化 %s，t = %s" % (pc(a["alpha"]), nm(a["t_alpha"])))]
    return "| 项目 | 原声称 | 复核结果 |\n|------|--------|----------|\n" + "\n".join("| %s | %s | %s |" % x for x in rows)


def entry_report(i):
    r, d = E[i], g(i)
    L = ["# %d · %s（%s）" % (r["no"], r["name"], i), "",
         "属于 [量化失败合集](%s)。这一条来自第六轮事先登记的研究（事件类），和同一轮的其他条目共用代码和数据，总览见 [FAILURE_REPORT.md](../FAILURE_REPORT.md)。" % ARCHIVE, "",
         "## 一句话结论", "", ONE[i].format(**d), "",
         "## 原始声称", "",
         "- 作者 / 出处：" + SRC[i],
         "- 声称的收益、回撤、样本外区间：" + CLAIMED[i],
         "- 声称使用的数据与成本假设：" + CLAIMDATA[i], "",
         "## 复核方法", "",
         "- 被检验的规则：" + RULE[i],
         "- 数据来源与区间：" + ("代币解锁时间表来自 DefiLlama（不随仓库分发，见“已知缺陷”）；" if NEED[i] else "币安公告的标题和发布时间；") + "事件涉及的永续合约（含已下架的）的日线、成交额、资金费率来自币安的官方接口。回测区间 %s 到 %s。" % (r["start"], r["end"]),
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。规则、参数、通过标准在计算任何收益之前写进了[《事先登记_第六轮.md》](../事先登记_第六轮.md)，文件的 SHA-256 记在 [登记哈希.txt](../登记哈希.txt)；之后没有改过。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：单边 0.10%；永续合约持仓计入每天的资金费。另做成本翻倍、成本三倍、晚一天执行的压力测试。",
         "- 是否样本外：是。前段到 %s 的前一天，后段从这一天起（登记时定的）；通过标准要求两段各自 t ≥ 2、全区间 t ≥ %.1f。" % (r["split"], specs.HURDLE), "",
         "## 实际数字", "", numbers(i), "",
         "## 失败原因", ""]
    L += ["%d. %s" % (k + 1, s.format(**d)) for k, s in enumerate(REASONS[i])]
    miss = [k for k, v in r["checks"].items() if not v]
    L += ["", "按《事先登记_第六轮.md》第 5 节，没有满足的标准：" + "；".join(miss) + ("；并且实际开仓的事件少于 %d 个。" % specs.MIN_EVENTS if not r["enough_events"] else "。"), "",
          "## 剩下的东西", "", LEFT[i].format(**d), "",
          "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py %s" % i, "```", "",
          ("这一条需要 DefiLlama 的解锁时间表才能重算；没有的时候上面的命令只打印归档时的数字。" if NEED[i] else "这一条可以直接复现。") + "归档时的完整输出在 [results/output.txt](../results/output.txt)。", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in DEFECTS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def overview():
    rows = ["| # | 编号 | 策略 | 结论 | 年化净收益 | 夏普 | t | 前段 t / 后段 t | 最大回撤 | 能否直接复现 | 档案 |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for i in IDS:
        r = E[i]
        a = r["stats"]["all"]
        rows.append("| %d | %s | %s | %s | %s | %s | %s | %s / %s | %s | %s | [详情](%s) |" % (
            r["no"], i, r["name"], CONCL[i], pc(a["ret"]), nm(a["sharpe"]), nm(a["t"]), nm(r["key"]["t_train"]), nm(r["key"]["t_test"]), pu(a["mdd"]), "需要 DefiLlama 数据" if NEED[i] else "能", FILE[i]))
    return "\n".join(rows)


def failure_report():
    d = {i: g(i) for i in IDS}
    L = ["# 第六轮：事件类（5 个候选，全部失败）", "",
         "属于 [量化失败合集](%s) 的第 %d 到 %d 条。每一条单独的档案在 [reports/](reports/)，这份是总览。" % (ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "## 一句话结论", "", "代币解锁前后做空、下架公告后做空、观察标签后做空：5 个全部失败。事件前后币价多数会跌，但跌的那一段要么吃不到，要么小到盖不住对冲、资金费和成本。", "",
         "## 原始声称", "",
         "- 作者 / 出处：" + KEYROCK + "下架和观察标签两条是流行说法。",
         "- 声称的收益、回撤、样本外区间：" + CLAIMED["U1"],
         "- 声称使用的数据与成本假设：" + CLAIMDATA["U1"], "",
         "## 复核方法", "",
         "- 数据来源与区间：代币解锁时间表（DefiLlama，不随仓库分发）；币安的下架公告和观察标签公告；事件涉及的 %d 个永续合约（含已下架的）的日线、成交额、资金费率（币安官方接口），到 %s。" % (len(specs.EV), specs.DATA_END.date()),
         "- 复现方式（逐位复现 / 重写 / 只做统计检验）：重写。测之前把 5 个候选的规则和通过标准写进[《事先登记_第六轮.md》](事先登记_第六轮.md)，并记下文件的 SHA-256（[登记哈希.txt](登记哈希.txt)）。",
         "- 成本假设（手续费、滑点、资金费、借贷利息）：单边 0.10%；永续合约持仓计入每天的资金费。做空事件里的币，等额做多 20 个最活跃的老币对冲。",
         "- 是否样本外：是。解锁三条以 2024-01-01 分前后两段；公告两条的事件几乎都在 2024 年以后，登记时改以 2026-01-01 分段。",
         "- 门槛：登记时累计 33 个主检验，Bonferroni 校正后是 3.17，取 t ≥ %.1f。" % specs.HURDLE,
         "- 自检（`selftest.py`）：截短行情后仓位完全不变；悬崖解锁事件用不依赖 pandas 的写法重算，956 个完全一致；观察标签的空头仓位逐条公告重算，完全一致；随机日期的对照见第 41、42 条。", "",
         "## 实际数字", "", overview(), "",
         "## 失败原因", "",
         "1. **解锁前后多数会跌，但远没有流传的那么夸张。** 解锁前 14 天下跌的占 {down}，相对大盘平均只跑输 {rel_abs}；解锁后 14 天相对大盘平均 ".format(rel_abs=pa(E["U1"]["describe"]["all_stats"]["rel_mean"]), **d["U1"]) + "{rel_mean}。".format(**d["U2"]),
         "2. **挑日子没有用。** 同样的币换成随机日期做空，解锁前的 t 平均 {pl_mean}（真实日期 {t}），".format(**d["U1"]) + "解锁后的 t 平均 {pl_mean}（真实日期 {t}）。".format(**d["U2"]),
         "3. **稀释多空的收益来自多头。** 年化 {ret}（t = {t}），多头换成普通篮子变成 {v4}。".format(**d["U3"]),
         "4. **下架和观察标签：跌在公告那一刻，之后是逼空。** 公告当天的中位数是 {d0_med}".format(**d["D1"]) + " 和 {d0_med}，看到公告再动手吃不到；".format(**d["M1"]) + "下架公告之后平均是 {mean}（{sq}）。".format(**d["D1"]), "",
         "## 剩下的东西", "", "- " + LEFT["U1"].format(**d["U1"]), "- " + LEFT["D1"].format(**d["D1"]), "",
         "## 复现命令", "", "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py       # D1、M1 重新计算并核对；U1–U3 没有 DefiLlama 数据时只显示归档数字", "py verify.py M1    # 只跑一条", "py selftest.py     # 自检", "```", "",
          "## 已知缺陷 / 未验证部分", ""]
    L += ["- " + s for s in DEFECTS]
    L += ["", "不构成任何投资建议。", ""]
    return "\n".join(L)


def readme():
    L = ["# " + REPO, "",
         "**事件类的 5 个候选，全部失败**。属于 [量化失败合集 quant-failure-archive](%s) 的第 %d 到 %d 条。" % (ARCHIVE, E[IDS[0]]["no"], E[IDS[-1]]["no"]), "",
         "这 %d 条来自同一次事先登记的研究，共用一套代码和数据，所以放在同一个仓库里。" % len(IDS), "", overview(), "",
         "**关于复现：** 第 44、45 条（下架公告、观察标签）clone 下来就能重算。第 41–43 条用到 DefiLlama 的代币解锁时间表，它的使用条款不允许转载，所以这份数据和下载脚本不在仓库里；"
         "`verify.py` 对这三条只显示归档时的数字。有数据授权的人按 [data/README.md](data/README.md) 的格式准备文件后可以重算。", "",
         "- 总览：[FAILURE_REPORT.md](FAILURE_REPORT.md)；每一条的档案：[reports/](reports/)",
         "- 测之前写下的规则和通过标准：[事先登记_第六轮.md](事先登记_第六轮.md)，它的 SHA-256 在 [登记哈希.txt](登记哈希.txt)",
         "- 复现：`py verify.py`（需要 pandas、numpy）；单条用 `py verify.py D1`",
         "- 代码：`specs.py`（五个候选的仓位、判定）、`events.py`（公告标题怎么拆、币怎么对到合约、解锁时间表怎么整理）、`study.py`（回测引擎、统计）、`selftest.py`（自检）、`tools/make_reports.py`",
         "- 数据：见 [data/README.md](data/README.md)；`download_data.py` 可以重新下载合约行情", "",
         "```bash"] + CLONE + ["pip install pandas numpy", "py verify.py", "```", "", "不构成任何投资建议。", ""]
    return "\n".join(L)


SHORT = {"U1": "团队、顾问、投资人的筹码一次解锁不少于流通量的 1% 时，提前 15 天做空这个币，解锁前一天平仓，同时等额做多 20 个最活跃的老币对冲。检验的是“解锁前会砸盘”。",
         "U2": "和 41 一样，换成解锁前一天做空、拿到解锁后第 13 天。检验的是“解锁之后还会跌”。",
         "U3": "每周做空未来 30 天有大额解锁的币，做多筹码已经放完的币。检验的是“解锁压力大的币跑输”。",
         "D1": "币安公告要下架某个币，当天收盘做空它的合约，拿到合约下架。检验的是“被下架的币会暴跌”。",
         "M1": "币安给某个币打上观察标签，当天收盘做空它的合约，拿 30 天。检验的是“观察标签是下架预备队”。"}


def main_section():
    n, first, last = len(IDS), E[IDS[0]]["no"], E[IDS[-1]]["no"]
    L = ["### %d–%d · 第六轮事先登记的研究：代币事件（共用一个仓库）" % (first, last), "",
         "测“某件事发生前后做空”这一类：代币解锁、币安下架公告、币安观察标签。规则和通过标准同样是事先登记的（[事先登记_第六轮.md](%s事先登记_第六轮.md)）。**%d 个全部失败。**" % (BLOB, n), "",
         "- 这一轮做在第七轮（38–40）之前，公开得晚，所以编号排在后面。登记时累计 33 个候选，门槛是 t ≥ %.1f。做空事件里的币，等额做多 20 个最活跃的老币对冲；成本单边 0.10%%，计入资金费。" % specs.HURDLE,
         "- **第 41–43 条不能只靠仓库复现**：解锁时间表来自 DefiLlama，它的使用条款不允许转载，数据和下载脚本都没有放进仓库（需要的文件格式见 [data/README.md](%sdata/README.md)）。第 44、45 条可以直接复现。" % BLOB,
         "- 这 %d 条共用一个仓库 [%s](%s)（需要 pandas、numpy）。总览见 [FAILURE_REPORT.md](%sFAILURE_REPORT.md)。" % (n, REPO, URL, BLOB), ""]
    for i in IDS:
        d = g(i)
        L += ["### %d · %s" % (E[i]["no"], TITLE[i].split(" · ", 1)[1]), "", "%s（[档案](%s%s)）" % (SHORT[i], BLOB, FILE[i]), ""]
        L += ["- " + s.format(**d) for s in REASONS[i]]
        if not LEFT[i].startswith("没有"):
            L.append("- 剩下的线索：" + LEFT[i].format(**d))
        L += ["", "```bash"] + CLONE + ["py verify.py %s" % i + ("      # 没有 DefiLlama 数据时只显示归档数字" if NEED[i] else ""), "```", ""]
    return "\n".join(L)


def main():
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    for i in IDS:
        open(os.path.join(ROOT, FILE[i]), "w", encoding="utf-8").write(entry_report(i))
    open(os.path.join(ROOT, "FAILURE_REPORT.md"), "w", encoding="utf-8").write(failure_report())
    open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8").write(readme())
    json.dump(dict(study="第六轮事先登记：事件类", threshold_t=specs.HURDLE, registered=len(IDS), failed=sum(1 for i in IDS if E[i]["verdict"] == "失败"), cumulative_registered=33,
                   entries=[dict(no=E[i]["no"], id=i, name=E[i]["name"], verdict=E[i]["verdict"], conclusion=CONCL[i], report=FILE[i], reproducible_from_repo=not NEED[i]) for i in IDS]),
              open(os.path.join(ROOT, "entry.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    rows = []
    for i in IDS:
        d = g(i)
        if "all_stats" in E[i]["describe"]:
            d["rel_abs"] = pa(E[i]["describe"]["all_stats"]["rel_mean"])
        rows.append("| %d | %s | %s | %s | [%s · %s](%s%s) |" % (E[i]["no"], TITLE[i], bold(CONCL[i]), KEYNUM[i].format(**d), REPO, i, BLOB, FILE[i]))
    if os.environ.get("MAIN_ROWS"):
        open(os.environ["MAIN_ROWS"], "w", encoding="utf-8").write("\n".join(rows) + "\n")
    if os.environ.get("MAIN_SECTION"):
        open(os.environ["MAIN_SECTION"], "w", encoding="utf-8").write(main_section())
    print("写好了 %d 份 reports、FAILURE_REPORT.md、README.md、entry.json" % len(IDS))


if __name__ == "__main__":
    main()
