"""Option stage for the credit0dte family. Usage:
    python3 run_variants.py <period> [variant ids comma-separated] [--sens]
period: design | validation | holdout. Writes trades_<period>.pkl (per trade, gitignored) and appends to
option_stage_summary.csv. --sens adds cost x1.5, vol level x0.8 / x1.2 and mid-trigger runs.
Each trade row also carries the mirrored call-spread result for the random-direction baseline."""
import os, sys
import numpy as np
import pandas as pd
from common import E, HERE, PERIODS, MIN_CREDIT, daily_features, intraday_table, em
from sim import Day

V = {
 "A1": dict(t=585, x=900, rule="atm", filt="sma", stop=1.5, tp=None, minc="cap"),
 "A2": dict(t=585, x=900, rule="atm", filt="sma", stop=None, tp=None, minc="cap"),
 "A3": dict(t=585, x=900, rule="atm", filt=None, stop=1.5, tp=None, minc="cap"),
 "A4": dict(t=585, x=900, rule="atm", filt="cross", stop=2.0, tp=None, minc="cap"),
 "A5": dict(t=585, x=900, rule="capfit", filt="sma", stop=1.5, tp=None, minc="cap"),
 "B1": dict(t=615, x=945, rule="em1.0", filt="sma_ev", stop=None, tp=None, minc="cap"),
 "B2": dict(t=615, x=945, rule="em1.0", filt="sma_ev", stop=None, tp=None, minc="pos"),
 "C1": dict(t=615, x=945, rule="d0.20", filt="harun", stop=2.0, tp=0.5, minc="cap"),
 "C2": dict(t=615, x=945, rule="d0.20", filt="harun", stop=2.0, tp=0.5, minc="harun"),
 "C3": dict(t=615, x=945, rule="d0.20", filt="harun_novrp", stop=2.0, tp=0.5, minc="harun"),
 "C4": dict(t=615, x=945, rule="capfit", filt="harun", stop=2.0, tp=0.5, minc="cap"),
}
# Amendment 1 (2026-12-13): the same rules on the path rescaled to SPY = 700 (see results md).
for _k in ("A1", "A2", "A3", "A4", "A5", "C4"):
    V[_k + "s"] = dict(V[_k], scale=700.0)


def passes(filt, r):
    if filt is None:
        return True
    if filt == "sma":
        return r.sma20_above
    if filt == "cross":
        return r.sma20_cross
    if filt == "sma_ev":
        return r.sma20_above and r.event == ""
    harun = r.dow in (0, 2, 4) and 15 <= r.vix_prev <= 22
    if filt == "harun":
        return harun and r.vrp_ratio >= 1.05
    if filt == "harun_novrp":
        return harun


def min_credit(kind, vix_prev):
    return {"cap": MIN_CREDIT, "pos": 0.01, "harun": max(0.08, 0.009 * vix_prev)}[kind]


def strikes(day, rule, cp, t, vix_prev, cost_mult, level, minc, hw=1.0):
    """(short, long) or None. Puts: long = short - 1. Calls (mirror for the random baseline): long = short + 1."""
    S0 = day.spot(t)
    sgn = -1 if cp == "P" else 1
    if rule == "atm":
        k = np.floor(S0) if cp == "P" else np.ceil(S0)
    elif rule.startswith("em"):
        mv = float(rule[2:]) * em(S0, vix_prev, t)
        k = np.floor(S0 - mv) if cp == "P" else np.ceil(S0 + mv)
    elif rule.startswith("d"):
        hh = f"{t // 60:02d}:{t % 60:02d}"
        k = E.pick_strike("SPY", S0, day.d, (day.d, hh), cp, float(rule[1:]),
                          vix=float(day.vix(S0, level)))
    elif rule == "capfit":
        rng = int(np.ceil(0.005 * S0))
        base = np.floor(S0) if cp == "P" else np.ceil(S0)
        for j in range(rng + 1):
            k = base + j if cp == "P" else base - j
            c, _, _ = day.entry_quote(float(k), float(k + sgn), cp, t, cost_mult, level, hw)
            if c >= minc:
                return float(k), float(k + sgn)
        return None
    return float(k), float(k + sgn)


def run_one(day, spec, cp, cost_mult=1.0, level=1.0, trigger="conservative", vix_prev=None, hw=1.0):
    minc = min_credit(spec["minc"], vix_prev)
    ks = strikes(day, spec["rule"], cp, spec["t"], vix_prev, cost_mult, level, minc, hw)
    if ks is None:
        return None
    c, _, _ = day.entry_quote(ks[0], ks[1], cp, spec["t"], cost_mult, level, hw)
    if c < minc:
        return None
    r = day.run(ks[0], ks[1], cp, spec["t"], spec["x"], tp_frac=spec["tp"], stop_mult=spec["stop"],
                cost_mult=cost_mult, level=level, trigger=trigger, hw_mult=hw)
    return r if r.get("ok") else None


def main():
    period = sys.argv[1]
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(V)
    sens = "--sens" in sys.argv
    runs = [("base", 1.0, 1.0, "conservative", 1.0)]
    if sens:
        runs += [("cost1.5", 1.5, 1.0, "conservative", 1.0), ("vol0.8", 1.0, 0.8, "conservative", 1.0),
                 ("vol1.2", 1.0, 1.2, "conservative", 1.0), ("midtrigger", 1.0, 1.0, "mid", 1.0),
                 ("realwidth", 1.0, 1.0, "conservative", 0.3)]
    f = daily_features()
    a, idx = intraday_table()
    p0, p1 = PERIODS[period]
    days = [d for d in f.index if p0 <= d <= p1 and d in idx and not pd.isna(f.loc[d, "rv20"])
            and not pd.isna(f.loc[d, "vix_prev"]) and a["m"][idx[d][1] - 1] >= 950]
    rows = []
    for d in days:
        r = f.loc[d]
        days_ = {None: Day(d, float(r.vix_prev), float(r.prev_close)),
                 700.0: Day(d, float(r.vix_prev), float(r.prev_close), 700.0)}
        for vid in ids:
            spec = V[vid]
            day = days_[spec.get("scale")]
            if not passes(spec["filt"], r):
                continue
            for rn, cm, lv, trg, hw in runs:
                for cp in ("P", "C"):
                    if cp == "C" and rn != "base":
                        continue
                    x = run_one(day, spec, cp, cm, lv, trg, float(r.vix_prev), hw)
                    rows.append(dict(variant=vid, run=rn, cp=cp, date=d, period=period, traded=x is not None,
                                     **({} if x is None else {k: x[k] for k in ("S0", "short_k", "credit",
                                        "mid_credit", "vix_entry", "max_loss", "reason", "exit_min", "pnl")})))
    t = pd.DataFrame(rows)
    t.to_pickle(os.path.join(HERE, f"trades_{period}.pkl"))
    print("saved", len(t), "rows for", len(days), "sessions")


if __name__ == "__main__":
    main()
