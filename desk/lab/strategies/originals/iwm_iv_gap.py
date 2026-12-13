"""Diagnose the engine's IWM pricing bias: real implied vol (from bid/ask mids) vs engine surface vol.
(a) chain snapshot 2026-12-11 16:14 ET; (b) all IWM quotes in data/calib_quotes.csv if columns allow."""
import math
from datetime import date, datetime
import numpy as np
import pandas as pd
from scipy.optimize import brentq
from common import E, OUT, LAB


def implied(tk, S, K, cp, when, exp, price):
    tau = E.tau_days(when, exp); T = E.cal_years(when, exp)
    F = S * math.exp((E.R - E.Q[tk]) * T); df = math.exp(-E.R * T)
    f = lambda s: float(E._black(F, K, s * math.sqrt(tau / 252), df, cp == "C")) - price
    try:
        return brentq(f, 0.01, 3.0)
    except ValueError:
        return np.nan


snap = pd.read_csv(f"{LAB}/data/chain_snapshot_2026-12-11.csv")
rows = []
for tk in ("IWM", "SPY", "QQQ"):
    s = snap[(snap.ticker == tk) & (snap.bid > 0) & (snap.ask > snap.bid)]
    for _, r in s.iterrows():
        S = r.spot_parity; K = r.strike; cp = "C" if r.type == "call" else "P"
        if (cp == "C" and K < S) or (cp == "P" and K > S):
            continue  # OTM only
        exp = date.fromisoformat(r.expiry); when = datetime(2026, 12, 11, 15, 59)
        mid = (r.bid + r.ask) / 2
        p = E.price_leg(tk, S, K, cp, when, exp)
        iv_real = implied(tk, S, K, cp, when, exp, mid)
        rows.append(dict(ticker=tk, expiry=r.expiry, cp=cp, strike=K, spot=S, real_mid=mid, model_mid=p["mid"],
                         real_iv=iv_real, model_iv=p["iv"], vix_used=p["vix"], moneyness=K / S - 1))
d = pd.DataFrame(rows)
d["iv_gap_pts"] = (d.real_iv - d.model_iv) * 100
near = d[d.moneyness.abs() < 0.03]
summ = near.groupby(["ticker", "expiry"]).agg(n=("strike", "size"), real_iv=("real_iv", "median"),
                                                model_iv=("model_iv", "median"), gap_pts=("iv_gap_pts", "median"),
                                                mid_ratio=("real_mid", "sum")).reset_index()
summ["mid_ratio"] = near.groupby(["ticker", "expiry"]).apply(lambda g: g.real_mid.sum() / g.model_mid.sum()).values
d.to_csv(f"{OUT}/iwm_iv_gap_snapshot_quotes.csv", index=False, float_format="%.4f")
summ.to_csv(f"{OUT}/iwm_iv_gap_snapshot_summary.csv", index=False, float_format="%.4f")
print("VIX close 2026-12-11:", E.vix(date(2026, 12, 11)))
print(summ.round(3).to_string())
