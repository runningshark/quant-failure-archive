import json, os
import pandas as pd, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for f in ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", "/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc"):
    if os.path.exists(f): fm.fontManager.addfont(f)
plt.rcParams["font.family"] = "Noto Sans CJK SC"; plt.rcParams["axes.unicode_minus"] = False
d = pd.read_csv(os.path.join(HERE, "data", "portal", "portal_perp_15m_api.csv")); d.index = pd.to_datetime(d.open_time, unit="ms")
d = d.loc["2026-11-26 12:00":].astype(float)
case = json.load(open(os.path.join(HERE, "results", "portal_case24.json"), encoding="utf-8"))
fig, ax = plt.subplots(figsize=(11, 7.2), dpi=150)
t = d.index + pd.Timedelta(minutes=15)
ax.fill_between(t, d.low, d.high, color="#9aa7b8", alpha=0.35, linewidth=0, label="15 分钟最高—最低")
ax.plot(t, d.close, color="#2b3a4e", linewidth=1.1, label="15 分钟收盘价")
ax.set_yscale("log")
groups = {}
for s_ in case["signals"]:
    if s_["first"] is None: continue
    key = (s_["first"], round(s_["entry"], 6)); groups.setdefault(key, []).append(s_)
colors = ["#c0392b", "#d68910", "#d68910", "#1e8449"]
lines = []
for n, ((tm, pe), ss) in enumerate(sorted(groups.items())):
    x = pd.Timestamp(tm) + pd.Timedelta(hours=1)
    col = colors[n % len(colors)]
    ax.scatter([x], [pe], s=150, color=col, zorder=5, edgecolor="white", linewidth=0.8)
    ax.text(x, pe, str(n + 1), color="white", fontsize=8, ha="center", va="center", zorder=6, fontweight="bold")
    r = ss[0]
    names = "、".join(z["signal"].split(" ", 1)[1] for z in ss)
    res = "1 倍空单会爆仓" if r["liquidated_1x"] else f"按 04:30 的价格算 {r['ret_to_now']:+.0%}"
    lines.append((col, f"{n + 1}. {x:%m-%d %H:%M} 开空 {pe:.4f}：{names}。之后最高 {r['max_high_after']:.4f}（{r['worst_pct']:+.0%}），{res}"))
top = case["top"]
ax.annotate(f"最高 {top['high']:.5f}\n（11-28 02:00 那一分钟）", (pd.Timestamp(top["time"]) + pd.Timedelta(minutes=15), top["high"]), xytext=(-150, 0), textcoords="offset points", fontsize=8.5, color="#555",
            arrowprops=dict(arrowstyle="-", color="#888", lw=0.7))
t0 = pd.Timestamp(case["t0"]) + pd.Timedelta(hours=1)
ax.axvline(t0, color="#c0392b", lw=0.8, ls="--"); ax.text(t0, 0.0102, " 触发：1 小时收盘价是\n 24 小时前的 2 倍", fontsize=8, color="#c0392b", va="bottom")
for k, (col, txt) in enumerate(lines):
    fig.text(0.07, 0.165 - k * 0.032, txt, fontsize=8.6, color=col)
ax.set_ylim(0.0095, 0.075)
ax.set_yticks([0.01, 0.015, 0.02, 0.03, 0.04, 0.05, 0.06]); ax.get_yaxis().set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}"))
ax.set_title("PORTALUSDT 永续：TradingView 信号第一次给出做空的位置（事后看，不计入检验）", fontsize=12)
ax.set_xlabel("时间（UTC）"); ax.set_ylabel("价格（对数刻度）")
ax.xaxis.set_major_locator(matplotlib.dates.HourLocator(byhour=[0, 8, 16])); ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%m-%d\n%H:%M"))
ax.grid(alpha=0.25); ax.legend(loc="upper left", fontsize=8, frameon=False)
fig.text(0.01, 0.01, "数据：币安公开行情接口，截到 2026-11-28 04:30（UTC）。没出信号的：Boom Hunter 下跌探测、Exhaustion Signal 看跌 14。", fontsize=7.5, color="#666")
fig.tight_layout(rect=(0, 0.2, 1, 1))
os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
fig.savefig(os.path.join(HERE, "results", "portal_case24.png"))
print("ok")
