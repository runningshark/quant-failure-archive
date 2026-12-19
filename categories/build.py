"""按策略类别重新生成 categories/ 下的页面和 README 里的分类表。

用法：py categories/build.py          （只用标准库）
新条目：先在 README 总表加一行，再在 categories/categories.csv 加一行，然后运行。
"""
import csv, re
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
README = HERE.parent / "README.md"
CATS = [  # 名称, 一句话说明
    ("趋势和均线", "均线交叉、趋势指标翻转、时间序列动量"),
    ("突破", "价格通道、箱体、开盘区间、前高前低突破"),
    ("反转、抄底和回调", "超买超卖逆着做、碰轨回归、跌了接多、回调进场"),
    ("震荡和动量指标", "RSI、随机指标、CCI、MACD、WPR 等，含多指标组合和背离"),
    ("K 线和图形形态", "吞没、十字星、三连阳，双底、头肩、谐波、缠论、波浪"),
    ("支撑阻力和 SMC", "枢轴点、斐波那契、整数关口、VWAP、FVG、订单块、扫流动性"),
    ("选币因子和轮动", "横截面动量、反转、低波动、规模，BTC 和山寨轮动"),
    ("套利、配对和价差", "期现、跨交易所资金费差、配对交易、比值回归"),
    ("资金费、持仓量和爆仓", "资金费极值、多空比、持仓量、强平之后、基差极值"),
    ("订单流和盘口", "主动买卖差、CVD、Footprint、订单簿失衡"),
    ("链上、稳定币和周期估值", "MVRV、交易所余额、稳定币、梅耶倍数、幂律通道"),
    ("宏观、情绪和机构仓位", "利率、美元、VIX、恐惧贪婪、地区溢价、CME 持仓"),
    ("日历和时段", "周几、月初月末、节假日、固定钟点进出"),
    ("事件", "上币、解锁、下架、到期交割、CPI、非农、议息"),
    ("期权和波动率", "卖跨式、备兑、隐含波动率、VIX 期货"),
    ("预测市场", "predict.fun 的 BTC 5 分钟涨跌盘"),
    ("机器学习和统计模型", "遗传规划、树模型、逻辑回归、ARIMA、隐马尔可夫"),
    ("仓位管理、网格和再平衡", "网格、马丁、定投机器人、止损止盈办法、再平衡"),
    ("指标大全（一次测很多条）", "几十到几百条公开规则一起测"),
    ("山寨币暴涨暴跌之后", "大涨后做空、腰斩后接多、追涨"),
]
START, END = "<!-- 分类开始 -->", "<!-- 分类结束 -->"


def load_rows(text):
    rows = []
    for line in text.split("\n"):
        if re.match(r"\| *\d+ *\|", line):
            c = [x.strip() for x in re.split(r"(?<!\\)\|", line)[1:-1]]
            # 标题里可能带没转义的竖线：最后三列固定是 结论、关键数字、仓库
            rows.append((c[0], " / ".join(x for x in c[1:-3] if x), c[-3], c[-2], c[-1]))
    return rows


def filename(i, name):
    return "%02d_%s.md" % (i, re.sub(r"（.*?）", "", name).replace(" ", "").replace("、", "_"))


def main():
    text = README.read_text(encoding="utf-8")
    body = re.sub(re.escape(START) + ".*?" + re.escape(END), "", text, flags=re.S)
    rows = load_rows(body)
    with open(HERE / "categories.csv", encoding="utf-8", newline="") as f:
        cat = {r["id"]: r["category"] for r in csv.DictReader(f)}
    ids, names = [r[0] for r in rows], [n for n, _ in CATS]
    assert len(ids) == len(set(ids)), "README 总表有重复编号"
    assert set(ids) == set(cat), "没分类或多余的编号：%s" % sorted(set(ids) ^ set(cat))
    assert set(cat.values()) <= set(names), "有不认识的类别名"

    table = ["| 类别 | 条数 | 其中 MQL5 代码库 | 包括什么 |", "|---|---|---|---|"]
    for i, (name, desc) in enumerate(CATS, 1):
        mine = [r for r in rows if cat[r[0]] == name]
        ea = [r for r in mine if r[1].startswith("MQL5 代码库 EA")]
        own = [r for r in mine if r not in ea]
        fn = filename(i, name)
        out = ["# %s" % name, "", desc + "。共 %d 条。" % len(mine), "",
               "[← 回总表](../README.md)　本页由 `categories/build.py` 生成，不要手改。", ""]
        for title, part in (("研究条目", own), ("MQL5 代码库 EA", ea)):
            if part:
                out += ["## %s（%d 条）" % (title, len(part)), "",
                        "| # | 策略 | 结论 | 关键数字 | 仓库 |", "|---|---|---|---|---|"]
                for r in part:
                    out.append("| " + " | ".join(r[:4] + (r[4].replace("](repos/", "](../repos/"),)) + " |")
                out.append("")
        (HERE / fn).write_text("\n".join(out), encoding="utf-8", newline="\n")
        table.append("| [%s](categories/%s) | %d | %d | %s |" % (name, quote(fn), len(mine), len(ea), desc))
    table.append("| **合计** | **%d** | **%d** | |" % (len(rows), sum(r[1].startswith("MQL5 代码库 EA") for r in rows)))
    block = "\n".join([START, "## 按策略类别看", "",
        "每条只归一个主类别，按进场的主要理由分。MQL5 代码库的条目按规则文字批量归类后抽查修正，个别可能归得不准；混合多种信号的尤其如此。",
        "", *table, "", END])
    if START in text:
        text = re.sub(re.escape(START) + ".*?" + re.escape(END), lambda m: block, text, flags=re.S)
    else:
        text = text.replace("## 条目\n", block + "\n\n## 条目\n", 1)
    README.write_text(text, encoding="utf-8", newline="\n")
    print("%d 条，%d 类" % (len(rows), len(CATS)))


if __name__ == "__main__":
    main()
