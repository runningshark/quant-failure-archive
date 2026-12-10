# 自检：随机抽 300 笔，用逐分钟循环另算出场，和 trades117.csv 比
import numpy as np, pandas as pd, r117 as R
df = pd.read_csv("trades117.csv"); rng = np.random.default_rng(7); bad = 0; n = 0; cache = {}
for _, r in df.sample(300, random_state=7).iterrows():
    s = r.coin + "USDT"; D = cache.setdefault(s, R.load(s)); t = D["t"]; i = int(np.searchsorted(t, r.ent_ms)); d = int(r.dir)
    end = int(np.searchsorted(t, r.ent_ms + R.MAX_HOLD * R.H)); px = None; j = i
    lim = r.test == "B"
    while j < end:
        lo, hi = D["l"][j], D["h"][j]
        slh = lo <= r.sl if d == 1 else hi >= r.sl; tph = hi >= r.tp if d == 1 else lo <= r.tp
        if slh: px = r.sl; break
        if tph and not (lim and j == i): px = r.tp; break
        j += 1
    if px is None: px = D["c"][end - 1]
    n += 1; bad += abs(px - r.exit) > 1e-9 * max(1, abs(px))
print("抽查", n, "笔，出场价不一致", bad)
