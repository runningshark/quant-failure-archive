# -*- coding: utf-8 -*-
"""
第七轮自检。用法：py selftest.py
1. 未来函数：把行情截短到某一天，这一天 8 天之前的每日收益必须和用全部数据算出来的完全一样。
2. T1：不用引擎，直接拿 21 点和 23 点两个价格算每笔的净收益，必须和引擎一致。
3. F1：逐笔手算（两个价格、两次成本、跨过的每次资金费），时区换算改用 zoneinfo，必须和引擎一致。
4. G1：换一种写法（把整列时间换成芝加哥时间再找周五 16 点和周日 17 点，用数组找回补），每一笔必须一样。
5. 时刻核对：夏令时前后，CME 收盘、开盘和议息声明对应的 UTC 时刻。
"""
import datetime as dt
import os
import subprocess
import sys
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = "specs7" if os.path.exists(os.path.join(HERE, "specs7.py")) else "specs"

if len(sys.argv) > 2 and sys.argv[1] == "dump":
    X = __import__(MOD)
    pd.DataFrame({s["id"]: X.run(s)[0] for s in X.SPECS}).to_csv(sys.argv[2])
    sys.exit(0)

X = __import__(MOD)
G = X.G
ok_all = True


def say(name, ok, detail):
    global ok_all
    ok_all &= bool(ok)
    print("%s  %s：%s" % ("通过" if ok else "没通过", name, detail), flush=True)


full = pd.DataFrame({s["id"]: X.run(s)[0] for s in X.SPECS})

# ---------- 1. 未来函数 ----------
for cut in ("2022-06-30", "2025-03-31"):
    tmp = os.path.join(HERE, "_cut.csv")
    subprocess.run([sys.executable, "-W", "ignore", os.path.abspath(__file__), "dump", tmp], check=True, env=dict(os.environ, R7_END=cut))
    z = pd.read_csv(tmp, index_col=0, parse_dates=True)
    os.remove(tmp)
    lim = pd.Timestamp(cut) - pd.Timedelta(days=8)
    d = (full.loc[:lim] - z.loc[:lim]).abs().max()
    say("未来函数（行情截到 %s）" % cut, d.max() < 1e-12 and len(z.loc[:lim]) == len(full.loc[:lim]), "%s 之前 %d 天的日收益，最大差 %s" % (lim.date(), len(full.loc[:lim]), {k: float(v) for k, v in d.items()}))

H = pd.read_csv(os.path.join(G.DATA, "h1_BTCUSDT.csv.gz"), index_col=0, parse_dates=True)
F = pd.read_csv(os.path.join(G.DATA, "funding_BTCUSDT.csv"), index_col=0, parse_dates=True)["rate"]
O = H["open"]
C = G.COST

# ---------- 2. T1 ----------
mine = []
for day in pd.date_range("2020-01-01", H.index[-1].normalize(), freq="D"):
    a, b = day + pd.Timedelta(hours=21), day + pd.Timedelta(hours=23)
    if a in O.index and b in O.index:
        mine.append(O[b] / O[a] - 1.0 - C - C * O[b] / O[a])
per = X.run(X.BY_ID["T1"])[1]
say("T1 每笔净收益重算", len(mine) == len(per) and np.abs(np.array(mine) - per).max() < 1e-12, "%d 笔，最大差 %.1e；一年的成本约 %.0f%%" % (len(per), np.abs(np.array(mine) - per).max(), 100 * 2 * C * 365))

# ---------- 3. F1 ----------
mine = []
for d in X.FOMC:
    y, m, dd = map(int, d.split("-"))
    T = pd.Timestamp(dt.datetime(y, m, dd, 14, tzinfo=ZoneInfo("America/New_York")).astimezone(dt.timezone.utc).replace(tzinfo=None))
    a = T - pd.Timedelta(hours=24)
    if a < pd.Timestamp("2020-01-01") or T not in O.index:
        continue
    f = sum(float(F[t]) * O[t.floor("h")] / O[a] for t in F.index[(F.index > a) & (F.index < T)])
    mine.append(O[T] / O[a] - 1.0 - C - C * O[T] / O[a] - f)
per = X.run(X.BY_ID["F1"])[1]
say("F1 每笔净收益重算", len(mine) == len(per) and np.abs(np.array(mine) - per).max() < 1e-12, "%d 笔，最大差 %.1e" % (len(per), np.abs(np.array(mine) - per).max()))

# ---------- 4. G1 ----------
loc = H.index.tz_localize("UTC").tz_convert("America/Chicago")
wd, hr = np.asarray(loc.dayofweek), np.asarray(loc.hour)
fri = np.nonzero((wd == 4) & (hr == 16))[0]
sun = np.nonzero((wd == 6) & (hr == 17))[0]
hi, lo, op = H["high"].values, H["low"].values, O.values
fund = F.groupby(F.index.floor("h")).sum().reindex(H.index).fillna(0.0).values
mine = []
for n_, kf in enumerate(fri):
    ks = sun[sun > kf]
    if not len(ks) or H.index[ks[0]] < pd.Timestamp("2020-01-01") or ks[0] - kf > 60:
        continue
    ks = ks[0]
    kend = fri[n_ + 1] if n_ + 1 < len(fri) else len(H)
    pf, ps = op[kf], op[ks]
    gap = ps / pf - 1.0
    if abs(gap) < 0.01:
        continue
    side = -1 if gap > 0 else 1
    touch = (lo[ks:kend] <= pf) if side < 0 else (hi[ks:kend] >= pf)
    if touch.any():
        j = ks + int(np.argmax(touch))
        xp, held = pf, np.arange(ks + 1, j + 1)
    else:
        xp = op[kend] if kend < len(H) else H["close"].values[-1]
        held = np.arange(ks + 1, kend)
    f = float((side * fund[held] * op[held] / ps).sum())
    mine.append((str(H.index[ks]), side * (xp / ps - 1.0) - C - C * xp / ps - f))
_, per, info = X.run(X.BY_ID["G1"])
same_t = [m[0] for m in mine] == [x["time"] for x in info]
diff = np.abs(np.array([m[1] for m in mine]) - per).max() if same_t else float("nan")
say("G1 每笔交易重算", same_t and diff < 1e-12, "两种写法各 %d / %d 笔，进场时刻%s，净收益最大差 %.1e" % (len(mine), len(per), "相同" if same_t else "不同", diff))

# ---------- 5. 时刻核对 ----------
chk = [(G.local("2024-03-08", 16, "America/Chicago"), "2024-03-08 22:00"), (G.local("2024-03-10", 17, "America/Chicago"), "2024-03-10 22:00"),
       (G.local("2024-11-01", 16, "America/Chicago"), "2024-11-01 21:00"), (G.local("2024-11-03", 17, "America/Chicago"), "2024-11-03 23:00"),
       (G.local("2024-07-31", 14, "America/New_York"), "2024-07-31 18:00"), (G.local("2024-12-18", 14, "America/New_York"), "2024-12-18 19:00")]
say("夏令时前后的时刻", all(a == pd.Timestamp(b) for a, b in chk), "CME 周五收盘 / 周日开盘和议息声明换算成 UTC，6 个时刻都对")

print("全部通过" if ok_all else "有没通过的项")
sys.exit(0 if ok_all else 1)
