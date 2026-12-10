# -*- coding: utf-8 -*-
"""
第六十八轮：把用户给的 “Multi-Factor Scalping System v2.3” 的信号逻辑逐行搬过来，用历史逐笔成交和盘口按时间回放。
对应关系（原程序 → 这里）：VPINCalculator、OFICalculator、CVDCalculator、RSICalculator、TrendFilter、OrderBook、SetupGenerator.check，
以及每 30 秒一次的状态输出（它会调用 detect_divergence 和 get_trend，这两个函数会改内部状态，所以也要照做）。
和原程序不同、只能这样做的地方：
  1. 原程序用电脑时钟（time.time()）算冷却和 CVD 的每秒快照，这里用成交的时间戳。
  2. 原程序订阅 50 档盘口，把每条推送（快照或增量）里的前 10 档直接当成盘口（增量推送时这其实是错的）；这里用 200 档的历史推送把盘口完整重建，再取前 10 档（按作者的本意）。
  3. 原程序按“每条 WebSocket 消息”做一次状态输出，这里按每笔成交。
  4. 资金费在原程序里只显示、不参与判断，这里不用。
"""
import numpy as np
from numba import njit

VPIN_THRESHOLD, VPIN_STRONG, OFI_THRESHOLD, OFI_STRONG = 0.52, 0.65, 0.25, 0.40
RSI_OS, RSI_OB = 30.0, 70.0
COOLDOWN, SAME_DIR, STATUS = 180.0, 300.0, 30.0
SETUP = {1: "CVD 背离", 2: "Recovery", 3: "Momentum", 4: "Reversal"}


@njit(cache=True)
def _rsi(c, n):
    if n < 2:
        return 50.0
    g = 0.0; l = 0.0
    for i in range(1, n):
        d = c[i] - c[i - 1]
        if d > 0: g += d
        else: l += -d
    ag = g / (n - 1); al = l / (n - 1)
    if al == 0:
        return 100.0 if ag > 0 else 50.0
    return 100.0 - 100.0 / (1.0 + ag / al)


