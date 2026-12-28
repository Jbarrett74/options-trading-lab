"""desk/specs/odds_clock_2026-12-28.md: how much of a market day does a day without a session count for an option's price?
    python3 clock.py      the weight w for each of the three groups, and the gap that is left with the one chosen"""
import numpy as np, pandas as pd
from scipy.optimize import brentq
import weekend as W

OPEN = np.array(sorted(W.FUNDS["SPY"].index))
FUTURE = [str(d.date()) for d in pd.bdate_range("2026-12-14", "2027-01-31") if str(d.date()) not in ("2026-12-25", "2027-01-01", "2027-01-18")]
OPEN = np.array(sorted({*OPEN, "2011-01-03", *FUTURE}))


def left(d, expiry, w):
    """Years from the close of d to the close of the expiry day, market days counting 1 and the others w."""
    days = W.days(d, expiry); s = np.searchsorted(OPEN, expiry.to_numpy(str), side="right") - np.searchsorted(OPEN, d.to_numpy(str), side="right"); return (s + w * (days - s)) / (252 + 113 * w)


def gap(b, w, pair):
    """Real minus priced over a step, weekend against weeknight, in percent of the price at the start. w None: calendar days, as the tool did."""
    t0, t1 = (b["T0"] / 365, b["T1"] / 365) if w is None else (left(b.d0, b.expiry, w), left(b.date, b.expiry, w)); k = b.strike.to_numpy(float)
    if pair:
        s0, s1, p0, p1 = k + b.call0 - b.put0, k + b.call - b.put, b.call0 + b.put0, b.call + b.put; v = W.fit(b.call0.to_numpy(), s0.to_numpy(), k, np.asarray(t0), np.ones(len(b))); model = W.bs(s1, k, t1, v, 1)[0] + W.bs(s1, k, t1, v, -1)[0]
    else:
        p0, p1 = b.close0, b.close; v = W.fit(p0.to_numpy(), b.s0.to_numpy(), k, np.asarray(t0), b.cp.to_numpy()); model = W.bs(b.s1, k, t1, v, b.cp)[0]
    return W.compare(b.assign(gap=100 * (p1 - model) / p0), "gap")


if __name__ == "__main__":
    b, s = W.funds(), W.stocks(); G = {"index funds 2018 to 2021": (b[(b.date >= "2018") & (b.date < W.HALF)], False), "index funds 2022 to 2026": (b[b.date >= W.HALF], False), "large stocks 2025 and 2026": (s, True)}
    own = {}
    for n, (x, pair) in G.items():
        old, zero, one = gap(x, None, pair), gap(x, 0, pair), gap(x, 1, pair)
        own[n] = brentq(lambda w: gap(x, w, pair)[0], 0, 1, xtol=.001) if zero[0] * one[0] < 0 else (0.0 if abs(zero[0]) < abs(one[0]) else 1.0)
        print(f"{n:28s} calendar days: gap {old[0]:+6.2f} points, t {old[1]:+6.2f} | w 0: {zero[0]:+6.2f}, t {zero[1]:+.2f} | w 1: {one[0]:+6.2f} | own w {own[n]:.2f}")
    w = round(sorted(own.values())[1], 1); print("the middle one, rounded:", w)
    for n, (x, pair) in G.items():
        old, new = gap(x, None, pair), gap(x, w, pair); print(f"{n:28s} gap {old[0]:+6.2f} -> {new[0]:+6.2f} points, t {new[1]:+.2f}, weekend {new[2]:+.2f}, weeknight {new[3]:+.2f}, shrinks by {100 * (1 - abs(new[0]) / abs(old[0])):.0f}%")
