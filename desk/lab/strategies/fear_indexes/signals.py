"""Signals for desk/specs/fear_indexes_2026-12-28.md: Cboe's other fear indexes. Dates and directions only, no trade results here.

Each function returns {signal session: +1 call or -1 put}. A signal uses index closes of its own session (4:15pm ET), and the
trade enters at the next session's open. Run this file alone to count triggers in the design window.
indexes.csv.gz: closes from https://cdn.cboe.com/api/global/us_indices/daily_prices/<name>_History.csv, pulled 2026-12-28.
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, LAB)
import engine as E

day = lambda s: pd.Timestamp(s).date()
START, END = day("2005-01-03"), day("2017-12-29")
D = E._daily("SPY"); D = D[~D.index.duplicated()].sort_index(); IX = np.array(D.index)
X = pd.read_csv(os.path.join(HERE, "indexes.csv.gz")); X["date"] = pd.to_datetime(X.date).dt.date; X = X.set_index("date").reindex(D.index)
X.loc[X.index < day("2007-01-01"), "VVIX"] = np.nan            # 2006 has gaps and three broken values (15.71, 57.01, 36.14)


def _pct(x, q):
    """Percentile of the 252 sessions before today (at least 126 of them), so today is never in its own yardstick."""
    return x.shift(1).rolling(252, min_periods=126).quantile(q)


def _pick(m, side): return {d: side for d in IX[np.asarray(m, bool)]}


def f1():  # the panic ends: VIX closes under VIX3M, the session before it closed at or above it
    k = X.VIX / X.VIX3M; return _pick((k < 1) & (k.shift(1) >= 1), 1)


def f2():  # crash insurance is dear: SKEW in the top tenth of its past year
    return _pick(X.SKEW >= _pct(X.SKEW, .9), -1)


def f3():  # nervous underneath: VVIX in the top fifth of its past year while VIX is at or under its own median
    return _pick((X.VVIX >= _pct(X.VVIX, .8)) & (X.VIX <= _pct(X.VIX, .5)), -1)


def f4():  # stocks priced as if each goes its own way: 3-month implied correlation in the lowest tenth of its past year, VIX not in its own
    return _pick((X.COR3M <= _pct(X.COR3M, .1)) & (X.VIX > _pct(X.VIX, .1)), -1)


def f5():  # a scare about the next days only: VIX9D over VIX in the top tenth of its past year while VIX is under VIX3M
    k = X.VIX9D / X.VIX; return _pick((k >= _pct(k, .9)) & (X.VIX < X.VIX3M), 1)


IDEAS = {"F1": (f1, 12), "F2": (f2, 12), "F3": (f3, 5), "F4": (f4, 12), "F5": (f5, 5)}

if __name__ == "__main__":
    for k, (f, h) in IDEAS.items():
        s = [d for d in f() if START <= d <= END]; pos = {d: i for i, d in enumerate(IX)}; free, n = -1, 0
        for d in s:
            if pos[d] + 1 >= free: n += 1; free = pos[d] + 1 + h
        print(k, "signal days", len(s), "first", s[0], "last", s[-1], "| at least", n, "trades of", h, "sessions |", {y: sum(d.year == y for d in s) for y in range(2005, 2018)})
