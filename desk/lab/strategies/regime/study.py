"""Regime-gate study: does any frozen gate separate good days from bad days for three base trades?

Stages (run in order; each later stage only reads what the earlier one froze):
  python3 study.py design      -> design_gates.csv (every gate x trade, 2005-2017 only) and finalists.json
  python3 study.py validation  -> validation.csv (finalists only, 2018-2022, looked at once)
  python3 study.py holdout     -> holdout.csv (only finalists that passed validation, 2023+, looked at once)
Inputs: base_trades.csv (base_trades.py), gates_frozen.json (design_fit.py). Read-only research.

Statistics
  inside / outside = trades on days the gate is ON / OFF (None = not found, excluded).
  t_in   = mean_in / (sd_in / sqrt(n_in / overlap)); overlap = 5 for the 5-session debit spreads, 1 for 0DTE.
  t_diff = (mean_in - mean_out) / sqrt(sd_in^2/(n_in/ov) + sd_out^2/(n_out/ov)).
  p_shift = share of 1,000 circular shifts of the gate series (shift >= 20 sessions; keeps the gate's own
            clustering) whose inside-minus-outside difference is >= the observed one: the random-gate baseline.
  rand_dir_in = mean inside the gate of a coin flip between the trade and its mirror (put vs call debit;
            put vs call 0DTE credit): the random-direction baseline with the same structure.
Finalist rule (fixed before running): (trade, gate) pairs with mean_in > 0 at cost x1.0 and x1.5 and
  mean_in > mean_out in design, ranked by t_diff, at most 4. "clears_bar" = t_diff >= 3 AND t_in >= 3
  (69 gate x trade tests > 20, so the bar is 3).
Validation pass (fixed before running): mean_in > 0 at x1.0 and x1.5, and mean_in > mean_out, in 2018-2022.
Holdout (rule tightened 2026-12-13 after the timezone fix, before the corrected validation was run): opened
  only for finalists that clear the design bar AND pass validation. Holdout pass: the same rule in 2023+.
PREREG amendment 8 is reported as t_vs_rand_dir (paired: trade minus coin-flip of trade and mirror) and
  t_vs_rand_days (inside mean minus all-days mean, over the inside standard error).
"""
import json
import os
import sys
from datetime import date

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gates as G  # noqa: E402

PERIODS = {"design": (date(2005, 1, 1), date(2017, 12, 31)),
           "validation": (date(2018, 1, 1), date(2022, 12, 31)),
           "holdout": (date(2023, 1, 1), date(2030, 1, 1))}
TRADES = ["put_debit", "call_debit", "put_credit0"]
MIRROR = {"put_debit": "call_debit", "call_debit": "put_debit", "put_credit0": "call_credit0"}
RNG = np.random.default_rng(20261213)


def load(period):
    b = pd.read_csv(os.path.join(HERE, "base_trades.csv"))
    b["date"] = [date.fromisoformat(x) for x in b.date]
    a, z = PERIODS[period]
    b = b[(b.date >= a) & (b.date <= z)]
    gt = G.gate_table(sorted(b.date.unique()))
    return b, gt


def tstat(x, ov):
    n = len(x)
    if n < 3 or x.std(ddof=1) == 0:
        return np.nan
    return x.mean() / (x.std(ddof=1) / np.sqrt(n / ov))


def evaluate(b, gt, trade, gate, shifts=1000):
    out = {}
    for cm in (1.0, 1.5):
        x = b[(b.trade == trade) & (b.cost_mult == cm)].set_index("date").sort_index()
        mir = b[(b.trade == MIRROR[trade]) & (b.cost_mult == cm)].set_index("date").pnl
        ov = int(x.overlap.iloc[0]) if len(x) else 1
        g = gt.loc[x.index, gate]
        ok = g.notna().values
        on = (g == True).values  # noqa: E712
        pin, pout = x.pnl.values[on & ok], x.pnl.values[~on & ok]
        if cm == 1.0:
            sd_in = pin.std(ddof=1) if len(pin) > 1 else np.nan
            sd_out = pout.std(ddof=1) if len(pout) > 1 else np.nan
            diff = pin.mean() - pout.mean() if len(pin) and len(pout) else np.nan
            se = np.sqrt(sd_in ** 2 / (len(pin) / ov) + sd_out ** 2 / (len(pout) / ov)) if len(pin) > 1 and len(pout) > 1 else np.nan
            # circular-shift baseline over this trade's own dates
            p_shift = np.nan
            if len(pin) > 1 and len(pout) > 1:
                v = x.pnl.values[ok]
                gg = on[ok]
                n = len(v)
                cnt = 0
                ks = RNG.integers(20, max(n - 20, 21), shifts)
                for k in ks:
                    s = np.roll(gg, k)
                    if s.all() or (~s).all():
                        continue
                    cnt += (v[s].mean() - v[~s].mean()) >= diff
                p_shift = cnt / shifts
            out.update(trade=trade, gate=gate, overlap=ov, n_in=len(pin), n_out=len(pout),
                       mean_in=pin.mean() if len(pin) else np.nan, median_in=np.median(pin) if len(pin) else np.nan,
                       win_in=(pin > 0).mean() if len(pin) else np.nan,
                       mean_out=pout.mean() if len(pout) else np.nan, diff=diff,
                       t_in=tstat(pin, ov), t_diff=diff / se if se == se and se > 0 else np.nan, p_shift=p_shift,
                       max_loss_in=x.max_loss.values[on & ok].max() if len(pin) else np.nan,
                       share_maxloss_le60_in=(x.max_loss.values[on & ok] <= 60).mean() if len(pin) else np.nan)
            mm = mir.reindex(x.index[on & ok])
            out["rand_dir_in"] = float(np.nanmean(0.5 * (pin + mm.values))) if len(pin) else np.nan
            # PREREG amendment 8: beat the same trade in a random direction, and on random days, by t >= 2
            dd = 0.5 * (pin - mm.values)
            dd = dd[~np.isnan(dd)]
            out["t_vs_rand_dir"] = tstat(dd, ov) if len(dd) > 2 else np.nan
            allp = x.pnl.values[ok]
            out["t_vs_rand_days"] = ((pin.mean() - allp.mean()) / (pin.std(ddof=1) / np.sqrt(len(pin) / ov))
                                     if len(pin) > 2 else np.nan)
            # cap-compliant subset (max loss incl. fees <= $60, PREREG bar 1)
            cap = on & ok & (x.max_loss.values <= 60)
            out["n_in_cap60"] = int(cap.sum())
            out["mean_in_cap60"] = x.pnl.values[cap].mean() if cap.any() else np.nan
        else:
            out["mean_in_x1.5"] = pin.mean() if len(pin) else np.nan
            out["mean_out_x1.5"] = pout.mean() if len(pout) else np.nan
    return out


