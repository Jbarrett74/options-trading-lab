"""Research batch 2026-12-18 (desk/specs/batch_2026-12-18.md). Design period only."""
import math, os
from datetime import date, timedelta
import numpy as np, pandas as pd
from common import E, OUT, REF, close, tstat

START, END = date(2010, 6, 4), date(2017, 12, 29)
SS = list(E._sessions()); IDX = {d: i for i, d in enumerate(SS)}; SSET = set(SS)
REF["QQQ"] = float(E._daily("QQQ").loc[date(2026, 12, 11), "close"])
D = {t: E._daily(t) for t in ("SPY", "QQQ")}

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

def mk(kind, k):
    return {"bull_call": [(+1, k, "C"), (-1, k + 1, "C")], "bear_put": [(+1, k, "P"), (-1, k - 1, "P")],
            "bull_put": [(-1, k, "P"), (+1, k - 1, "P")], "bear_call": [(-1, k, "C"), (+1, k + 1, "C")]}[kind]
# debit spreads step out of the money, credit spreads step into the money
STEP = {"bull_call": +1, "bear_put": -1, "bull_put": +1, "bear_call": -1}

def trade(t, d, e, kind, cm):
    c0, cT, v = close(t, d), close(t, e), E.vix(d)
    if None in (c0, cT, v): return None
    s = REF[t] / c0; S0, ST = REF[t], cT * s
    K = round(S0)
    for step in range(15):
        legs = mk(kind, K + STEP[kind] * step)
        p1 = E.price_spread(t, S0, legs, (d, "16:00"), e, vix=v, cost_mult=1.0)
        lo, _ = E._payoff_bounds(legs)
        if (p1["entry"] - lo) * 100 + 0.08 <= 60: break
    else:
        return None
    p = E.price_spread(t, S0, legs, (d, "16:00"), e, vix=v, cost_mult=cm)
    return (E.settle_value(legs, ST) - p["entry"]) * 100 - 0.04 * cm * 2

def run(t, kind, h, days):
    out = []
    for d in days:
        e = expiry_after(d, h)
        if e is None or e > END: continue
        a, b = trade(t, d, e, kind, 1.0), trade(t, d, e, kind, 1.5)
        if a is not None and b is not None: out.append((d, a, b))
    return out

des = [d for d in SS if START <= d <= END]
spy = D["SPY"]; c = spy["close"]
sma200 = c.rolling(200).mean(); lo20 = c.rolling(20).min()
rv10 = np.log(c).diff().rolling(10).std() * math.sqrt(252) * 100
vs = E._vix_series(); vs = vs[vs.index.isin(c.index)]
vchg = vs / vs.shift(1) - 1; vp10 = vs.rolling(252).quantile(0.10)
S, BASE = {}, {}
S["L1"] = ("SPY", "bull_call", 5, [d for d in des if vchg.get(d, 0) <= -0.15])
S["L2"] = ("SPY", "bull_put", 7, [d for d in des if d in vs.index and not np.isnan(rv10.get(d, np.nan)) and vs[d] - rv10[d] >= 8])
S["L3"] = ("SPY", "bear_put", 20, [d for d in des if d in vs.index and vs[d] <= vp10.get(d, -1)])
S["L4"] = ("SPY", "bull_call", 10, [d for d in des if c[d] <= lo20.get(d, -1) and c[d] > sma200.get(d, np.inf)])
S["L5"] = ("SPY", "bull_call", 5, [d for d in des if d.month == 12 and sum(1 for x in des if x.year == d.year and x.month == 12 and x > d) < 5])
for k, (t, kind, h, _) in S.items():
    BASE.setdefault(k, (t, kind, h, des))

cache, lines, reg = {}, [], []
for k, (t, kind, h, days) in S.items():
    bt, bk, bh, bd = BASE[k]; key = (bt, bk, bh, len(bd))
    if key not in cache: cache[key] = run(bt, bk, bh, bd)
    base = np.array([x[1] for x in cache[key]])
    r = run(t, kind, h, days)
    a = np.array([x[1] for x in r]); b = np.array([x[2] for x in r])
    if len(a) < 2:
        lines.append(f"{k}: n {len(a)} too few"); reg.append((k, t, kind, h, len(a), None, None, None, None, "fail: n < 30")); continue
    diff = a.mean() - base.mean(); se = math.sqrt(a.var(ddof=1) / len(a) + base.var(ddof=1) / len(base)); tg8 = diff / se
    ok = len(a) >= 30 and a.mean() > 0 and b.mean() > 0 and tstat(a) >= 3 and tg8 >= 2
    v = "PASS design" if ok else "fail"
    lines.append(f"{k} {t} {kind} H{h}: n {len(a)} mean {a.mean():.2f} t {tstat(a):.2f} win {(a>0).mean():.3f} x1.5 {b.mean():.2f} | base {bk} n {len(base)} mean {base.mean():.2f} | vs base {diff:+.2f} t {tg8:.2f} -> {v}")
    reg.append((k, t, kind, h, len(a), round((a > 0).mean(), 3), round(a.mean(), 2), round(tstat(a), 2), round(b.mean(), 2), v + f" (vs base {diff:+.2f}, t {tg8:.2f})"))
txt = "\n".join(lines); print(txt)
open(os.path.join(OUT, "batch1218_design.txt"), "w").write(txt + "\n")
pd.DataFrame(reg, columns=["id", "ticker", "kind", "h", "n", "win", "mean", "t", "x15", "verdict"]).to_csv(os.path.join(OUT, "batch1218_design.csv"), index=False)
