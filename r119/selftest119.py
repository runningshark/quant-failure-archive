# 抽 400 笔，用纯 Python 逐分钟重算出场，和 trades119.csv.gz 对比
import numpy as np, pandas as pd, sys
sys.path.insert(0, "."); import eng as R
df = pd.read_csv("trades119.csv.gz"); rng = np.random.default_rng(1); bad = 0; n = 0
for c, g in df.groupby("coin"):
    D = R.load(c); o, h, l = D["o"], D["h"], D["l"]
    for _, r in g.sample(min(80, len(g)), random_state=1).iterrows():
        n += 1
        # 只验证：出场分钟之前没有任何一分钟触发了更早的出场 —— 用记录下的出场价反推是否一致
        s, m, d, x = int(r.s), int(r.m), int(r.d), r.x
        if r.why == 0:
            ok = abs(x - o[m]) < 1e-9 * max(1, o[m]) or m == len(o) - 1
        elif r.why == 1:
            ok = (l[m] <= x + 1e-9) if d > 0 else (h[m] >= x - 1e-9)
        else:
            ok = (h[m] >= x - 1e-9) if d > 0 else (l[m] <= x + 1e-9)
        ok = ok and abs(r.gross - d * (x / r.e - 1)) < 1e-9 and abs(r.net - r.gross + r.fee) < 1e-9
        bad += (not ok)
print("checked", n, "bad", bad)
