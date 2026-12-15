"""Shared code for the v2designs family (desk/specs/v2_designs.md). Close-to-close, daily data only.
Pricing: engine 'adopted' mode (v2 surface for IWM, v1 for SPY), per the 2026-12-15 PREREG amendment."""
import os, sys
from datetime import date, timedelta
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import engine as E  # noqa: E402

E.set_iv_model("adopted")
OUT = os.path.join(HERE, "out")
REF_DATE = date(2026, 12, 11)
REF = {t: float(E._daily(t).loc[REF_DATE, "close"]) for t in ("SPY", "IWM")}
DESIGN = (date(2005, 1, 1), date(2017, 12, 31))
VALID = (date(2018, 1, 1), date(2022, 12, 31))
HOLD = (date(2023, 1, 1), date(2026, 12, 31))


def period(d):
    if d <= DESIGN[1]:
        return "design"
    if d <= VALID[1]:
        return "validation"
    return "holdout"


def sessions():
    return E._sessions()


def monthly_expiries(start=date(2005, 1, 1), end=None):
    """Third Friday, or the previous session if Friday was closed. Only expiries with a close in the data."""
    s = set(sessions())
    end = end or sessions()[-1]
    out = []
    y, m = start.year, start.month
    while date(y, m, 1) <= end:
        d = date(y, m, 15)
        while d.weekday() != 4:
            d += timedelta(days=1)
        e = d
        while e not in s and e > date(y, m, 1):
            e -= timedelta(days=1)
        if start <= e <= end and e in s:
            out.append(e)
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def sess_back(d, h):
    ss = sessions()
    i = E._session_index()[d]
    return ss[i - h] if i - h >= 0 else None


def close(t, d):
    dd = E._daily(t)
    return float(dd.loc[d, "close"]) if d in dd.index else None


def tstat(x):
    x = np.asarray(x, float)
    if len(x) < 2 or x.std(ddof=1) == 0:
        return float("nan")
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))


def max_drawdown(pnls, start=1000.0):
    eq = start + np.cumsum(np.asarray(pnls, float))
    eq = np.r_[start, eq]
    return float((np.maximum.accumulate(eq) - eq).max())


def summarize(df, col="pnl"):
    x = df[col].values
    return dict(n=len(x), mean=round(float(np.mean(x)), 2) if len(x) else float("nan"),
                win=round(float((x > 0).mean()), 3) if len(x) else float("nan"), t=round(tstat(x), 2))
