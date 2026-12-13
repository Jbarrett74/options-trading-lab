"""Shared data + indicator code for the saty family (prsdro/spy signals). Read-only research, no broker calls.

IMPORTANT data note (found 2026-12-13): the timestamps in backtests/spy_1min/data/candles_1m.csv.gz are US/Eastern
wall-clock time, NOT UTC. Evidence: the 09:30 bar's open equals the official daily open (e.g. 2015-03-02 210.78,
2015-06-01 211.94, 2024-03-05 510.24), heavy volume starts at 09:30 and the file runs 04:00-20:00. engine.py's
_build_intraday_cache converts them as UTC, which shifts every pre-2026-04-10 session by 4-5 hours. This module
therefore loads the 1-minute file itself (as ET) and uses engine.py ONLY for option pricing (price_spread, vix_est,
expiry_listed), never for intraday SPY prices.
"""
from __future__ import annotations

import os
import sys
from datetime import date

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "desk", "lab"))
import engine as E  # noqa: E402

MIN1 = os.path.join(REPO, "backtests", "spy_1min", "data", "candles_1m.csv.gz")
CACHE = os.path.join(HERE, "cache")  # gitignored by desk/lab/.gitignore pattern "cache/"
OPEN_M, CLOSE_M = 570, 960

DESIGN = (date(2005, 1, 1), date(2017, 12, 31))
VALID = (date(2018, 1, 1), date(2022, 12, 31))
HOLD = (date(2023, 1, 1), date(2026, 12, 31))


def period(d):
    if d <= DESIGN[1]:
        return "design" if d >= DESIGN[0] else "pre"
    if d <= VALID[1]:
        return "validation"
    return "holdout"


def load_minutes():
    """Regular-session 1-minute bars, ET. Returns dict of arrays + {date: (start, end)} index."""
    path = os.path.join(CACHE, "spy_1m_et.npz")
    if not os.path.exists(path):
        os.makedirs(CACHE, exist_ok=True)
        df = pd.read_csv(MIN1)
        ts = pd.to_datetime(df.timestamp, format="%Y-%m-%d %H:%M:%S")
        m = (ts.dt.hour * 60 + ts.dt.minute).values
        keep = (m >= OPEN_M) & (m < CLOSE_M)
        df = pd.DataFrame({"day": ts.dt.date.map(date.toordinal).values[keep], "m": m[keep],
                           "o": df.open.values[keep], "h": df.high.values[keep], "l": df.low.values[keep],
                           "c": df.close.values[keep]})
        df = df.drop_duplicates(["day", "m"]).sort_values(["day", "m"])
        np.savez_compressed(path, **{k: df[k].values for k in df.columns})
    z = np.load(path)
    a = {k: z[k] for k in z.files}
    day = a["day"]
    st = np.flatnonzero(np.r_[True, day[1:] != day[:-1]])
    en = np.r_[st[1:], len(day)]
    idx = {date.fromordinal(int(day[s])): (int(s), int(e)) for s, e in zip(st, en)}
    return a, idx


def daily_levels(a, idx):
    """Daily RTH table built from the 1-minute bars themselves (consistent with the intraday path; the daily file
    disagrees with the 1-minute data by >0.2% on many 2000-2010 days, source of truth not found): open, high, low,
    close (last 1-minute close), ATR14 (Wilder) known at the prior close, prior close, next 1-3 closes."""
    ds = sorted(idx)
    rows = []
    for d in ds:
        s, e = idx[d]
        rows.append((d, a["o"][s], a["h"][s:e].max(), a["l"][s:e].min(), a["c"][e - 1]))
    d = pd.DataFrame(rows, columns=["date", "open", "high", "low", "close"]).set_index("date")
    pc = d.close.shift(1)
    tr = np.maximum(d.high - d.low, np.maximum((d.high - pc).abs(), (d.low - pc).abs()))
    tr.iloc[0] = d.high.iloc[0] - d.low.iloc[0]
    atr = tr.ewm(alpha=1 / 14, adjust=False).mean()
    d["atr_prev"] = atr.shift(1)  # ATR through the previous session: known before today's open
    d["pc"] = pc
    for k in (1, 2, 3):
        d[f"close_n{k}"] = d.close.shift(-k)
    return d


def vix_est(d, spot, pc):
    """Engine's no-look-ahead VIX estimate, but scaled by the move since OUR prior close (1-minute data)."""
    v0 = E.vix_prev(d)
    if v0 is None:
        return None
    return v0 * (spot / pc) ** E.params()["beta_vix"]


def resample(a, idx, minutes):
    """Bars of `minutes` length anchored at 09:30, across all days in order. Returns DataFrame with
    day, start, end (minute of day, end = start+minutes capped at 960), o, h, l, c."""
    out = []
    for d in sorted(idx):
        s, e = idx[d]
        m = a["m"][s:e]
        b = (m - OPEN_M) // minutes
        brk = np.flatnonzero(np.r_[True, b[1:] != b[:-1]])
        ends = np.r_[brk[1:], len(m)]
        o = a["o"][s:e][brk]
        c = a["c"][s:e][ends - 1]
        h = np.maximum.reduceat(a["h"][s:e], brk)
        l = np.minimum.reduceat(a["l"][s:e], brk)
        start = OPEN_M + b[brk] * minutes
        out.append(pd.DataFrame({"day": d, "start": start, "end": np.minimum(start + minutes, CLOSE_M),
                                 "o": o, "h": h, "l": l, "c": c}))
    return pd.concat(out, ignore_index=True)


def add_po(bars):
    """Saty Phase Oscillator on a bar series (continuous across days): EMA21, ATR14 (Wilder), PO = EMA3 of
    ((close - EMA21) / (3 * ATR14)) * 100. Also EMA48 and the compression tracker (see compression())."""
    c = bars.c
    ema21 = c.ewm(span=21, adjust=False).mean()
    ema48 = c.ewm(span=48, adjust=False).mean()
    pcl = c.shift(1)
    tr = np.maximum(bars.h - bars.l, np.maximum((bars.h - pcl).abs(), (bars.l - pcl).abs()))
    atr = tr.ewm(alpha=1 / 14, adjust=False).mean()
    raw = (c - ema21) / (3 * atr) * 100
    bars = bars.copy()
    bars["ema21"], bars["ema48"], bars["atr"] = ema21, ema48, atr
    bars["po"] = raw.ewm(span=3, adjust=False).mean()
    bars["comp"] = compression(c, ema21, atr)
    return bars


def compression(c, ema21, atr):
    """Compression tracker, OUR reconstruction of the Saty PO 'compression' (the spec does not define it):
    Bollinger offset 2*stdev21 vs 2.0*ATR14 (compression) and 1.854*ATR14 (expansion zone). Compressed when the
    band is inside 2 ATR, unless the band is widening AND already outside 1.854 ATR. [Uncertain] that this matches
    the source exactly."""
    sd = c.rolling(21).std(ddof=0)
    comp_val = 2 * sd - 2 * atr          # <= 0 means compressed
    exp_val = 2 * sd - 1.854 * atr       # > 0 means in expansion zone
    expanding = comp_val.shift(1) <= comp_val
    tracker = np.where(expanding & (exp_val > 0), False, comp_val <= 0)
    return pd.Series(tracker, index=c.index)
