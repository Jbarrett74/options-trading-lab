"""Shared helpers for the credit0dte family (SPY same-day 1-wide put credit spreads). Read-only research."""
import os, sys
import numpy as np
import pandas as pd
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, LAB)
import engine as E  # noqa: E402

PERIODS = {"design": (date(2005, 1, 1), date(2017, 12, 31)),
           "validation": (date(2018, 1, 1), date(2022, 12, 31)),
           "holdout": (date(2023, 1, 1), date(2026, 12, 31))}
FEE_RT_HOLD = 2 * E.FEE          # per share x100: entry fees only when settled ($0.08 per spread)
MAX_LOSS_CAP = 60.0
MIN_CREDIT = 0.41                # (1 - 0.41) * 100 + 0.16 = 59.16 <= 60; 0.40 gives 60.16


def period_of(d):
    for k, (a, b) in PERIODS.items():
        if a <= d <= b:
            return k
    return None


def daily_features():
    """Per-session features known BEFORE the session opens (no look-ahead)."""
    d = E._daily("SPY").copy()
    c = d.close
    sma = c.rolling(20).mean()
    above = c > sma                        # close above its SMA20 (completed sessions)
    d["sma20_above"] = above.shift(1).fillna(False).astype(bool)          # prior close above prior SMA20
    d["sma20_cross"] = (above.shift(1).fillna(False) & ~above.shift(2).fillna(True)).astype(bool)
    d["sma50_above"] = (c > c.rolling(50).mean()).shift(1).fillna(False).astype(bool)
    lr = np.log(c).diff()
    d["rv20"] = (lr.rolling(20).std() * np.sqrt(252) * 100).shift(1)   # prior 20 sessions, annualised, %
    d["vix_prev"] = [E.vix_prev(x) for x in d.index]
    d["vrp_ratio"] = d.vix_prev / d.rv20                                # stand-in for VIX3M/VIX (see md)
    d["event"] = [",".join(E.events(x)) for x in d.index]
    d["dow"] = [x.weekday() for x in d.index]
    return d


CACHE = os.path.join(HERE, "cache")


def _build_cache(path):
    """SPY regular-session bars with the 1-minute file read as US/Eastern WALL CLOCK.

    The file's timestamps are ET, not UTC as engine.py and backtests/spy_1min/fetch_data.sh assume: the bar
    stamped 09:30 opens at the official daily open in every year 2000-2026 (median error 0.000%), and the
    15:59 bar closes within about 0.01% of the official close from 2009 on. engine._build_intraday_cache
    converts them from UTC, which moves every bar 4-5 hours early (its "09:45" is really 13:45 or 14:45 ET and
    its session includes after-hours bars). Robinhood 5-minute bars (from 2026-04-10) are true UTC and are
    converted as the engine does."""
    from zoneinfo import ZoneInfo
    import gzip
    et = ZoneInfo("America/New_York")
    with gzip.open(E.MIN1_PATH, "rt") as f:
        m1 = pd.read_csv(f)
    ts = pd.to_datetime(m1.timestamp)                       # naive ET wall clock
    m1 = pd.DataFrame({"d": ts.dt.date, "m": ts.dt.hour * 60 + ts.dt.minute, "o": m1.open, "h": m1.high,
                       "l": m1.low, "c": m1.close, "res": 1}).drop_duplicates(["d", "m"])
    last1 = m1.d.max()
    m5 = pd.read_csv(os.path.join(E.DATA, "spy_5min.csv"))
    t5 = pd.to_datetime(m5.ts, utc=True).dt.tz_convert(et)
    m5 = pd.DataFrame({"d": t5.dt.date, "m": t5.dt.hour * 60 + t5.dt.minute, "o": m5.o, "h": m5.h, "l": m5.l,
                       "c": m5.c, "res": 5})
    x = pd.concat([m1, m5[m5.d > last1]])
    x = x[(x.m >= 570) & (x.m < 960)].sort_values(["d", "m"])
    os.makedirs(CACHE, exist_ok=True)
    np.savez_compressed(path, day=np.array([v.toordinal() for v in x.d], dtype=np.int32),
                        m=x.m.values.astype(np.int16), o=x.o.values, h=x.h.values, l=x.l.values, c=x.c.values,
                        res=x.res.values.astype(np.int8))


_IT = None


def intraday_table():
    """(arrays, index): arrays m,o,h,l,c,res; index date -> (start, end). Corrected ET timestamps."""
    global _IT
    if _IT is None:
        path = os.path.join(CACHE, "spy_intraday_et.npz")
        if not os.path.exists(path):
            _build_cache(path)
        z = np.load(path)
        a = {k: z[k] for k in z.files}
        day = a["day"]
        st = np.flatnonzero(np.r_[True, day[1:] != day[:-1]])
        en = np.r_[st[1:], len(day)]
        _IT = (a, {date.fromordinal(int(day[s])): (s, e) for s, e in zip(st, en)})
    return _IT


def price_at(a, idx, d, minute):
    """Open of the first bar starting at/after minute (engine convention). None if not found."""
    if d not in idx:
        return None
    s, e = idx[d]
    k = s + np.searchsorted(a["m"][s:e], minute)
    return float(a["o"][k]) if k < e else None


def em(S, vix, minute):
    """VIX-based expected move for the rest of the session (DEFAULT ours, tishan spec)."""
    left = max(960 - minute, 1)
    return S * vix / 100.0 * np.sqrt(left / (390.0 * 252.0))
