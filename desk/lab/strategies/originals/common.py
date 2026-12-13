"""Shared helpers for the originals family (pre-registered in desk/specs/claude_originals.md).
Read-only research. Nothing here talks to a broker."""
import os
import sys
from datetime import date

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, LAB)
import engine as E  # noqa: E402

DESIGN = (date(2005, 1, 1), date(2017, 12, 31))
VALID = (date(2018, 1, 1), date(2022, 12, 31))
HOLD = (date(2023, 1, 1), date(2026, 12, 31))
TICKERS = ("SPY", "QQQ", "IWM")
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)


def period_of(d):
    if DESIGN[0] <= d <= DESIGN[1]:
        return "design"
    if VALID[0] <= d <= VALID[1]:
        return "validation"
    if d >= HOLD[0]:
        return "holdout"
    return "pre"


def features(ticker):
    """Daily frame with signal columns known at the close of each day t."""
    d = E.load_days(ticker, "10:07").copy()
    d = d[d.index >= date(2003, 1, 1)]
    d["ret"] = d.close / d.prev_close - 1
    d["sma200"] = d.close.rolling(200).mean()
    vix = d.vix_close.astype(float)
    d["vix_spike"] = vix / vix.shift(1).rolling(10).mean()
    spy = E.load_days("SPY", "10:07")
    spy = spy[spy.index >= date(2003, 1, 1)]
    lr = np.log(spy.close / spy.prev_close)
    rv20 = lr.rolling(20).std() * np.sqrt(252) * 100
    d["rv20_spy"] = rv20.reindex(d.index)
    own_lr = np.log(d.close / d.prev_close)
    d["rv20_own"] = own_lr.rolling(20).std() * np.sqrt(252)
    d["vrp_ratio"] = vix / d.rv20_spy
    d["i"] = np.arange(len(d))
    return d


SIGNALS = {
    "ret<=-1.0": lambda d: d.ret <= -0.010,
    "ret<=-1.5": lambda d: d.ret <= -0.015,
    "ret<=-2.0": lambda d: d.ret <= -0.020,
    "vixspike1.2": lambda d: d.vix_spike >= 1.20,
}


def signal_mask(d, name):
    base, _, filt = name.partition("+")
    m = SIGNALS[base](d).fillna(False)
    if filt == "sma200":
        m &= (d.close > d.sma200).fillna(False)
    return m.values


SIGNAL_NAMES = [s + f for s in SIGNALS for f in ("", "+sma200")]


def tstat(x):
    x = np.asarray(x, float)
    if len(x) < 2 or x.std(ddof=1) == 0:
        return np.nan
    return x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))
