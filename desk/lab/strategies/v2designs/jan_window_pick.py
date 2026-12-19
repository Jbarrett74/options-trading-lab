"""Pick a SPY call spread for the December-expiration-to-early-January window (2026-12-19).

In-sample look, NOT a PREREG pass. Uses the Friday 12/18 closing call quotes in
desk/lab/data/chains/SPY_calls_2026-12-18_close.csv (expiries 12/31 and 1/8, strikes 724-745),
SPY raw daily closes 2000-2025, and VIX from backtests/vrp_study/prices_spy_vix.csv.
Historical window: December third-Friday close to the close of the 4th January session
(for 2026-27 that is 12/18 to 1/7, the day before the 1/8 jobs report).
"r_scaled" rescales each year's move by (implied vol now / VIX then) so a calm market today
is not judged by volatile past years.
Run from the repo root: python3 desk/lab/strategies/v2designs/jan_window_pick.py
"""
import numpy as np, pandas as pd

S, IV_NOW, FEES = 727.32, 13.6, 0.04   # SPY close 12/18; ~ATM implied vol of the 1/8 calls
ch = pd.read_csv("desk/lab/data/chains/SPY_calls_2026-12-18_close.csv").set_index(["exp", "k"]).sort_index()
c = pd.read_csv("desk/lab/data/spy_daily.csv", parse_dates=["date"]).set_index("date").sort_index().close
vix = pd.read_csv("backtests/vrp_study/prices_spy_vix.csv", parse_dates=["date"]).set_index("date").sort_index()["vix"]
D = c.index


def third_friday(y):
    f = pd.Timestamp(y, 12, 1)
    return f + pd.Timedelta(days=(4 - f.weekday()) % 7 + 14)


rows = []
for y in range(2000, 2026):
    s = D[D <= third_friday(y)][-1]
    j4 = D[D.year == y + 1][3]
    rows.append(dict(year=y, r=c[j4] / c[s] - 1, vix=vix.asof(s)))
h = pd.DataFrame(rows).set_index("year")
h["r_scaled"] = h.r * IV_NOW / h.vix


def rn_prob(K, exp="2027-01-08"):
    """P(SPY > K at expiry) from 1-wide call spread mids, interpolated between $1 strikes."""
    lo = np.floor(K)
    p = lambda x: (ch.loc[(exp, x - 1), "mid"] - ch.loc[(exp, x + 1), "mid"]) / 2
    return p(lo) + (p(lo + 1) - p(lo)) * (K - lo)


out = []
for k1 in range(726, 744):
    for w in (1, 2):
        k2 = k1 + w
        if (("2027-01-08", k2 + 1)) not in ch.index:
            continue
        mid = ch.loc[("2027-01-08", k1), "mid"] - ch.loc[("2027-01-08", k2), "mid"]
        lim = float(np.ceil(round(mid * 100, 6))) / 100   # mid rounded up to the next cent
        ml, mg = lim * 100 + FEES, w * 100 - lim * 100 - FEES
        if ml > 60 or mg / ml < 1.0:
            continue
        be = k1 + lim
        res = dict(spread=f"{k1}/{k2}", limit=lim, max_loss=round(ml, 2), max_gain=round(mg, 2), be=round(be, 2),
                   be_pct=round((be / S - 1) * 100, 2), implied=round(rn_prob(be), 3))
        for col in ("r", "r_scaled"):
            pay = np.clip(S * (1 + h[col].values) - k1, 0, w) * 100 - lim * 100 - FEES
            res[f"{col}_above_be"] = f"{(S * (1 + h[col]) > be).sum()}/26"
            res[f"{col}_avg"] = round(pay.mean(), 1)
            res[f"{col}_avg_00_12"] = round(pay[:13].mean(), 1)
            res[f"{col}_avg_13_25"] = round(pay[13:].mean(), 1)
        out.append(res)
pd.set_option("display.width", 250)
print(f"Window 12/18 -> 4th January session, 2000-2025: mean {h.r.mean()*100:+.2f}%, up {(h.r > 0).sum()}/26")
print(pd.DataFrame(out).to_string(index=False))
