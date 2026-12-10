# -*- coding: utf-8 -*-
"""
ETH 择时策略 —— 可运行、可复现版本
========================================
诚实说明：
  1) 用“趋势 + 动量”合成连续的 Edge 得分 (score)，再通过带滞回(Hysteresis)的
     离散状态机 {空仓 / 多头 / 空头} 做择时。这个状态机是“状态价值评估”的工程化
     落地，而非真正的神经网络 Q-Learning（后者的“自发涌现”属于营销话术，无法在本机复现）。
  2) 风控：ATR 硬止损 + Chandelier 动态追踪止盈（多空双向对称）。
  3) 参数在训练区间粗粒度网格寻优，并在样本外区间独立验证，避免过拟合误判。

产出：
  data/         行情缓存
  results/      净值图、回撤图、report.md
"""
# 本文件从 Autotrade 项目原样抽出（2026-10-31 版本），只删掉了 autotrade 的
# bootstrap 段落（它会把工作目录切到项目根），其余代码逐字未改。
# 数据已随仓库提供，默认离线可跑；缓存缺失时才会去 Binance 拉。
import os
import sys
import time
from itertools import product

import numpy as np
import pandas as pd
import requests

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE_URL = "https://api.binance.com"
DATA_DIR = "data"
RESULTS_DIR = "results"
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(RESULTS_DIR, exist_ok=True)

COST_PER_SIDE = 0.0010   # 单边成本（手续费 + 滑点），约 10 bps，相对保守
EXPOSURE = 1.0           # 按比例跟单：每次动用 100% 资金，多空 1x 对称，无杠杆

INTERVAL_MS = {
    "1m": 60_000, "5m": 300_000, "15m": 900_000, "30m": 1_800_000,
    "1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000,
}

# 参数网格（不同周期用不同尺度：日内用更长周期捕捉多日趋势，避免过度交易）
GRID_1H = dict(fast=(24, 48), slow=(120, 240), mom=(72, 168),
               enter=(0.5, 0.7), stop_atr=(2.5, 3.5), trail_atr=(4.0, 5.5))
GRID_1D = dict(fast=(8, 12, 20), slow=(40, 60, 90), mom=(12, 24, 48),
               enter=(0.4, 0.6), stop_atr=(2.0, 3.0), trail_atr=(3.0, 4.0))
DEFAULT_PARAMS = dict(fast=48, slow=240, mom=168, enter=0.6, stop_atr=3.0, trail_atr=5.0)


# ---------------------------------------------------------------------------
# 数据获取与缓存
# ---------------------------------------------------------------------------
def fetch_klines(symbol="ETHUSDT", interval="1h", start_ms=None, end_ms=None):
    url = f"{BASE_URL}/api/v3/klines"
    step_ms = INTERVAL_MS[interval]
    rows = []
    cursor = start_ms
    while True:
        params = dict(symbol=symbol, interval=interval, limit=1000)
        if cursor:
            params["startTime"] = cursor
        if end_ms:
            params["endTime"] = end_ms
        data = None
        for attempt in range(4):
            try:
                r = requests.get(url, params=params, timeout=20)
                r.raise_for_status()
                data = r.json()
                break
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(1.5)
        if not data:
            break
        rows.extend(data)
        if len(data) < 1000:
            break
        last_open = data[-1][0]
        if end_ms and last_open >= end_ms:
            break
        cursor = last_open + step_ms
        time.sleep(0.05)

    df = pd.DataFrame(
        rows,
        columns=["ts", "open", "high", "low", "close", "volume",
                 "close_ts", "qav", "trades", "tbb", "tbq", "ignore"],
    )
    df = df[["ts", "open", "high", "low", "close", "volume"]].astype(float)
    df["ts"] = pd.to_datetime(df["ts"], unit="ms")   # naive UTC
    df = df.drop_duplicates(subset="ts").sort_values("ts").reset_index(drop=True)
    return df