def base_rows(b):
    rows = []
    for trade in TRADES:
        for cm in (1.0, 1.5):
            x = b[(b.trade == trade) & (b.cost_mult == cm)]
            ov = int(x.overlap.iloc[0])
            rows.append(dict(trade=trade, cost_mult=cm, n=len(x), mean=x.pnl.mean(), median=x.pnl.median(),
                             win=(x.pnl > 0).mean(), t=tstat(x.pnl.values, ov), max_loss_max=x.max_loss.max(),
                             max_loss_median=x.max_loss.median(), share_le60=(x.max_loss <= 60).mean()))
    return pd.DataFrame(rows)


def design():
    b, gt = load("design")
    base = base_rows(b)
    base.to_csv(os.path.join(HERE, "design_base.csv"), index=False, float_format="%.4f")
    print(base.round(3).to_string())
    rows = [evaluate(b, gt, t, g) for t in TRADES for g in G.GATE_NAMES]
    d = pd.DataFrame(rows)
    d.to_csv(os.path.join(HERE, "design_gates.csv"), index=False, float_format="%.4f")
    tested = d[(d.n_in >= 30) & (d.n_out >= 30)]
    print("gate x trade pairs:", len(d), " with n_in and n_out >= 30:", len(tested))
    cand = tested[(tested.mean_in > 0) & (tested["mean_in_x1.5"] > 0) & (tested["diff"] > 0)]
    cand = cand.sort_values("t_diff", ascending=False).head(4).copy()
    cand["clears_bar"] = (cand.t_diff >= 3) & (cand.t_in >= 3)
    fin = cand[["trade", "gate", "n_in", "mean_in", "mean_in_x1.5", "mean_out", "diff", "t_in", "t_diff",
                "p_shift", "t_vs_rand_dir", "t_vs_rand_days", "clears_bar"]]
    with open(os.path.join(HERE, "finalists.json"), "w") as f:
        json.dump(dict(rule=__doc__.split("Finalist rule")[1].split("Holdout pass")[0].strip(),
                       n_gates=len(G.GATE_NAMES), n_tests=len(d), finalists=fin.to_dict("records")), f,
                  indent=1, default=float)
    cols = ["trade", "gate", "n_in", "n_out", "mean_in", "mean_out", "diff", "t_in", "t_diff", "p_shift",
            "t_vs_rand_dir", "t_vs_rand_days",
            "mean_in_x1.5", "rand_dir_in", "n_in_cap60", "mean_in_cap60"]
    pd.set_option("display.width", 250)
    for t in TRADES:
        print(d[d.trade == t][cols].sort_values("t_diff", ascending=False).round(2).to_string(index=False))
    print("FINALISTS\n", fin.round(3).to_string(index=False))


def later(stage):
    with open(os.path.join(HERE, "finalists.json")) as f:
        fin = json.load(f)["finalists"]
    if stage == "holdout":
        v = pd.read_csv(os.path.join(HERE, "validation.csv"))
        fz = {(r["trade"], r["gate"]): r["clears_bar"] for r in fin}
        keep = {(t, g) for t, g, p in zip(v.trade, v.gate, v.pass_validation) if p and fz[(t, g)]}
        fin = [r for r in fin if (r["trade"], r["gate"]) in keep]
        if not fin:
            print("no finalist passed validation; holdout not opened")
            return
    b, gt = load(stage)
    rows = []
    for r in fin:
        e = evaluate(b, gt, r["trade"], r["gate"])
        e[f"pass_{stage}"] = bool(e["mean_in"] > 0 and e["mean_in_x1.5"] > 0 and e["mean_in"] > e["mean_out"])
        rows.append(e)
    d = pd.DataFrame(rows)
    d.to_csv(os.path.join(HERE, f"{stage}.csv"), index=False, float_format="%.4f")
    print(d.round(3).T.to_string())


if __name__ == "__main__":
    stage = sys.argv[1]
    design() if stage == "design" else later(stage)
