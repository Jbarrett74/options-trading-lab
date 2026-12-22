"""Loader for the gamma_late family: SPY day x minute matrices plus the daily dealer-gamma history.

SPY 1-minute file: US/Eastern wall-clock, stored newest first until October 2025, so it is sorted here.
From 2026-04-10 on only Robinhood 5-minute bars exist (UTC). They are placed on the first minute of each bar.
Gamma: SqueezeMetrics daily file, mirrored at github.com/caribbel/DIX (fetch_gamma.sh). Row d is computed from
session d and is public that evening or early the next morning, so a rule on session t may use row t-1 only.
"""
import gzip, os
from datetime import date
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
MIN1 = os.path.join(REPO, "backtests", "spy_1min", "data", "candles_1m.csv.gz")
MIN5 = os.path.join(REPO, "desk", "lab", "data", "spy_5min.csv")
DAILY = os.path.join(REPO, "desk", "lab", "data", "spy_daily.csv")
GAMMA = os.path.join(HERE, "cache", "DIX.csv")
CACHE = os.path.join(HERE, "cache", "spy_matrix.npz")
START = "2011-01-01"
OPEN, N = 570, 390


def _build():
    with gzip.open(MIN1, "rt") as f:
        a = pd.read_csv(f)
    a = a[a.timestamp >= START]
    ts = pd.to_datetime(a.timestamp)
    a = pd.DataFrame(dict(d=ts.dt.strftime("%Y-%m-%d"), m=ts.dt.hour * 60 + ts.dt.minute - OPEN, o=a.open, h=a.high,
                          l=a.low, c=a.close, v=a.volume, res=1))
    b = pd.read_csv(MIN5)
    ts = pd.to_datetime(b.ts, utc=True).dt.tz_convert("America/New_York")
    b = pd.DataFrame(dict(d=ts.dt.strftime("%Y-%m-%d"), m=ts.dt.hour * 60 + ts.dt.minute - OPEN, o=b.o, h=b.h, l=b.l,
                          c=b.c, v=b.v, res=5))
    a = pd.concat([a, b[b.d > a.d.max()]])
    a = a[(a.m >= 0) & (a.m < N)].drop_duplicates(["d", "m"]).sort_values(["d", "m"])
    days = np.array(sorted(a.d.unique()))
    i = np.searchsorted(days, a.d.values)
    out = {"days": days, "res": np.zeros(len(days), np.int8)}
    out["res"][i] = a.res.values
    for k in "ohlcv":
        m = np.full((len(days), N), np.nan)
        m[i, a.m.values] = a[k].values
        out[k] = m
    np.savez_compressed(CACHE, **out)


def load():
    if not os.path.exists(CACHE):
        _build()
    z = np.load(CACHE)
    return {k: z[k] for k in z.files}


def daily():
    d = pd.read_csv(DAILY)[["date", "open", "close"]]
    d["prev_close"] = d.close.shift(1)
    return d.set_index("date")


def gamma():
    """gex and gex_prev etc. indexed by session. Columns used by rules on session t come from row t-1."""
    g = pd.read_csv(GAMMA).rename(columns={"price": "spx"}).set_index("date")
    g["pct20"] = g.gex.rolling(252, min_periods=60).quantile(0.20)
    g["low20"] = g.gex <= g.pct20
    out = pd.DataFrame(index=g.index)
    out["gex_prev"], out["low20_prev"] = g.gex.shift(1), g.low20.shift(1)
    out["dix_prev"] = g.dix.shift(1)
    out.loc[g.pct20.shift(1).isna(), "low20_prev"] = np.nan
    return out


def at_open(z, minute):
    """First traded price at or after 9:30 + minute (open of that bar, or of the next bar within 5 minutes)."""
    o = z["o"][:, minute:minute + 5]
    k = np.argmax(~np.isnan(o), axis=1)
    p = o[np.arange(len(o)), k]
    return p


def last_close(z, upto=N):
    """Close of the last bar that starts before minute `upto`, and the minute it starts."""
    c = z["c"][:, :upto]
    ok = ~np.isnan(c)
    k = upto - 1 - np.argmax(ok[:, ::-1], axis=1)
    return c[np.arange(len(c)), k], k
