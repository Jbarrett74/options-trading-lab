"""Research FOMC family F (desk/specs/fomc_2026-12-18.md). Design period only."""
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
import json
FD = set(date.fromisoformat(x) for x in json.load(open(os.path.join(os.path.dirname(__file__), "../../../../data/reference/fomc_2005_2021.json")))["fomc"])
spy = D["SPY"]; c = spy["close"]; r5 = c / c.shift(5) - 1; r1 = c / c.shift(1) - 1
pre = [SS[IDX[d] - 1] for d in sorted(FD) if d in IDX and START <= SS[IDX[d] - 1] <= END]
dd = [d for d in sorted(FD) if d in IDX and START <= d <= END]
up2 = [d for d in pre if r5.get(d, 0) > 0]; dn2 = [d for d in pre if r5.get(d, 0) <= 0]
up3 = [d for d in dd if r1.get(d, 0) > 0]; dn3 = [d for d in dd if r1.get(d, 0) <= 0]
def arr(r): return np.array([x[1] for x in r]), np.array([x[2] for x in r])
def report(k, a, b, base, label):
    diff = a.mean() - base.mean(); se = math.sqrt(a.var(ddof=1) / len(a) + base.var(ddof=1) / len(base)); tg8 = diff / se
    ok = len(a) >= 30 and a.mean() > 0 and b.mean() > 0 and tstat(a) >= 3 and tg8 >= 2
    v = "PASS design" if ok else "fail"
    lines.append(f"{k}: n {len(a)} mean {a.mean():.2f} t {tstat(a):.2f} win {(a>0).mean():.3f} x1.5 {b.mean():.2f} | base {label} n {len(base)} mean {base.mean():.2f} | vs base {diff:+.2f} t {tg8:.2f} -> {v}")
    reg.append((k, "SPY", label, len(a), round((a>0).mean(),3), round(a.mean(),2), round(tstat(a),2), round(b.mean(),2), v + f" (vs base {diff:+.2f}, t {tg8:.2f})"))
lines, reg = [f"meetings in design: {len(dd)}"], []
a, b = arr(run("SPY", "bull_call", 1, pre)); report("F1", a, b, arr(run("SPY", "bull_call", 1, des))[0], "bull call every day")
a2, b2 = arr(run("SPY", "bull_call", 1, up2) + run("SPY", "bear_put", 1, dn2))
o2 = arr(run("SPY", "bear_put", 1, up2) + run("SPY", "bull_call", 1, dn2))[0]
report("F2", a2, b2, o2, "opposite direction")
a3, b3 = arr(run("SPY", "bull_call", 3, up3) + run("SPY", "bear_put", 3, dn3))
o3 = arr(run("SPY", "bear_put", 3, up3) + run("SPY", "bull_call", 3, dn3))[0]
report("F3", a3, b3, o3, "opposite direction")
txt = "\n".join(lines); print(txt)
open(os.path.join(OUT, "fomc_design.txt"), "w").write(txt + "\n")
pd.DataFrame(reg, columns=["id","ticker","base","n","win","mean","t","x15","verdict"]).to_csv(os.path.join(OUT, "fomc_design.csv"), index=False)