@njit(cache=True)
def run(tt, tp, tq, ts, ot, obid, oask, obv, oav):
    """返回信号：(成交序号, 方向, 类型, 分数)。tt 毫秒，tp 价格，tq 数量，ts +1 买 / −1 卖；ot… 盘口重建后的每条推送。"""
    N = len(tt); M = len(ot)
    out_i = np.empty(N // 50 + 1000, np.int64); out_d = np.empty_like(out_i); out_k = np.empty_like(out_i); out_s = np.empty_like(out_i); ns = 0
    # VPIN
    nsamp = 0; ssum = 0.0; bucket = 0.0; cal = False; bv_ = 0.0; sv_ = 0.0; tv_ = 0.0
    bk = np.zeros(50); nbk = 0; bkp = 0
    # OFI
    vals = np.zeros(1000); vring = np.zeros(1000); nv = 0; vp = 0; thr = 0.0
    wt = np.empty(N, np.int64); wq = np.empty(N); wb = np.empty(N, np.bool_); wl = np.empty(N, np.bool_); wh = 0; wtl = 0
    sbuy = 0.0; ssell = 0.0; lbuy = 0; lsell = 0
    # CVD
    delta = 0.0; hT = np.zeros(300); hD = np.zeros(300); hP = np.zeros(300); nh = 0; hp = 0; last_snap = 0.0; div_cnt = 0; last_div = 0
    # RSI
    c1 = np.zeros(19); n1 = 0; c5 = np.zeros(19); n5 = 0; cur1c = 0.0; cur1s = 0; cur5c = 0.0; cur5s = 0; r1 = 50.0; r5 = 50.0
    tmp = np.zeros(19)
    # 趋势
    pr = np.zeros(100); npr = 0; ppr = 0; ef = 0.0; es = 0.0; tready = False; votes = np.zeros(10, np.int64); nvo = 0; pvo = 0
    # 盘口
    bid = 0.0; ask = 0.0; imb = 0.0; j = 0
    # 生成器
    last_time = 0.0; last_dir = 0; ready = False; last_status = 0.0

    for i in range(N):
        t = tt[i]; p = tp[i]; q = tq[i]; side = ts[i]; now = t / 1000.0
        while j < M and ot[j] <= t:                               # 同一毫秒先处理盘口
            tot = obv[j] + oav[j]; raw = (obv[j] - oav[j]) / tot if tot > 0 else 0.0
            imb = raw * 0.2 + imb * 0.8; bid = obid[j]; ask = oask[j]; j += 1
        # ---- VPIN.add_trade
        if nsamp < 2000:
            nsamp += 1; ssum += q
        if (not cal) and nsamp >= 500:
            bucket = ssum / nsamp * 100.0; cal = True
        if cal:
            if side > 0: bv_ += q
            else: sv_ += q
            tv_ += q
            while tv_ >= bucket:
                if bv_ + sv_ > 0:
                    bk[bkp] = abs(bv_ - sv_) / (bv_ + sv_); bkp = (bkp + 1) % 50
                    if nbk < 50: nbk += 1
                ex = tv_ - bucket
                if tv_ > 0:
                    br = bv_ / tv_; bv_ = ex * br; sv_ = ex * (1 - br)
                else:
                    bv_ = 0.0; sv_ = 0.0
                tv_ = ex
        # ---- OFI.add_trade（最近 1000 笔成交额的 95% 分位当大单门槛，包括这一笔）
        val = p * q
        if nv == 1000:                                            # 去掉最老的
            old = vring[vp]; k = np.searchsorted(vals[:nv], old)
            vals[k:nv - 1] = vals[k + 1:nv].copy(); nv -= 1
        vring[vp] = val; vp = (vp + 1) % 1000
        k = np.searchsorted(vals[:nv], val); vals[k + 1:nv + 1] = vals[k:nv].copy(); vals[k] = val; nv += 1
        if nv >= 200:
            thr = max(vals[int(nv * 0.95)], 10.0)
        isl = (val >= thr) if thr > 0 else False
        wt[wtl] = t; wq[wtl] = q; wb[wtl] = side > 0; wl[wtl] = isl; wtl += 1
        if side > 0:
            sbuy += q
            if isl: lbuy += 1
        else:
            ssell += q
            if isl: lsell += 1
        cut = t - 120000
        while wh < wtl and wt[wh] < cut:
            if wb[wh]:
                sbuy -= wq[wh]
                if wl[wh]: lbuy -= 1
            else:
                ssell -= wq[wh]
                if wl[wh]: lsell -= 1
            wh += 1
        # ---- CVD.add_trade
        delta += q if side > 0 else -q
        if now - last_snap >= 1.0:
            hT[hp] = now; hD[hp] = delta; hP[hp] = p; hp = (hp + 1) % 300
            if nh < 300: nh += 1
            last_snap = now
        # ---- RSI.update
        sec = t // 1000; m1 = (sec // 60) * 60
        if cur1s != m1:
            if cur1s > 0 and cur1c > 0:
                if n1 < 19: c1[n1] = cur1c; n1 += 1
                else:
                    c1[:18] = c1[1:].copy(); c1[18] = cur1c
                r1 = _rsi(c1, n1)
            cur1c = p; cur1s = m1
        else:
            cur1c = p
        m5 = (sec // 300) * 300
        if cur5s != m5:
            if cur5s > 0 and cur5c > 0:
                if n5 < 19: c5[n5] = cur5c; n5 += 1
                else:
                    c5[:18] = c5[1:].copy(); c5[18] = cur5c
                r5 = _rsi(c5, n5)
            cur5c = p; cur5s = m5
        else:
            cur5c = p
        if n5 < 2 and n1 >= 5:
            kk = min(10, n1); tmp[:kk] = c1[n1 - kk:n1]; r5 = _rsi(tmp, kk)
        # ---- Trend.update
        pr[ppr] = p; ppr = (ppr + 1) % 100
        if npr < 100: npr += 1
        if npr >= 30:
            if not tready:
                s10 = 0.0; s30 = 0.0
                for z in range(30):
                    v_ = pr[(ppr - 1 - z) % 100]; s30 += v_
                    if z < 10: s10 += v_
                ef = s10 / 10; es = s30 / 30; tready = True
            else:
                ef = p * 0.18 + ef * 0.82; es = p * 0.06 + es * 0.94
        # ---- 是否准备好（原程序：准备好的那一笔不做判断）
        do_check = False
        if not ready:
            if cal and nbk >= 20 and n1 >= 5:
                ready = True
        else:
            do_check = True
        for phase in range(2):
            # phase 0：SetupGenerator.check；phase 1：状态输出（每 30 秒）
            if phase == 0:
                if not do_check or now - last_time < COOLDOWN:
                    continue
            else:
                if not (ready and now - last_status >= STATUS):
                    continue
                last_status = now
            # 共同部分：detect_divergence（会改状态）和 get_trend（会改状态）
            div = 0
            if nh >= 90:
                n = nh; t1 = n // 3; t2 = 2 * n // 3
                p1 = 0.0; p3 = 0.0; d1 = 0.0; d3 = 0.0
                for z in range(n):
                    idx = (hp - nh + z) % 300
                    if z < t1: p1 += hP[idx]; d1 += hD[idx]
                    if z >= t2: p3 += hP[idx]; d3 += hD[idx]
                p1 /= t1; p3 /= (n - t2); d1 /= t1; d3 /= (n - t2)
                pc = (p3 - p1) / p1 if p1 > 0 else 0.0
                dc = (d3 - d1) / abs(d1) if abs(d1) > 1 else 0.0
                det = 0
                if pc < -0.005 and dc > 0.15: det = 1
                elif pc > 0.005 and dc < -0.15: det = -1
                if det == last_div: div_cnt += 1
                else:
                    div_cnt = 1 if det != 0 else 0; last_div = det
                div = det if div_cnt >= 3 else 0
            tr = 0
            if tready:
                diff = (ef - es) / es
                vote = 1 if diff > 0.0015 else (-1 if diff < -0.0015 else 0)
                votes[pvo] = vote; pvo = (pvo + 1) % 10
                if nvo < 10: nvo += 1
                if nvo >= 5:
                    up = 0; dn = 0
                    for z in range(nvo):
                        if votes[z] == 1: up += 1
                        elif votes[z] == -1: dn += 1
                    if up >= 5: tr = 1
                    elif dn >= 5: tr = -1
            if phase == 1:
                continue
            v = np.mean(bk[:nbk]) if nbk >= 10 else 0.50
            tot = sbuy + ssell; o = (sbuy - ssell) / tot if tot >= 0.0001 else 0.0
            mom = delta - hD[(hp - 60) % 300] if nh >= 60 else 0.0
            rising = mom > 0; falling = mom < 0
            sp = 0.0
            if bid > 0 and ask > bid:
                sp = max(0.0, (ask - bid) / ((bid + ask) / 2) * 10000)
            if sp > 30:
                continue
            lr = (float(lbuy) if lbuy > 0 else 1.0) if lsell == 0 else lbuy / lsell
            d_ = 0; k_ = 0
            if div == 1 and r1 < RSI_OB: d_ = 1; k_ = 1
            elif div == -1 and r1 > RSI_OS: d_ = -1; k_ = 1
            elif rising and o >= OFI_THRESHOLD and imb > 0.10 and lr > 1.2 and r1 < RSI_OB and tr != -1: d_ = 1; k_ = 2
            elif falling and o <= -OFI_THRESHOLD and imb < -0.10 and lr < 0.8 and r1 > RSI_OS and tr != 1: d_ = -1; k_ = 2
            elif v >= VPIN_THRESHOLD:
                if o >= OFI_THRESHOLD and (delta > 0 or rising) and r1 < RSI_OB and r5 < RSI_OB and tr != -1: d_ = 1; k_ = 3
                elif o <= -OFI_THRESHOLD and (delta < 0 or falling) and r1 > RSI_OS and r5 > RSI_OS and tr != 1: d_ = -1; k_ = 3
            elif r1 <= RSI_OS and rising and o > 0: d_ = 1; k_ = 4
            elif r1 >= RSI_OB and falling and o < 0: d_ = -1; k_ = 4
            if d_ == 0:
                continue
            if last_dir == d_ and now - last_time < SAME_DIR:
                continue
            sc = 0
            if v >= VPIN_STRONG: sc += 3
            elif v >= VPIN_THRESHOLD: sc += 2
            elif v >= 0.48: sc += 1
            al = (d_ == 1 and o > 0) or (d_ == -1 and o < 0)
            if abs(o) >= OFI_STRONG and al: sc += 3
            elif abs(o) >= OFI_THRESHOLD and al: sc += 2
            elif al: sc += 1
            if div != 0: sc += 3
            if (d_ == 1 and rising) or (d_ == -1 and falling): sc += 2
            if (d_ == 1 and lr > 1.5) or (d_ == -1 and lr < 0.67): sc += 2
            elif lbuy >= 5 or lsell >= 5: sc += 1
            if (d_ == 1 and tr == 1) or (d_ == -1 and tr == -1): sc += 2
            if (d_ == 1 and imb > 0.15) or (d_ == -1 and imb < -0.15): sc += 2
            last_time = now; last_dir = d_
            out_i[ns] = i; out_d[ns] = d_; out_k[ns] = k_; out_s[ns] = sc; ns += 1
    return out_i[:ns], out_d[:ns], out_k[:ns], out_s[:ns]


@njit(cache=True)
def exit_trade(tt, tp, e, d, sl=0.01, tp1=0.015, tp2=0.03, maxms=86400000, half=True, be=False, taker=0.00055, maker=0.0002):
    """从第 e 笔成交的价格进场（市价，吃单费）。一半在 TP1 挂单止盈、一半在 TP2 挂单止盈，两半都用同一个止损（市价）；maxms 以后按市价平掉。
    half=False：全部在 TP1 走。be=True：TP1 成交以后把剩下一半的止损挪到进场价。返回 (净收益, 不扣成本收益, 持有毫秒, 结局代码)。"""
    P = tp[e]; T0 = tt[e]; s = P * (1 - d * sl); a = P * (1 + d * tp1); b = P * (1 + d * tp2)
    w1 = 0.5 if half else 1.0; done1 = False; g = 0.0; cost = taker; res = 0
    for k in range(e + 1, len(tt)):
        x = tp[k]
        if tt[k] - T0 > maxms:
            g += (1 - (w1 if done1 else 0.0)) * d * (x / P - 1); cost += (1 - (w1 if done1 else 0.0)) * taker
            return g - cost, g, tt[k] - T0, res + 10
        if d * (x - s) <= 0:                                       # 止损（按这一笔的成交价）
            g += (1 - (w1 if done1 else 0.0)) * d * (x / P - 1); cost += (1 - (w1 if done1 else 0.0)) * taker
            return g - cost, g, tt[k] - T0, res + 1
        if not done1 and d * (x - a) >= 0:
            done1 = True; g += w1 * tp1; cost += w1 * maker; res = 2          # 止盈是赚的，多空都是 +tp1（原来误乘了方向，做空的止盈被算成了亏）
            if not half:
                return g - cost, g, tt[k] - T0, 2
            if be:
                s = P
        if done1 and d * (x - b) >= 0:
            g += (1 - w1) * tp2; cost += (1 - w1) * maker
            return g - cost, g, tt[k] - T0, 3
    return np.nan, np.nan, -1, -1
