"""H2: turn of the month, 1-wide OTM bull call spread entered at the close of day -2, first Friday expiry on or
after day +3. Stages: python3 h2.py signal | option PERIOD | baselines."""
import os, sys
from datetime import date, timedelta
import numpy as np
import pandas as pd
from common import E, OUT, REF, period, sessions, close, summarize, tstat, DESIGN, VALID, HOLD

TICKERS = ("SPY", "IWM")
START = date(2010, 6, 1)


def expiry_for(d3):
    """First Friday (or holiday-shifted Thursday) on or after d3 that expiry_listed accepts."""
    s = set(sessions())
    f = d3
    while f.weekday() != 4:
        f += timedelta(days=1)
    for _ in range(4):
        e = f if f in s else (f - timedelta(days=1))
        if e >= d3 and e in s:
            return e
        f += timedelta(days=7)
    return None


def window_entries():
    ss = sessions()
    idx = E._session_index()
    out = []
    for i in range(1, len(ss) - 4):
        if ss[i].month != ss[i + 1].month:  # ss[i] = day -1
            d_entry, d3 = ss[i - 1], ss[i + 3]
            out.append((d_entry, d3))
    return out


def plan(t, d_entry, d3):
    if d_entry < START:
        return None
    e = expiry_for(d3)
    if e is None or e > sessions()[-1]:
        return None
    ok, _ = E.expiry_listed(t, d_entry, e)
    if not ok:
        return None
    n = E._session_index()[e] - E._session_index()[d_entry]
    if n > 8:
        return None
    return dict(ticker=t, entry=d_entry, d3=d3, expiry=e, n_sess=n)


def trade(x, side="C", cost_mult=1.0, strikes=None):
    t = x["ticker"]
    c0 = close(t, x["entry"])
    s = REF[t] / c0
    S0 = REF[t]
    v = E.vix(x["entry"])
    when = (x["entry"], "16:00")
    if strikes is None:
        k = np.floor(S0) + 1 if side == "C" else np.ceil(S0) - 1
        found = False
        for _ in range(11):
            legs = [(+1, k, "C"), (-1, k + 1, "C")] if side == "C" else [(+1, k, "P"), (-1, k - 1, "P")]
            p = E.price_spread(t, S0, legs, when, x["expiry"], vix=v, cost_mult=1.0)
            if p["entry"] * 100 + 0.16 <= 60:
                found = True
                break
            k = k + 1 if side == "C" else k - 1
        if not found:
            return None
    else:
        legs = strikes
    p = E.price_spread(t, S0, legs, when, x["expiry"], vix=v, cost_mult=cost_mult)
    fee = 0.04 * cost_mult * 2
    ST = close(t, x["expiry"]) * s
    val = E.settle_value(legs, ST)
    pnl_a = (val - p["entry"]) * 100 - fee
    if x["d3"] < x["expiry"]:
        S3 = close(t, x["d3"]) * s
        q = E.price_spread(t, S3, legs, (x["d3"], "16:00"), x["expiry"], vix=E.vix(x["d3"]), cost_mult=cost_mult)
        pnl_b = (q["exit"] - p["entry"]) * 100 - 2 * fee
    else:
        pnl_b = pnl_a
    return dict(legs=legs, K=legs[0][1], S0=S0, ST=ST, debit=p["entry"], mid=p["mid"],
                entry_cost=(p["entry"] - p["mid"]) * 100, max_loss=p["entry"] * 100 + 2 * fee,
                pnl_a=pnl_a, pnl_b=pnl_b, above=float(ST > legs[0][1] + 0.5) if side == "C" else float(ST < legs[0][1] - 0.5))


def build(entries, lo, hi, side="C"):
    rows = []
    for t in TICKERS:
        for d_entry, d3 in entries:
            if not (lo <= d_entry <= hi):
                continue
            x = plan(t, d_entry, d3)
            if x is None:
                continue
            tr = trade(x, side)
            if tr is None:
                continue
            tr15 = trade(x, side, 1.5, strikes=tr["legs"])
            rows.append(dict(x, **{k: v for k, v in tr.items() if k != "legs"}, pnl_a_x15=tr15["pnl_a"],
                             pnl_b_x15=tr15["pnl_b"], legs=str(tr["legs"])))
    return pd.DataFrame(rows)


def random_entries():
    """Every non-window close with the same horizon rule (d3 = 4 sessions after entry)."""
    ss = sessions()
    win = {d for d, _ in window_entries()}
    # exclude the whole window (day -2 .. day +3) from the random pool
    excl = set()
    for d, _ in window_entries():
        i = E._session_index()[d]
        excl.update(ss[i:i + 6])
    return [(ss[i], ss[i + 4]) for i in range(len(ss) - 4) if ss[i] not in excl]


def do_signal():
    lo, hi = START, DESIGN[1]
    w = build(window_entries(), lo, hi)
    w.to_csv(os.path.join(OUT, "h2_signal_window_design.csv"), index=False)
    r = build(random_entries(), lo, hi)
    r.to_csv(os.path.join(OUT, "h2_signal_random_design.csv"), index=False)
    lines = ["H2 signal stage, design 2010-06 to 2017-12. 'above' = expiry close above long strike + $0.50 (scaled path). "
             "Prob points needed = mean entry cost (in $ per $100 digital)."]
    for t in TICKERS:
        a, b = w[w.ticker == t], r[r.ticker == t]
        diff = (a.above.mean() - b.above.mean()) * 100
        lines.append(f"{t}: window n {len(a)} above {a.above.mean():.3f} (spread mid {a['mid'].mean():.3f}); random n {len(b)} "
                     f"above {b.above.mean():.3f} (mid {b['mid'].mean():.3f}); window minus random {diff:.1f} points; "
                     f"entry cost ${a.entry_cost.mean():.2f}; {'beats cost' if diff > a.entry_cost.mean() else 'below cost'}")
        lines.append(f"   mid-based edge: window (above - mid)x100 = {(a.above - a['mid']).mean() * 100:.2f}, "
                     f"random = {(b.above - b['mid']).mean() * 100:.2f}")
    txt = "\n".join(lines)
    open(os.path.join(OUT, "h2_signal_design.txt"), "w").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    if sys.argv[1] == "signal":
        do_signal()