def load_data(interval, start_date, end_date=None):
    cache = os.path.join(DATA_DIR, f"ETHUSDT_{interval}.csv")
    start_ms = int(pd.Timestamp(start_date, tz="UTC").timestamp() * 1000)
    end_ms = int(pd.Timestamp(end_date, tz="UTC").timestamp() * 1000) if end_date else None
    start_ts = pd.Timestamp(start_date)

    if os.path.exists(cache):
        df = pd.read_csv(cache, parse_dates=["ts"])
        if not df.empty:
            df = df[df["ts"] >= start_ts].reset_index(drop=True)
            if end_ms is None:
                return df
            last_ms = int(df["ts"].iloc[-1].timestamp() * 1000)
            if last_ms >= end_ms - INTERVAL_MS[interval]:
                return df

    df = fetch_klines("ETHUSDT", interval, start_ms, end_ms)
    if not df.empty:
        df.to_csv(cache, index=False)
    return df


# ---------------------------------------------------------------------------
# 特征与信号
# ---------------------------------------------------------------------------
def compute_features(df, fast, slow, mom):
    close = df["close"]
    high = df["high"]
    low = df["low"]

    tr = pd.concat(
        [high - low, (high - close.shift()).abs(), (low - close.shift()).abs()],
        axis=1,
    ).max(axis=1)
    atr = tr.rolling(14).mean()

    ema_fast = close.ewm(span=fast, adjust=False).mean()
    ema_slow = close.ewm(span=slow, adjust=False).mean()
    roc = close.pct_change(mom)

    trend = (ema_fast - ema_slow) / atr          # 趋势强度（ATR 归一化）
    mom_z = roc / (atr / close)                  # 动量（ATR 归一化）
    score = 0.6 * np.tanh(trend) + 0.4 * np.tanh(mom_z)
    return score, atr


