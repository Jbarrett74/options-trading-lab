"""Research batch 2026-12-16 (desk/specs/batch_2026-12-16.md). Design period only."""
import math, os
from datetime import date, timedelta
import numpy as np, pandas as pd
from common import E, OUT, REF, close, tstat

START, END = date(2010, 6, 4), date(2017, 12, 29)
SS = list(E._sessions()); IDX = {d: i for i, d in enumerate(SS)}; SSET = set(SS)
REF["QQQ"] = float(E._daily("QQQ").loc[date(2026, 12, 11), "close"])
D = {t: E._daily(t) for t in ("SPY", "QQQ", "IWM")}

def expiry_after(d, h):
    i = IDX[d]
    if i + h >= len(SS): return None
    x = SS[i + h]
    while True:
        if x.weekday() == 4 and x in SSET: return x
        if x.weekday() == 3 and x in SSET and (x + timedelta(days=1)) not in SSET: return x
        i2 = IDX[x] + 1
        if i2 >= len(SS): return None
        x = SS[i2]

def legs_for(kind, S):
    K = round(S)
    if kind == "bull_call": return [(+1, K, "C"), (-1, K + 1, "C")]
    if kind == "bear_put": return [(+1, K, "P"), (-1, K - 1, "P")]
    if kind == "condor":
        kp, kc = math.floor(S * 0.98), math.ceil(S * 1.02)
        return [(+1, kp - 1, "P"), (-1, kp, "P"), (-1, kc, "C"), (+1, kc + 1, "C")]

def trade(t, d, e, kind, cm):
    c0, cT, v = close(t, d), close(t, e), E.vix(d)
    if None in (c0, cT, v): return None
    s = REF[t] / c0; S0, ST = REF[t], cT * s
    if kind == "condor": return None
    K = round(S0)
    for step in range(11):
        k = K + step if kind == "bull_call" else K - step
        legs = [(+1, k, "C"), (-1, k + 1, "C")] if kind == "bull_call" else [(+1, k, "P"), (-1, k - 1, "P")]
        p1 = E.price_spread(t, S0, legs, (d, "16:00"), e, vix=v, cost_mult=1.0)
        if p1["entry"] * 100 + 0.08 <= 60: break
    else:
        return None
    p = E.price_spread(t, S0, legs, (d, "16:00"), e, vix=v, cost_mult=cm)
    nl = len(legs)
    return (E.settle_value(legs, ST) - p["entry"]) * 100 - 0.04 * cm * nl

def run(t, kind, h, days):
    out = []
    for d in days:
        e = expiry_after(d, h)
        if e is None or e > END: continue
        a, b = trade(t, d, e, kind, 1.0), trade(t, d, e, kind, 1.5)
        if a is not None and b is not None: out.append((d, a, b))
    return out

des = [d for d in SS if START <= d <= END]
spy, qqq, iwm = D["SPY"], D["QQQ"], D["IWM"]
vix = pd.Series({d: E.vix(d) for d in SS if E.vix(d) is not None})
vm20 = vix.rolling(20).mean()
rv = {d: E.rv20_close("SPY", d) for d in des}
ret = lambda df, n: df["close"] / df["close"].shift(n) - 1

S = {}
S["I1"] = ("SPY", "bull_call", 5, [d for d in des if d in vix and vix[d] - vm20.get(d, np.nan) >= 5])
S["I2"] = ("SPY", "bull_call", 5, [d for d in des if spy.loc[d, "open"] < spy.loc[d, "prev_close"] * 0.99 and spy.loc[d, "close"] > spy.loc[d, "open"]])
qe = []
for d in des:
    if d.month in (3, 6, 9, 12):
        i = IDX[d]; nxt = [x for x in SS[i + 1:i + 4]]
        if sum(1 for x in nxt if x.month == d.month) < 3 and (i + 1 < len(SS)):
            rem = sum(1 for x in SS[i + 1:i + 5] if x.month == d.month)
            if rem <= 2: qe.append(d)
