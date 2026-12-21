"""Re-check $1-wide SPY call spreads (exp 2027-01-08) for the December-expiration-to-early-January window.

In-sample look, NOT a PREREG pass. Same idea as jan_window_pick.py, but it takes live quotes, starts from
the Monday after December expiration, and also prices the exit the way the plan sells it: on the 4th
January session (Thu 1/7/2027), one day before expiry, instead of assuming expiry value.

Run from the repo root (quotes are strike:bid/ask):
  python3 desk/lab/strategies/v2designs/jan_window_check.py --spot 730.62 --iv 13.1 \
      733:8.02/8.07 734:7.45/7.51 735:6.89/6.95

Columns
- mid / natural: cost at mid, and paying the ask while receiving the bid
- max loss: natural cost plus $0.08 entry fees (the user's hard limit is $60 per trade)
- odds priced in: roughly the mid cost of a $1-wide spread
- paid: years out of 26 that end above breakeven at the 4th January session
- expiry-value P&L: spread worth 0 to 1 at that close (the method used on 12/21)
- sold 1/7 P&L: spread priced with one day left at --exit-iv, less --exit-cost dollars to cross the quote
- fair cost: the debit at which the sold-1/7 average is zero
- held to 1/8: real expiry value at the 5th January session, through the jobs report, entry fees only
Raw uses each year's actual move. Scaled multiplies it by (implied vol now / VIX then).
"""
import argparse
import math

import numpy as np
import pandas as pd

ENTRY_FEES, ROUND_TRIP_FEES = 0.08, 0.16


def third_friday(y):
    f = pd.Timestamp(y, 12, 1)
    return f + pd.Timedelta(days=(4 - f.weekday()) % 7 + 14)


def window_returns(start_session, iv_now):
    """Close of the start_session-th session after December expiration to the close of the 4th January session."""
    c = pd.read_csv("desk/lab/data/spy_daily.csv", parse_dates=["date"]).set_index("date").sort_index().close
    vix = pd.read_csv("backtests/vrp_study/prices_spy_vix.csv", parse_dates=["date"]).set_index("date").sort_index()["vix"]
    D = c.index
    rows = []
    for y in range(2000, 2026):
        s = D[D > third_friday(y)][start_session - 1]
        j4, j5 = D[D.year == y + 1][3], D[D.year == y + 1][4]
        rows.append(dict(year=y, r=c[j4] / c[s] - 1, r5=c[j5] / c[s] - 1, vix=vix.asof(s)))
    h = pd.DataFrame(rows).set_index("year")
    h["scaled"] = h.r * iv_now / h.vix
    h["scaled5"] = h.r5 * iv_now / h.vix
    return h


def bs_call(S, K, vol, T):
    d1 = (np.log(S / K) + 0.5 * vol * vol * T) / (vol * math.sqrt(T))
    N = np.vectorize(lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2))))
    return S * N(d1) - K * N(d1 - vol * math.sqrt(T))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("quotes", nargs="+", help="strike:bid/ask for consecutive $1 strikes")
    ap.add_argument("--spot", type=float, required=True)
    ap.add_argument("--iv", type=float, required=True, help="near-ATM implied vol of the 1/8 calls, in percent")
    ap.add_argument("--exit-iv", type=float, default=16.0, help="implied vol on 1/7, the day before the jobs report")
    ap.add_argument("--exit-cost", type=float, default=3.0, help="dollars lost crossing the quote on the way out")
    ap.add_argument("--start-session", type=int, default=1, help="1 = Monday after December expiration")
    a = ap.parse_args()
    q = {}
    for t in a.quotes:
        k, ba = t.split(":")
        q[int(k)] = tuple(float(x) for x in ba.split("/"))
    h = window_returns(a.start_session, a.iv)
    print("window: session %d after Dec expiration to the 4th Jan session, 2000-2025: up %d of %d, mean %+.2f%%, median %+.2f%%"
          % (a.start_session, (h.r > 0).sum(), len(h), h.r.mean() * 100, h.r.median() * 100))
    print("spread    mid/natural  max loss  paid raw/scaled | expiry-value avg at mid raw/scaled, at natural scaled | "
          "sold 1/7 avg at mid raw/scaled (halves raw) | fair cost raw/scaled | held to 1/8 avg at mid raw/scaled")
    for k in sorted(q):
        if k + 1 not in q:
            continue
        mid = sum(q[k]) / 2 - sum(q[k + 1]) / 2
        nat = q[k][1] - q[k + 1][0]
        exp_avg, sold, fair, paid = {}, {}, {}, {}
        for col in ("r", "scaled"):
            ST = a.spot * (1 + h[col])
            v_exp = np.clip(ST - k, 0, 1)
            v_sold = pd.Series(bs_call(ST.values, k, a.exit_iv / 100, 1 / 252) - bs_call(ST.values, k + 1, a.exit_iv / 100, 1 / 252), h.index)
            paid[col] = int((ST > k + mid).sum())
            exp_avg[col] = 100 * (v_exp.mean() - mid) - ROUND_TRIP_FEES
            sold[col] = 100 * (v_sold - mid) - ROUND_TRIP_FEES - a.exit_cost
            fair[col] = v_sold.mean() - (ROUND_TRIP_FEES + a.exit_cost) / 100
            if col == "scaled":
                exp_nat = 100 * (v_exp.mean() - nat) - ROUND_TRIP_FEES
        s = sold["r"]
        held = [100 * (np.clip(a.spot * (1 + h[x]) - k, 0, 1).mean() - mid) - ENTRY_FEES for x in ("r5", "scaled5")]
        print(f"{k}/{k+1}  {mid:.3f}/{nat:.2f}  ${100*nat+ENTRY_FEES:6.2f}  {paid['r']}/26 {paid['scaled']}/26 | "
              f"{exp_avg['r']:+6.2f} {exp_avg['scaled']:+6.2f} {exp_nat:+6.2f} | "
              f"{s.mean():+6.2f} {sold['scaled'].mean():+6.2f} ({s[s.index <= 2012].mean():+.2f}, {s[s.index > 2012].mean():+.2f}) | "
              f"{fair['r']:.2f} {fair['scaled']:.2f} | {held[0]:+6.2f} {held[1]:+6.2f}")


if __name__ == "__main__":
    main()