# ---------------------------------------------------------------------------
# 回测引擎
# ---------------------------------------------------------------------------
def backtest(df, p, cost=COST_PER_SIDE, exposure=EXPOSURE, target_atr=None,
             start_at=None, close_final=True):
    close = df["close"].to_numpy(float)
    high = df["high"].to_numpy(float)
    low = df["low"].to_numpy(float)
    open_ = df["open"].to_numpy(float)
    ts = df["ts"].to_numpy()

    score_s, atr_s = compute_features(df, p["fast"], p["slow"], p["mom"])
    score = score_s.to_numpy(float)
    atr = atr_s.to_numpy(float)

    enter = p["enter"]
    exit_hyst = 0.30 * enter
    rev = 1.60 * enter
    stop_atr = p["stop_atr"]
    trail_atr = p["trail_atr"]

    start = 0
    for i in range(len(score)):
        if not (np.isnan(score[i]) or np.isnan(atr[i])):
            start = i
            break

    n = len(close)
    start_at64 = np.datetime64(start_at) if start_at else None
    equity = 1.0
    eq_curve = np.empty(n)
    eq_curve[:start] = np.nan

    state = 0
    entry_price = 0.0
    entry_idx = 0
    entry_atr = 0.0
    hard_stop = 0.0
    trail_stop = 0.0
    trades = []

    for i in range(start, n):
        atr_prev = atr[i - 1] if i > start else atr[i]

        # 1) 持仓时先判断止损 / 追踪止盈（用当根高/低，ATR 用上一根已收盘值）
        if state == 1:
            trail_stop = max(trail_stop, high[i] - trail_atr * atr_prev)
            stop = max(hard_stop, trail_stop)
            if low[i] <= stop:
                exit_price = open_[i] if open_[i] < stop else stop
                ret = exit_price / entry_price - 1.0
                equity *= (1.0 + exposure * ret) * (1.0 - cost)
                trades.append(dict(dir="long", entry=entry_price, exit=exit_price,
                                   entry_t=ts[entry_idx], exit_t=ts[i],
                                   ret=ret, bars=i - entry_idx, reason="stop"))
                state = 0
        elif state == -1:
            trail_stop = min(trail_stop, low[i] + trail_atr * atr_prev)
            stop = min(hard_stop, trail_stop)
            if high[i] >= stop:
                exit_price = open_[i] if open_[i] > stop else stop
                ret = entry_price / exit_price - 1.0
                equity *= (1.0 + exposure * ret) * (1.0 - cost)
                trades.append(dict(dir="short", entry=entry_price, exit=exit_price,
                                   entry_t=ts[entry_idx], exit_t=ts[i],
                                   ret=ret, bars=i - entry_idx, reason="stop"))
                state = 0

        # 1b) 固定止盈目标（可选，target_atr 非 None 时启用）
        if target_atr is not None and state != 0:
            if state == 1:
                tgt = entry_price + target_atr * entry_atr
                if high[i] >= tgt:
                    exit_price = open_[i] if open_[i] > tgt else tgt
                    ret = exit_price / entry_price - 1.0
                    equity *= (1.0 + exposure * ret) * (1.0 - cost)
                    trades.append(dict(dir="long", entry=entry_price, exit=exit_price,
                                       entry_t=ts[entry_idx], exit_t=ts[i],
                                       ret=ret, bars=i - entry_idx, reason="target"))
                    state = 0
            elif state == -1:
                tgt = entry_price - target_atr * entry_atr
                if low[i] <= tgt:
                    exit_price = open_[i] if open_[i] < tgt else tgt
                    ret = entry_price / exit_price - 1.0
                    equity *= (1.0 + exposure * ret) * (1.0 - cost)
                    trades.append(dict(dir="short", entry=entry_price, exit=exit_price,
                                       entry_t=ts[entry_idx], exit_t=ts[i],
                                       ret=ret, bars=i - entry_idx, reason="target"))
                    state = 0

        # 2) 依据当根收盘信号开 / 平 / 反手
        s = score[i]
        if state == 0 and (start_at64 is None or ts[i] >= start_at64):
            if s > enter:
                equity *= (1.0 - cost)
                entry_price = close[i]; entry_idx = i; entry_atr = atr[i]; state = 1
                hard_stop = close[i] - stop_atr * atr[i]
                trail_stop = close[i] - trail_atr * atr[i]
            elif s < -enter:
                equity *= (1.0 - cost)
                entry_price = close[i]; entry_idx = i; entry_atr = atr[i]; state = -1
                hard_stop = close[i] + stop_atr * atr[i]
                trail_stop = close[i] + trail_atr * atr[i]
        elif state == 1:
            if s < -rev:
                ret = close[i] / entry_price - 1.0
                equity *= (1.0 + exposure * ret) * (1.0 - cost)
                trades.append(dict(dir="long", entry=entry_price, exit=close[i],
                                   entry_t=ts[entry_idx], exit_t=ts[i],
                                   ret=ret, bars=i - entry_idx, reason="reverse"))
                equity *= (1.0 - cost)
                entry_price = close[i]; entry_idx = i; entry_atr = atr[i]; state = -1
                hard_stop = close[i] + stop_atr * atr[i]
                trail_stop = close[i] + trail_atr * atr[i]
            elif s < exit_hyst:
                ret = close[i] / entry_price - 1.0
                equity *= (1.0 + exposure * ret) * (1.0 - cost)
                trades.append(dict(dir="long", entry=entry_price, exit=close[i],
                                   entry_t=ts[entry_idx], exit_t=ts[i],
                                   ret=ret, bars=i - entry_idx, reason="signal"))
                state = 0
        elif state == -1:
            if s > rev:
                ret = entry_price / close[i] - 1.0
                equity *= (1.0 + exposure * ret) * (1.0 - cost)
                trades.append(dict(dir="short", entry=entry_price, exit=close[i],
                                   entry_t=ts[entry_idx], exit_t=ts[i],
                                   ret=ret, bars=i - entry_idx, reason="reverse"))
                equity *= (1.0 - cost)
                entry_price = close[i]; entry_idx = i; entry_atr = atr[i]; state = 1
                hard_stop = close[i] - stop_atr * atr[i]
                trail_stop = close[i] - trail_atr * atr[i]
            elif s > -exit_hyst:
                ret = entry_price / close[i] - 1.0
                equity *= (1.0 + exposure * ret) * (1.0 - cost)
                trades.append(dict(dir="short", entry=entry_price, exit=close[i],
                                   entry_t=ts[entry_idx], exit_t=ts[i],
                                   ret=ret, bars=i - entry_idx, reason="signal"))
                state = 0

        eq_curve[i] = equity

    if state != 0:  # 收盘时仍在场，按收盘价标记市值（close_final=False 时不记虚拟平仓）
        ret = (close[-1] / entry_price - 1.0) if state == 1 else (entry_price / close[-1] - 1.0)
        equity *= (1.0 + exposure * ret) * (1.0 - cost)
        if close_final:
            trades.append(dict(dir="long" if state == 1 else "short",
                               entry=entry_price, exit=close[-1],
                               entry_t=ts[entry_idx], exit_t=ts[-1],
                               ret=ret, bars=n - 1 - entry_idx, reason="close"))
        eq_curve[-1] = equity

    eq = pd.Series(eq_curve[start:], index=df["ts"].iloc[start:].to_numpy())
    return eq, trades


