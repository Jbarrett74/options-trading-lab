"""Base-trade P&L for the regime-gate study (family "regime"). Read-only research; no broker calls.

Three plain base trades, one per eligible SPY session, priced with desk/lab/engine.py (calibrated model,
conservative fills = buy at modeled ask, sell at modeled bid, $0.04 per contract per leg each way):
  put_debit  : buy K put / sell K-1 put, K = round(SPY at 10:15 ET). Expiry = first listed expiry on or after
               the 5th session after entry. Exit at 15:55 ET of session +5 (modeled bid/ask), or settle at the
               close if that session is the expiry.
  call_debit : buy K call / sell K+1 call, same timing.
  put_credit0: 0DTE, sell K put / buy K-1 put at 10:15 ET, only on days with a listed same-day expiry
               (engine.expiry_listed, approximate), settle at intrinsic on the close.
  call_credit0: mirror of put_credit0 (sell K call / buy K+1 call). Used ONLY as the random-direction
               baseline for put_credit0 (coin flip between the two); not a base trade.
Entry 10:15 ET on day d; gates use data available before 10:00 ET on d (see gates.py), so no look-ahead.
Output: desk/lab/strategies/regime/base_trades.csv (one row per date x trade x cost_mult).
"""
import os
import sys
from datetime import timedelta

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))  # desk/lab
import engine as E  # noqa: E402

ENTRY = "10:15"
HOLD = 5
START = pd.Timestamp("2005-01-10").date()


def first_expiry_on_or_after(d, target):
    for k in range(0, 45):
        e = target + timedelta(days=k)
        if e.weekday() >= 5:
            continue
        ok, _ = E.expiry_listed("SPY", d, e)
        if ok and e in E._session_index():
            return e
    return None


def run_vertical(d, S0, legs, expiry, exit_d, cm):
    fee_open = E.FEE * cm * len(legs)
    p0 = E.price_spread("SPY", S0, legs, (d, ENTRY), expiry, None, cm)
    lo, _ = E._payoff_bounds(legs)
    max_loss = (p0["entry"] - lo) * 100 + 2 * fee_open
    if exit_d == expiry:
        ST = float(E._daily("SPY").loc[expiry, "close"])
        val = E.settle_value(legs, ST)
        pnl = (val - p0["entry"]) * 100 - fee_open
    else:
        b = E.intraday(exit_d)
        if b is not None and len(b):
            end_m = b.m.values + b.res.values  # bar close times, as in engine._mark_path
            k = np.flatnonzero(end_m <= 955)[-1]
            S1 = float(b.c.values[k])
            when = (exit_d, f"{end_m[k] // 60:02d}:{end_m[k] % 60:02d}")
        else:
            S1 = float(E._daily("SPY").loc[exit_d, "close"])
            when = (exit_d, "15:59")
        p1 = E.price_spread("SPY", S1, legs, when, expiry, None, cm)
        pnl = (p1["exit"] - p0["entry"]) * 100 - 2 * fee_open
    return dict(entry_cost=p0["entry"], entry_mid=p0["mid"], max_loss=max_loss, pnl=pnl)


def main():
    days = E.load_days("SPY", ENTRY)
    sess = list(days.index)
    rows = []
    for i, d in enumerate(sess):
        if d < START or i + HOLD >= len(sess):
            continue
        r = days.loc[d]
        if not r.has_intraday or not np.isfinite(r.entry):
            continue
        S0 = float(r.entry)
        K = float(round(S0))
        exit_d = sess[i + HOLD]
        exp5 = first_expiry_on_or_after(d, exit_d)
        for cm in (1.0, 1.5):
            if exp5 is not None:
                for name, legs in (("put_debit", [(+1, K, "P"), (-1, K - 1, "P")]),
                                   ("call_debit", [(+1, K, "C"), (-1, K + 1, "C")])):
                    o = run_vertical(d, S0, legs, exp5, exit_d, cm)
                    rows.append(dict(date=d, trade=name, cost_mult=cm, spot=S0, strike=K, expiry=exp5,
                                     exit_date=exit_d, overlap=HOLD, **o))
            ok, _ = E.expiry_listed("SPY", d, d)
            if ok:
                for name, legs in (("put_credit0", [(-1, K, "P"), (+1, K - 1, "P")]),
                                   ("call_credit0", [(-1, K, "C"), (+1, K + 1, "C")])):
                    o = run_vertical(d, S0, legs, d, d, cm)
                    rows.append(dict(date=d, trade=name, cost_mult=cm, spot=S0, strike=K, expiry=d,
                                     exit_date=d, overlap=1, **o))
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(HERE, "base_trades.csv"), index=False, float_format="%.4f")
    print(len(out), "rows")


if __name__ == "__main__":
    main()
