# -*- coding: utf-8 -*-
"""写登记之前做过的唯一一件事：数每个候选的信号个数和止损距离（用信号下一根的开盘价），不算任何收益。
用法：  py tools/count_signals.py      归档时的输出在 results/信号个数_登记前.txt"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np        # noqa: E402
import pa_engine as G     # noqa: E402
import signals as Z       # noqa: E402
SER = G.load()
for kind, kw in [('double', {}), ('hs', {}), ('tri', {}), ('chan1', {}), ('chan2', {}), ('chan3', {})]:
    t0 = time.time()
    n = nl = ns = ok = inu = 0
    sd = []
    for S in SER:
        sig, stop, tgt = Z.SIG[kind](S, **kw)
        idx = np.flatnonzero(sig)
        for t in idx:
            if t + 1 >= S.n: continue
            n += 1
            d = int(sig[t]); nl += d > 0; ns += d < 0
            A = S.atr[t]; P = S.o[t + 1]
            D = d * (P - stop[t])
            x = max(D, 0.5 * A) / A
            sd.append(x)
            ok += x <= 3.0
            inu += bool(S.inu[t + 1])
    sd = np.array(sd)
    print('%-6s 信号 %6d（多 %d 空 %d），在币池里 %d，止损 ≤3 ATR 的 %.0f%%，止损中位数 %.2f ATR，用时 %.0f 秒' % (kind, n, nl, ns, inu, 100 * ok / max(n, 1), np.median(sd) if len(sd) else np.nan, time.time() - t0))