# ---------------------------------------------------------------------------
# 当前持仓回放（实盘/纸面信号用，不做虚拟平仓）
# ---------------------------------------------------------------------------
def replay_state(df, p, start_at=None):
    """回放状态机，返回当前持仓状态与止损/追踪位。start_at 给定时只从该日起开仓。"""
    close = df["close"].to_numpy(float)
    high = df["high"].to_numpy(float)
    low = df["low"].to_numpy(float)
    ts = df["ts"].to_numpy()
    score_s, atr_s = compute_features(df, p["fast"], p["slow"], p["mom"])
    score = score_s.to_numpy(float)
    atr = atr_s.to_numpy(float)

    enter = p["enter"]; exit_hyst = 0.30 * enter; rev = 1.60 * enter
    start = 0
    for i in range(len(score)):
        if not (np.isnan(score[i]) or np.isnan(atr[i])):
            start = i
            break

    n = len(close)
    start_at64 = np.datetime64(start_at) if start_at else None
    state = 0
    entry_price = entry_atr = 0.0
    hard_stop = trail_stop = 0.0
    entry_ts = None

    for i in range(start, n):
        atr_prev = atr[i - 1] if i > start else atr[i]
        if state == 1:
            trail_stop = max(trail_stop, high[i] - p["trail_atr"] * atr_prev)
            if low[i] <= max(hard_stop, trail_stop):
                state = 0
        elif state == -1:
            trail_stop = min(trail_stop, low[i] + p["trail_atr"] * atr_prev)
            if high[i] >= min(hard_stop, trail_stop):
                state = 0

        s = score[i]
        if state == 0 and (start_at64 is None or ts[i] >= start_at64):
            if s > enter:
                entry_price, entry_atr, entry_ts = close[i], atr[i], ts[i]
                state = 1
                hard_stop = close[i] - p["stop_atr"] * atr[i]
                trail_stop = close[i] - p["trail_atr"] * atr[i]
            elif s < -enter:
                entry_price, entry_atr, entry_ts = close[i], atr[i], ts[i]
                state = -1
                hard_stop = close[i] + p["stop_atr"] * atr[i]
                trail_stop = close[i] + p["trail_atr"] * atr[i]
        elif state == 1:
            if s < -rev:
                entry_price, entry_atr, entry_ts = close[i], atr[i], ts[i]
                state = -1
                hard_stop = close[i] + p["stop_atr"] * atr[i]
                trail_stop = close[i] + p["trail_atr"] * atr[i]
            elif s < exit_hyst:
                state = 0
        elif state == -1:
            if s > rev:
                entry_price, entry_atr, entry_ts = close[i], atr[i], ts[i]
                state = 1
                hard_stop = close[i] - p["stop_atr"] * atr[i]
                trail_stop = close[i] - p["trail_atr"] * atr[i]
            elif s > -exit_hyst:
                state = 0

    return dict(
        state=state, entry_price=entry_price, entry_ts=entry_ts,
        hard_stop=hard_stop, trail_stop=trail_stop,
        last_close=close[-1], last_atr=atr[-1], last_score=score[-1], last_ts=ts[-1],
    )


# ---------------------------------------------------------------------------
# 绩效指标
# ---------------------------------------------------------------------------
def compute_metrics(eq, ppy):
    eq = eq.dropna()
    if len(eq) < 2:
        return dict(total_return=0.0, cagr=0.0, sharpe=0.0, max_dd=0.0, calmar=0.0, n=len(eq))
    rets = eq.pct_change().dropna()
    total_return = eq.iloc[-1] / eq.iloc[0] - 1.0
    years = len(eq) / ppy
    cagr = (eq.iloc[-1] / eq.iloc[0]) ** (1.0 / years) - 1.0 if years > 0 and eq.iloc[0] > 0 else 0.0
    mu = rets.mean()
    sd = rets.std()
    sharpe = (mu / sd * np.sqrt(ppy)) if sd > 0 else 0.0
    dd = eq / eq.cummax() - 1.0
    max_dd = dd.min()
    calmar = (cagr / abs(max_dd)) if max_dd < 0 else 0.0
    return dict(total_return=total_return, cagr=cagr, sharpe=sharpe,
                max_dd=max_dd, calmar=calmar, n=len(eq), years=years)


