# -*- coding: utf-8 -*-
"""第一百二十三轮：MQL5 代码库全量翻查第 5 批（4 个子助手翻译的 EA）。规则见 登记.md。用法：python r120.py"""
import json, sys, importlib, time
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor
sys.path[:0] = ["out_13", "out_14", "out_15", "out_16"]
from eng import *

SEED = 123
MODS = ["funcs_13", "funcs_14", "funcs_15", "funcs_16"]


def one(ci):
    c = COINS[ci]; D = load(c); rows = []; log = []
    for mn in MODS:
        for f in importlib.import_module(mn).FUNCS:
            t0 = time.time()
            try:
                tr = f(D, c); rows += tr; log.append((f.__name__, len(tr), round(time.time() - t0, 1), ""))
            except Exception as e:
                log.append((f.__name__, 0, 0, repr(e)))
    rn = rand_ctrl(D, rows, np.random.default_rng(SEED + ci), EXCL)
    for r, x in zip(rows, rn): r["rnd"] = x
    return c, rows, log


def main():
    rows = []; logs = {}
    with ProcessPoolExecutor(2) as ex:
        for c, r, lg in ex.map(one, range(len(COINS))):
            rows += r; logs[c] = lg; print(c, len(r), [x for x in lg if x[3]], flush=True)
    json.dump(logs, open("runlog123.json", "w"), ensure_ascii=False, indent=0)
    df = pd.DataFrame(rows); df.to_csv("trades123.csv.gz", index=False, compression="gzip")
    out = {ea: judge(g) for ea, g in df.groupby("ea")}
    json.dump(out, open("results123.json", "w"), ensure_ascii=False, indent=1)
    for k, v in out.items():
        print(k, v["n"], v["net_pct"], v["t"], v["vs_rand_pct"], v["t_vs_rand"], v["net_2020_22"], v["net_2023_26"], v["verdict"])


if __name__ == "__main__":
    main()
