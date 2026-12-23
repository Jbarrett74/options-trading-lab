"""Signals for research batch 2026-12-23 (desk/specs/batch_2026-12-23.md). Dates and directions only, no trade results here.

Each function returns {signal session: +1 call or -1 put}. A signal uses data up to the close of its session, and the
trade enters at the next session's open. Run this file alone to count triggers in the design window.
"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.dirname(os.path.dirname(HERE)); REPO = os.path.dirname(os.path.dirname(LAB))
sys.path.insert(0, LAB)
import engine as E

START, END = pd.Timestamp("2005-01-03").date(), pd.Timestamp("2017-12-29").date()
D = E._daily("SPY"); D = D[~D.index.duplicated()].sort_index(); IX = np.array(D.index); C = D.close.astype(float); R = C.pct_change()


def _pick(up, dn=None):
    s = {d: 1 for d in IX[np.asarray(up, bool)]}
    if dn is not None: s.update({d: -1 for d in IX[np.asarray(dn, bool)]})
    return s


def _squeeze():
    g = pd.read_csv(os.path.join(LAB, "strategies", "gamma_late", "cache", "DIX.csv")); g["date"] = pd.to_datetime(g.date).dt.date
    return g.set_index("date").reindex(D.index)


def q1():  # dark-pool buying
    x = _squeeze().dix; return _pick(x >= x.shift(1).rolling(252, min_periods=126).quantile(0.90))


def q2():  # index gamma below zero, rebound after forced hedging
    return _pick(_squeeze().gex < 0)


def _tlt():
    f = os.path.join(LAB, "data", "cross_asset", "cross_asset_daily_2010_2017.csv.gz"); x = pd.read_csv(f)
    x["date"] = pd.to_datetime(x.date).dt.date; return x[x.symbol == "TLT"].set_index("date").close.reindex(D.index).astype(float)


def q3():  # month-end rebalancing, decided with 5 sessions left in the month, sold at the month's last close
    t = _tlt(); ym = np.array([d.year * 100 + d.month for d in IX]); s = {}
    for m in np.unique(ym):
        i = np.where(ym == m)[0]
        if len(i) < 15 or i[0] == 0 or m == ym[-1]: continue
        k, b = i[-6], i[0] - 1; gap = 100 * (C.iloc[k] / C.iloc[b] - t.iloc[k] / t.iloc[b])
        if np.isfinite(gap) and abs(gap) >= 3: s[IX[k]] = -1 if gap > 0 else 1
    return s


def q4():  # volatility-target funds buying back
    rv = R.rolling(20).std() * np.sqrt(252) * 100; return _pick((rv.shift(20) >= 16) & (rv <= 0.7 * rv.shift(20)))


def q5():  # squeeze, then a close outside the band
    m, sd = C.rolling(20).mean(), C.rolling(20).std(); w = 4 * sd / m; tight = w <= w.shift(1).rolling(252).quantile(0.10)
    near = tight.astype(float).shift(1).rolling(5).max() == 1; return _pick(near & (C > m + 2 * sd), near & (C < m - 2 * sd))


def q6():  # even weeks of the Fed meeting cycle: enter at the open of cycle day -1, 9, 19 or 29
    j = json.load(open(os.path.join(REPO, "data", "reference", "fomc_2005_2021.json"))); f = [x for v in j.values() if isinstance(v, (list, dict)) for x in v if isinstance(x, str) and len(x) == 10 and x[4] == "-"]
    pos = {d: i for i, d in enumerate(IX)}; F = sorted(pos[pd.Timestamp(x).date()] for x in f if pd.Timestamp(x).date() in pos); s = {}
    for a, b in zip(F, F[1:] + [10 ** 9]):
        for k in (-1, 9, 19, 29):
            i = a + k
            if (k == -1 or i + 5 <= b - 1) and 1 <= i < len(IX): s[IX[i - 1]] = 1
    return s


def q7():  # strong last half hour
    s = {}
    for d in IX:
        if not START <= d <= END: continue
        a, b = E.spot_at("SPY", d, "15:30"), float(D.loc[d, "close"])
        if a and np.isfinite(a) and abs(b / a - 1) >= 0.004 and abs(b / a - 1) < 0.05: s[d] = 1 if b > a else -1
    return s


def q8():  # pullback on shrinking volume
    v = D.volume.astype(float); return _pick((C <= 0.98 * C.rolling(20).max()) & (v.rolling(5).mean() <= 0.90 * v.rolling(50).mean()))


def q9():  # follow the day's move when returns have been trending, fade it when they have been reversing
    ac = R.rolling(60).corr(R.shift(1)); big = R.abs() >= 0.0075; f = np.sign(R) * np.where(ac >= 0.10, 1, np.where(ac <= -0.10, -1, 0))
    return _pick(big & (f > 0), big & (f < 0))


def q10():  # company buybacks: blackout starts mid-month before quarter end, window reopens after earnings
    s = {}
    for y in sorted({d.year for d in IX}):
        for mo, day, side in [(3, 16, -1), (6, 16, -1), (9, 16, -1), (12, 16, -1), (1, 26, 1), (4, 26, 1), (7, 26, 1), (10, 26, 1)]:
            i = np.searchsorted(IX, pd.Timestamp(year=y, month=mo, day=day).date())
            if 0 < i < len(IX): s[IX[i - 1]] = side
    return s


IDEAS = {"Q1": (q1, 12), "Q2": (q2, 5), "Q3": (q3, 4), "Q4": (q4, 12), "Q5": (q5, 12), "Q6": (q6, 5), "Q7": (q7, 5), "Q8": (q8, 12), "Q9": (q9, 5), "Q10": (q10, 12)}


def spaced(s, hold):
    """Signals left if every trade ran its full hold and only one is open at a time (a lower bound on the trade count)."""
    pos = {d: i for i, d in enumerate(IX)}; last, k = -1, 0
    for d in sorted(s):
        if pos[d] + 1 > last: k += 1; last = pos[d] + 1 + hold - 1
    return k


if __name__ == "__main__":
    print("SPY daily", IX[0], IX[-1], list(D.columns))
    for k, (f, h) in IDEAS.items():
        s = {d: v for d, v in f().items() if START <= d <= END}
        print(k, "hold", h, "| signal days", len(s), "calls", sum(v > 0 for v in s.values()), "puts", sum(v < 0 for v in s.values()), "| one at a time, at least", spaced(s, h), "| first", min(s) if s else None)