def trade_stats(trades):
    if not trades:
        return dict(n=0, win_rate=0.0, profit_factor=0.0, avg_ret=0.0, long_n=0, short_n=0)
    rets = np.array([t["ret"] for t in trades])
    wins = rets[rets > 0]
    losses = rets[rets <= 0]
    gross_win = wins.sum()
    gross_loss = abs(losses.sum())
    profit_factor = (gross_win / gross_loss) if gross_loss > 0 else float("inf")
    return dict(
        n=len(trades),
        win_rate=len(wins) / len(trades),
        profit_factor=profit_factor,
        avg_ret=rets.mean(),
        long_n=sum(1 for t in trades if t["dir"] == "long"),
        short_n=sum(1 for t in trades if t["dir"] == "short"),
    )


# ---------------------------------------------------------------------------
# 图表
# ---------------------------------------------------------------------------
def plot_results(eq, df, tag, metrics, trades):
    close_s = df.set_index("ts")["close"]
    bh = close_s / close_s.iloc[0]
    bh = bh[eq.index]

    fig, axes = plt.subplots(2, 1, figsize=(11, 7), sharex=True,
                             gridspec_kw={"height_ratios": [3, 1]})
    axes[0].plot(eq.index, eq.values, label="Strategy (long/short)", color="#0b7a3b", lw=1.4)
    axes[0].plot(eq.index, bh.values, label="Buy & Hold", color="#999999", lw=1.0, alpha=0.85)
    axes[0].set_title(f"ETH Timing Strategy — {tag}  |  ret={metrics['total_return']*100:+.0f}%  "
                      f"Sharpe={metrics['sharpe']:.2f}  Calmar={metrics['calmar']:.2f}", fontsize=11)
    axes[0].legend(loc="upper left")
    axes[0].set_ylabel("Net asset value (start = 1.0)")
    axes[0].grid(alpha=0.3)

    dd = eq / eq.cummax() - 1.0
    axes[1].fill_between(eq.index, dd.values, 0, color="#c0392b", alpha=0.5)
    axes[1].set_ylabel("Drawdown")
    axes[1].grid(alpha=0.3)

    fig.tight_layout()
    path = os.path.join(RESULTS_DIR, f"equity_{tag}.png")
    fig.savefig(path, dpi=110)
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# 网格寻优
# ---------------------------------------------------------------------------
def grid_search(df, train_end, ppy, grid_spec):
    train = df[df["ts"] <= pd.Timestamp(train_end)]
    keys = list(grid_spec.keys())
    grid = []
    for combo in product(*grid_spec.values()):
        p = dict(zip(keys, combo))
        eq, _ = backtest(train, p)
        m = compute_metrics(eq, ppy)
        m["params"] = p
        grid.append(m)
    valid = [g for g in grid if g["total_return"] > 0 and g["sharpe"] > 0]
    valid.sort(key=lambda g: g["calmar"], reverse=True)
    return valid


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def run_timeframe(interval, start_date, end_date, train_end, ppy, grid_spec):
    print(f"\n{'='*72}\n[{interval}] 加载行情 {start_date} -> {end_date}")
    df = load_data(interval, start_date, end_date)
    print(f"    bars={len(df)}, range={df['ts'].iloc[0]} -> {df['ts'].iloc[-1]}")

    print(f"[{interval}] 网格寻优 (训练区间 <= {train_end}) ...")
    t0 = time.time()
    ranked = grid_search(df, train_end, ppy, grid_spec)
    print(f"    寻优耗时 {time.time()-t0:.1f}s, 有效参数 {len(ranked)} 组")

    best = ranked[0]["params"] if ranked else DEFAULT_PARAMS
    print(f"[{interval}] 最佳参数: {best}")
    print(f"[{interval}] 训练区间 Top5 (按卡玛):")
    for g in ranked[:5]:
        p = g["params"]
        print(f"    calmar={g['calmar']:.2f}  sharpe={g['sharpe']:.2f}  "
              f"ret={g['total_return']*100:+.0f}%  dd={g['max_dd']*100:.1f}%  |  "
              f"{p['fast']}/{p['slow']}/{p['mom']} enter={p['enter']} "
              f"stop={p['stop_atr']} trail={p['trail_atr']}")

    eq_full, trades_full = backtest(df, best)
    m_full = compute_metrics(eq_full, ppy)
    ts_full = trade_stats(trades_full)

    # 样本外（测试区间）
    test_mask = eq_full.index > pd.Timestamp(train_end)
    eq_test = eq_full[test_mask]
    m_test = None
    if len(eq_test) > 50:
        eq_test = eq_test / eq_test.iloc[0]
        m_test = compute_metrics(eq_test, ppy)

    # 买入持有基准
    close_s = df.set_index("ts")["close"]
    bh = close_s / close_s.iloc[0]
    bh = bh[eq_full.index]
    m_bh = compute_metrics(bh, ppy)

    plot_results(eq_full, df, interval, m_full, trades_full)
    return dict(interval=interval, best=best, m_full=m_full, ts_full=ts_full,
                m_test=m_test, m_bh=m_bh, eq_full=eq_full, trades=trades_full, df=df)


