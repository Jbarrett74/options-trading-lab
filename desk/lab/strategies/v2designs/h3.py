"""H3 one-night bull put spread (desk/specs/h3_one_night_put.md). python3 h3.py PERIOD"""
import sys, math
from datetime import date, timedelta
import numpy as np, pandas as pd
from common import E, OUT, REF, period, monthly_expiries, sess_back, close, summarize, tstat, max_drawdown
import os

def friday_expiries(start):
    s = set(E._sessions()); out = []
    d = start
    while d.weekday() != 4: d += timedelta(days=1)
    last = E._sessions()[-1]
    while d <= last:
        e = d if d in s else (d - timedelta(days=1) if (d - timedelta(days=1)) in s else None)
        if e: out.append(e)
        d += timedelta(days=7)
    return out

VARIANTS = {"S-M": ("SPY", monthly_expiries()), "S-W": ("SPY", friday_expiries(date(2010, 6, 4))),
            "I-M": ("IWM", monthly_expiries())}

def trade(t, d, e, side, cm):
    c0, cT = close(t, d), close(t, e)
    v = E.vix(d)
    if c0 is None or cT is None or v is None: return None
    s = REF[t] / c0; S0, ST = REF[t], cT * s
    when = (d, "16:00")
    K = math.floor(S0) if side == "P" else math.ceil(S0)
    for _ in range(10):
        legs = [(-1, K, "P"), (+1, K - 1, "P")] if side == "P" else [(-1, K, "C"), (+1, K + 1, "C")]
        p = E.price_spread(t, S0, legs, when, e, vix=v, cost_mult=1.0)
        if (1 + p["entry"]) * 100 + 0.08 <= 60: break
        K = K + 1 if side == "P" else K - 1
    else:
        return None
    p = E.price_spread(t, S0, legs, when, e, vix=v, cost_mult=cm)
    val = E.settle_value(legs, ST)
    pnl = (val - p["entry"]) * 100 - 0.08 * cm
    return dict(pnl=pnl, credit=-p["entry"], mid_credit=-p["mid"], max_loss=(1 + p["entry"]) * 100 + 0.08 * cm)

def run(per):
    rows = []
    for name, (t, exps) in VARIANTS.items():
        for e in exps:
            if e > E._sessions()[-1]: continue
            d = sess_back(e, 1)
            if d is None or period(d) != per: continue
            if not E.expiry_listed(t, d, e)[0]: continue
            r = {"variant": name, "entry": d, "expiry": e}
            ok = True
            for side in ("P", "C"):
                for cm in (1.0, 1.5):
                    x = trade(t, d, e, side, cm)
                    if x is None: ok = False; break
                    r[f"{side}{cm}"] = x["pnl"]
                    if cm == 1.0: r[f"{side}_credit"] = x["credit"]; r[f"{side}_mid"] = x["mid_credit"]; r[f"{side}_ml"] = x["max_loss"]
                if not ok: break
            if ok: rows.append(r)
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(OUT, f"h3_{per}.csv"), index=False)
    lines = [f"H3 one-night bull put, period {per}"]
    for name, g in df.groupby("variant"):
        diff = g["P1.0"] - g["C1.0"]
        lines.append(f"{name}: n {len(g)} put mean {g['P1.0'].mean():.2f} t {tstat(g['P1.0']):.2f} win {(g['P1.0']>0).mean():.3f} | x1.5 {g['P1.5'].mean():.2f} | "
                     f"call mirror {g['C1.0'].mean():.2f} | put-call {diff.mean():.2f} t {tstat(diff):.2f} | credit {g['P_credit'].mean():.3f} mid {g['P_mid'].mean():.3f} | max loss max {g['P_ml'].max():.2f} | DD {max_drawdown(g['P1.0']):.0f}")
    txt = "\n".join(lines); print(txt)
    open(os.path.join(OUT, f"h3_{per}.txt"), "w").write(txt + "\n")

if __name__ == "__main__":
    run(sys.argv[1])