S["I3"] = ("SPY", "bull_call", 5, qe)
S["I4"] = ("SPY", "condor", 10, [d for d in des if rv[d] is not None and rv[d] < 0.10])
S["I5"] = ("SPY", "bull_call", 20, [d for d in des if d in vix and vix[d] > 30])
pre = []
for d in des:
    i = IDX[d]
    if i + 1 < len(SS):
        n = SS[i + 1]; gap = [d + timedelta(days=k) for k in range(1, (n - d).days)]
        if any(g.weekday() < 5 for g in gap): pre.append(d)
S["I6"] = ("SPY", "bull_call", 3, pre)
r5 = ret(qqq, 5) - ret(spy, 5)
S["I7"] = ("SPY", "bull_call", 5, [d for d in des if r5.get(d, np.nan) > 0.02])
sp = ret(iwm, 20) - ret(spy, 20); z = (sp - sp.rolling(250).mean()) / sp.rolling(250).std()
S["I8a"] = ("IWM", "bear_put", 10, [d for d in des if z.get(d, np.nan) > 2])
S["I8b"] = ("IWM", "bull_call", 10, [d for d in des if z.get(d, np.nan) < -2])
dn = []
for d in des:
    i = IDX[d]; w = SS[i - 3:i + 1]
    if all(spy.loc[w[k], "close"] < spy.loc[w[k - 1], "close"] and vix.get(w[k], 0) > vix.get(w[k - 1], 1e9) for k in range(1, 4)): dn.append(d)
S["I9"] = ("SPY", "bull_call", 5, dn)

def third_fri(d):
    x = date(d.year, d.month, 15)
    while x.weekday() != 4: x += timedelta(days=1)
    return x
mons = [d for d in des if d.weekday() == 0]
opx = [d for d in mons if 0 <= (third_fri(d) - d).days <= 4]
S["I10"] = ("SPY", "bull_call", 4, opx)

base_cache = {}
lines, reg = [], []
for k, (t, kind, h, days) in S.items():
    bk = (t, kind, h) if k != "I10" else ("SPY", "bull_call", 4, "mon")
    if bk not in base_cache:
        bdays = [d for d in mons if d not in set(opx)] if k == "I10" else des
        base_cache[bk] = run(t, kind, h, bdays)
    base = np.array([x[1] for x in base_cache[bk]])
    r = run(t, kind, h, days)
    a = np.array([x[1] for x in r]); b = np.array([x[2] for x in r])
    if len(a) < 2:
        lines.append(f"{k}: n {len(a)} too few"); reg.append((k, t, kind, len(a), None, None, None, None, "fail: n < 30")); continue
    diff = a.mean() - base.mean(); se = math.sqrt(a.var(ddof=1) / len(a) + base.var(ddof=1) / len(base)); tg8 = diff / se
    ok = len(a) >= 30 and a.mean() > 0 and b.mean() > 0 and tstat(a) >= 3 and tg8 >= 2
    v = "PASS design" if ok else "fail"
    lines.append(f"{k} {t} {kind} H{h}: n {len(a)} mean {a.mean():.2f} t {tstat(a):.2f} win {(a>0).mean():.3f} x1.5 {b.mean():.2f} | base n {len(base)} mean {base.mean():.2f} | vs base {diff:+.2f} t {tg8:.2f} -> {v}")
    reg.append((k, t, kind, len(a), (a > 0).mean(), a.mean(), tstat(a), b.mean(), v + f" (vs base {diff:+.2f}, t {tg8:.2f})"))
txt = "\n".join(lines); print(txt)
open(os.path.join(OUT, "batch1216_design.txt"), "w").write(txt + "\n")
pd.DataFrame(reg, columns=["id", "ticker", "kind", "n", "win", "mean", "t", "x15", "verdict"]).to_csv(os.path.join(OUT, "batch1216_design.csv"), index=False)