def fmt_pct(x):
    return f"{x*100:+.1f}%"


if __name__ == "__main__":
    END = "2026-10-31"

    results = {}
    results["1h"] = run_timeframe("1h", "2024-01-01", END, "2025-12-31", 24 * 365, GRID_1H)
    results["1d"] = run_timeframe("1d", "2019-01-01", END, "2024-12-31", 365, GRID_1D)

    lines = ["# ETH 择时策略回测报告\n",
             f"*生成时间: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')}*\n",
             "## 说明\n",
             "- 标的：ETHUSDT（Binance 现货价）",
             f"- 单边成本(手续费+滑点)假设：{COST_PER_SIDE*100:.1f}%（约 10 bps/边）",
             f"- 仓位：按比例跟单，每次 {int(EXPOSURE*100)}% 资金，多空 1x 对称，无杠杆",
             "- 信号：趋势 + 动量 合成 Edge 得分 → 带滞回的离散状态机(空仓/多/空)",
             "- 风控：ATR 硬止损 + Chandelier 动态追踪止盈\n"]

    for k in ("1h", "1d"):
        r = results[k]
        m = r["m_full"]; ts = r["ts_full"]
        lines.append(f"## {k} 回测（参数寻优后，全区间）\n")
        lines.append(f"- 最佳参数: `{r['best']}`")
        lines.append(f"- 绝对收益率: **{fmt_pct(m['total_return'])}**")
        lines.append(f"- 年化(CAGR): {fmt_pct(m['cagr'])}")
        lines.append(f"- 夏普比率: {m['sharpe']:.2f}")
        lines.append(f"- 卡玛比率: {m['calmar']:.2f}")
        lines.append(f"- 最大回撤: {fmt_pct(m['max_dd'])}")
        lines.append(f"- 交易次数: {ts['n']}（多 {ts['long_n']} / 空 {ts['short_n']}）")
        lines.append(f"- 胜率: {ts['win_rate']*100:.1f}%")
        lines.append(f"- 盈亏比(Profit Factor): {ts['profit_factor']:.2f}")
        mb = r["m_bh"]
        lines.append(f"- 买入持有基准: 收益 {fmt_pct(mb['total_return'])}, "
                     f"回撤 {fmt_pct(mb['max_dd'])}, 卡玛 {mb['calmar']:.2f}")
        if r["m_test"] is not None:
            mt = r["m_test"]
            lines.append(f"- 样本外(测试区间): 收益 {fmt_pct(mt['total_return'])}, "
                         f"夏普 {mt['sharpe']:.2f}, 卡玛 {mt['calmar']:.2f}, "
                         f"回撤 {fmt_pct(mt['max_dd'])}")
        lines.append("")

    report = "\n".join(lines)
    with open(os.path.join(RESULTS_DIR, "report.md"), "w", encoding="utf-8") as f:
        f.write(report)

    print("\n\n" + report)
    print("净值图已保存到 results/ 目录。")
