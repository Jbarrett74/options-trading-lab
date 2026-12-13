"""Signal stage (model-free, design period 2005-2017 only, per PREREG).

For each entry time and short-strike rule: chance SPY closes below the short strike, chance it closes below
the long strike, mean intrinsic loss of the $1-wide put spread at the close, and the break-even credit
(mean loss + $0.0008/share entry fees, settled at the close, no exit fee).
Part 2 compares a scale-free version (width = spot/740, i.e. $1 at today's prices, VIX 17-23 days) with the
real 0DTE credits in the calibration quotes (paper_trading/gex files 11-11, 11-13, 12-01).

Run: python3 desk/lab/strategies/credit0dte/signal_stage.py
Outputs: signal_grid.csv, signal_vs_real.csv in this folder.
"""
import numpy as np
import pandas as pd
from common import E, HERE, PERIODS, daily_features, intraday_table, price_at, em
import os

TIMES = {"09:45": 585, "10:15": 615, "10:30": 630, "11:00": 660, "13:00": 780}
RULES = ["itm1", "atm", "em0.25", "em0.5", "em0.84", "em1.0", "em1.25", "pct0.5", "pct1.0"]


def strike(rule, S, vix, minute):
    if rule == "itm1":
        return float(np.floor(S) + 1)
    if rule == "atm":
        return float(np.floor(S))
    if rule.startswith("em"):
        return float(np.floor(S - float(rule[2:]) * em(S, vix, minute)))
    if rule.startswith("pct"):
        return float(np.floor(S * (1 - float(rule[3:]) / 100)))


def main():
    f = daily_features()
    a, idx = intraday_table()
    d0, d1 = PERIODS["design"]
    rows = []
    for d in f.index:
        if not (d0 <= d <= d1) or d not in idx or pd.isna(f.loc[d, "vix_prev"]):
            continue
        s, e = idx[d]
        if a["res"][s] != 1:
            continue
        ST = float(f.loc[d, "close"])
        m, lo = a["m"][s:e], a["l"][s:e]
        for tn, tm in TIMES.items():
            S0 = price_at(a, idx, d, tm)
            if S0 is None:
                continue
            k0 = np.searchsorted(m, tm)
            low_after = float(lo[k0:].min()) if k0 < len(lo) else np.nan
            v = float(f.loc[d, "vix_prev"])
            for r in RULES:
                K = strike(r, S0, v, tm)
                rows.append(dict(date=d, time=tn, rule=r, S0=S0, K=K, dist_pct=100 * (K - S0) / S0,
                                 vix=v, sma=bool(f.loc[d, "sma20_above"]), cross=bool(f.loc[d, "sma20_cross"]),
                                 mwf=f.loc[d, "dow"] in (0, 2, 4), vrp=f.loc[d, "vrp_ratio"],
                                 breach=ST < K, full=ST < K - 1, touch=low_after < K,
                                 loss=float(np.clip(K - ST, 0, 1))))
    t = pd.DataFrame(rows)
    groups = {"all": t.index == t.index,
              "sma20_above": t.sma,
              "sma20_cross": t.cross,
              "harun_gates": t.mwf & (t.vix >= 15) & (t.vix <= 22) & (t.vrp >= 1.05)}
    out = []
    for gname, mask in groups.items():
        g = t[mask]
        for (tn, r), x in g.groupby(["time", "rule"]):
            out.append(dict(group=gname, time=tn, rule=r, n=len(x), median_dist_pct=round(x.dist_pct.median(), 3),
                            p_close_below_short=round(x.breach.mean(), 4), p_close_below_long=round(x.full.mean(), 4),
                            p_touch_short=round(x.touch.mean(), 4), mean_loss=round(x.loss.mean(), 4),
                            breakeven_credit=round(x.loss.mean() + 0.0008, 4),
                            se_loss=round(x.loss.std() / np.sqrt(len(x)), 4)))
    out = pd.DataFrame(out)
    out.to_csv(os.path.join(HERE, "signal_grid.csv"), index=False)
    pd.set_option("display.width", 200)
    print(out[out.group.isin(["all", "sma20_above"])].to_string(index=False))
    print(out[out.group.isin(["sma20_cross", "harun_gates"]) & out.rule.isin(["itm1", "atm", "em0.84", "em1.0"])].to_string(index=False))

    # ---- part 2: scale-free comparison with real 0DTE quotes (snapshot times and VIX near the real days)
    real = pd.read_csv(os.path.join(os.path.dirname(HERE), "..", "data", "calib_quotes.csv"))
    real = real[(real.dte == 0) & (real.ticker == "SPY") & (real.cp == "P") & real.source.str.startswith("gex")]
    rq = []
    for qt, g in real.groupby("qtime"):
        g = g.set_index("K").sort_index()
        S = g.spot.iloc[0]
        for K in g.index:
            if K - 1 in g.index and -1.6 < 100 * (K - S) / S < 0.35:
                a1, b1 = g.loc[K], g.loc[K - 1]
                rq.append(dict(qtime=qt, spot=S, dist_pct=100 * (K - S) / S, real_nat=a1.bid - b1.ask,
                               real_mid=a1.mid - b1.mid, model_nat=a1.model_bid - b1.model_ask,
                               model_mid=a1.model_mid - b1.model_mid))
    rq = pd.DataFrame(rq)
    comp = []
    for qt, g in rq.groupby("qtime"):
        hhmm = qt[11:16]
        tm = int(hhmm[:2]) * 60 + int(hhmm[3:])
        # design-period days with VIX_prev 17-23, entry at the same clock time
        sub = []
        for d in f.index:
            if not (d0 <= d <= d1) or d not in idx:
                continue
            v = f.loc[d, "vix_prev"]
            if not (17 <= v <= 23):
                continue
            S0 = price_at(a, idx, d, tm)
            if S0 is None:
                continue
            sub.append((S0, float(f.loc[d, "close"])))
        sub = np.array(sub)
        for _, r in g.iterrows():
            K = sub[:, 0] * (1 + r.dist_pct / 100)
            w = sub[:, 0] / r.spot          # $1 at the real day's spot, scaled to each day's price
            loss = np.clip(K - sub[:, 1], 0, w) / w
            comp.append(dict(qtime=qt, dist_pct=round(r.dist_pct, 2), n_hist=len(sub),
                             hist_p_breach=round(float((sub[:, 1] < K).mean()), 3),
                             breakeven_credit=round(float(loss.mean()) + 0.0008, 3),
                             real_nat=round(r.real_nat, 3), real_mid=round(r.real_mid, 3),
                             model_nat=round(r.model_nat, 3), model_mid=round(r.model_mid, 3)))
    comp = pd.DataFrame(comp)
    comp["real_nat_minus_be"] = (comp.real_nat - comp.breakeven_credit).round(3)
    comp.to_csv(os.path.join(HERE, "signal_vs_real.csv"), index=False)
    print(comp.to_string(index=False))


if __name__ == "__main__":
    main()
