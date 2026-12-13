"""H4: limit order at the modeled mid on entry, SPY only (spec: desk/specs/claude_originals.md).
Fill rule (pre-registered): limit = 10:07 modeled spread mid rounded one cent in our favour. At each intraday
bar close from 10:08 to 10:37 ET (1-minute bars; 5-minute after 2026-04-09) the spread mid is re-modeled with
that bar's close and VIX estimate. Filled at the limit only if the modeled mid trades through by >= $0.02
(debit: mid <= limit - 0.02). Not filled: no trade (variant 'nochase'), or buy at the conservative price on the
10:37 bar ('chase'). Hold to expiry, settle at intrinsic, no exit fee. Strikes = the cap-fit strikes of the
conservative version."""
import math
import sys
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

import sim
from common import E, OUT, signal_mask, period_of


def try_fill(legs, d, exp, limit, cm=1.0, chase=False):
    b = E.intraday(d)
    if b is None:
        return None
    end_m = b.m.values + b.res.values
    sel = np.flatnonzero((end_m > 607) & (end_m <= 637))
    last = None
    for i in sel:
        S = float(b.c.values[i])
        t = datetime(d.year, d.month, d.day) + timedelta(minutes=int(end_m[i]))
        p = E.price_spread("SPY", S, legs, t, exp, cost_mult=cm)
        last = p
        if p["mid"] <= limit - 0.02:
            return limit, "filled"
    if chase and last is not None:
        return last["entry"], "chased"
    return None


def run(cfg, period, chase):
    tk = "SPY"
    d = sim.feat(tk)
    sess = list(d.index)
    ent = d.entry.values
    n = len(sess)
    if cfg["signal"] == "opex":
        mask = np.zeros(n, bool)
        for i in range(1, n):
            if sess[i].isocalendar()[:2] != sess[i - 1].isocalendar()[:2]:
                wk = [x for x in sess[i:i + 5] if x.isocalendar()[:2] == sess[i].isocalendar()[:2]]
                mask[i - 1] = any(sim.is_monthly(x) for x in wk)
    else:
        mask = signal_mask(d, cfg["signal"])
    dd = E._daily(tk)
    rows, free_from, attempts = [], 0, 0
    for i in range(n - 1):
        if not mask[i] or i + 1 < free_from:
            continue
        ie = i + 1
        de = sess[ie]
        if period_of(de) != period or np.isnan(ent[ie]):
            continue
        if cfg["signal"] == "opex":
            iexp = next((j for j in range(ie, min(ie + 5, n)) if sim.is_monthly(sess[j])), None)
            if iexp == ie:
                iexp = None
        else:
            iexp = sim.pick_expiry(tk, sess, ie, cfg["H"])
        if iexp is None:
            continue
        exp = sess[iexp]
        S0 = float(ent[ie])
        legs, W, step = sim.fit(cfg["kind"], tk, S0, (de, "10:07"), exp, cfg["W"])
        if legs is None:
            continue
        attempts += 1
        p0 = E.price_spread(tk, S0, legs, (de, "10:07"), exp)
        limit = math.floor(p0["mid"] * 100 + 1e-9) / 100
        ST = float(dd.loc[exp, "close"])
        r = dict(entry=de, expiry=exp, S0=S0, legs=str(legs), limit=limit, cons_entry=p0["entry"])
        f = try_fill(legs, de, exp, limit, 1.0, chase)
        if f is None:
            continue
        r["fill"], r["how"] = f
        fee = sim.FEE * len(legs)
        r["pnl"] = (E.settle_value(legs, ST) - f[0]) * 100 - fee
        f15 = try_fill(legs, de, exp, limit, 1.5, chase)
        r["pnl_x15"] = (E.settle_value(legs, ST) - f15[0]) * 100 - fee * 1.5 if f15 else np.nan
        r["max_loss"] = f[0] * 100 + 2 * fee
        r["entry_cost"] = f[0]
        # mirror (random-direction baseline) with the same fill rule
        ml = sim.mirror_legs(cfg["kind"], legs, S0)
        pm0 = E.price_spread(tk, S0, ml, (de, "10:07"), exp)
        lm = math.floor(pm0["mid"] * 100 + 1e-9) / 100
        fm = try_fill(ml, de, exp, lm, 1.0, chase)
        r["pnl_mirror"] = (E.settle_value(ml, ST) - fm[0]) * 100 - fee if fm else np.nan
        rows.append(r)
        free_from = iexp + 1
    t = pd.DataFrame(rows)
    return t, attempts


BASES = [dict(hyp="H4", ticker="SPY", kind="bullcall", W=2, H=4, signal="ret<=-1.0", exit="hold"),
         dict(hyp="H4", ticker="SPY", kind="bullcall", W=2, H=4, signal="ret<=-1.5", exit="hold"),
         dict(hyp="H4", ticker="SPY", kind="bullcall", W=2, H=0, signal="opex", exit="hold")]

if __name__ == "__main__":
    period = sys.argv[1] if len(sys.argv) > 1 else "design"
    out = []
    for c in BASES:
        for chase in (False, True):
            t, att = run(c, period, chase)
            tag = "chase" if chase else "nochase"
            name = f"H4|SPY|bullcall|W2|{c['signal']}|limitmid_{tag}"
            t.to_csv(f"{OUT}/trades_{period}_{name.replace('|', '_').replace('<=', 'le')}.csv", index=False)
            s = sim.summarize(t) if len(t) else dict(n=0)
            s.pop("random_dir_mean", None)
            s["random_dir_mean"] = np.nanmean(0.5 * (t.pnl + t.pnl_mirror)) if len(t) else np.nan
            s["fill_rate"] = (t.how == "filled").sum() / att if att else np.nan
            out.append(dict(variant=name, **s))
    df = pd.DataFrame(out)
    df.to_csv(f"{OUT}/h4_{period}.csv", index=False, float_format="%.3f")
    pd.set_option("display.width", 250)
    print(df.round(3).to_string())
