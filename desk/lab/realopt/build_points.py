"""Engine v2, step 1: turn harvested real option closes into implied-vol points and compare them with engine v1.

Input : realopt/raw/<T>_<P>_bars.csv (+ plans/ for anchor info), data/<t>_daily.csv, engine VIX series.
Output: realopt/iv_points.csv  one row per usable real close
        printed summary (real IV / VIX vs engine v1 IV / VIX, and v1 price error) by ticker, year, DTE bucket

Method
- Time to expiry uses the engine's own clock: tau = sessions from the sample-date close to the expiry close
  (annualised on 252), T_cal = calendar years; same as engine.price_leg at 16:00.
- Forward: from put-call parity on same-strike ATM pairs that day, F = K + (C - P) / DF, DF = exp(-R*T_cal).
  Median over the pairs available that day. If no pair, F = S * exp((R - Q) * T_cal) (engine assumption).
- IV: Black-76 on that forward (European; ETF options are American, so deep ITM puts are dropped below).
- Dropped: interpolated bars, empty closes, closes <= $0.02, closes below intrinsic vs F, ITM options with
  |z| > 0.5 (we keep OTM and near-ATM, where early exercise and stale prints matter least).
- Real closes are last trades (Robinhood daily bar), not quotes; they can be minutes or hours stale.
"""
import glob, os, sys
import numpy as np, pandas as pd
from datetime import date, datetime
from scipy.optimize import brentq
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import engine as E  # noqa: E402


def black(F, K, sd, df, call):
    d1 = (np.log(F / K) + 0.5 * sd * sd) / sd
    d2 = d1 - sd
    c = df * (F * norm.cdf(d1) - K * norm.cdf(d2))
    return c if call else c - df * (F - K)


def implied(price, F, K, tau, df, call):
    t = np.sqrt(tau / 252.0)
    f = lambda s: black(F, K, s * t, df, call) - price
    try:
        if f(0.005) > 0 or f(4.0) < 0:
            return np.nan
        return brentq(f, 0.005, 4.0, xtol=1e-6)
    except Exception:
        return np.nan


def load():
    rows = []
    for f in sorted(glob.glob(f"{HERE}/raw/*_bars.csv")):
        tk = os.path.basename(f).split("_")[0]
        b = pd.read_csv(f, dtype={"id": str})
        b["ticker"] = tk
        rows.append(b)
    if not rows:
        return pd.DataFrame()
    b = pd.concat(rows, ignore_index=True)
    b["interpolated"] = b["interpolated"].astype(str).str.strip()
    b = b[(b.interpolated == "0") & b.close.notna()].copy()
    b["close"] = b.close.astype(float)
    b["type"] = b.type.str.lower().str[0].map({"c": "C", "p": "P"})
    b = b.drop_duplicates(["ticker", "expiry", "type", "strike", "sample_date"])
    return b


def main():
    b = load()
    if b.empty:
        print("no bars yet")
        return
    out = []
    for tk, g in b.groupby("ticker"):
        dd = E._daily(tk)
        for (ex, sd), h in g.groupby(["expiry", "sample_date"]):
            d0, d1 = date.fromisoformat(sd), date.fromisoformat(ex)
            if d0 not in dd.index:
                continue
            S = float(dd.loc[d0, "close"])
            w = datetime(d0.year, d0.month, d0.day, 16, 0)
            tau, T = E.tau_days(w, d1), E.cal_years(w, d1)
            if tau <= 0:
                continue
            DF = np.exp(-E.R * T)
            c = h[h.type == "C"].set_index("strike").close
            p = h[h.type == "P"].set_index("strike").close
            ks = [k for k in c.index.intersection(p.index) if abs(k / S - 1) < 0.02]
            if ks:
                F = float(np.median([k + (c[k] - p[k]) / DF for k in ks]))
                fsrc = "parity"
            else:
                F = S * np.exp((E.R - E.Q[tk]) * T)
                fsrc = "assumed"
            v = E.vix(d0)
            for r in h.itertuples():
                K, call = float(r.strike), r.type == "C"
                intr = DF * max(F - K, 0) if call else DF * max(K - F, 0)
                iv = np.nan
                ok = r.close > 0.02 and r.close > intr + 0.005
                if ok:
                    iv = implied(r.close, F, K, tau, DF, call)
                z = np.log(K / F) / (0.2 * np.sqrt(tau / 252.0))  # rough moneyness in 20%-vol SDs, refined below
                v1_iv, v1_z = (np.nan, np.nan)
                v1_mid = np.nan
                if v is not None:
                    v1_iv, v1_z = (float(x) for x in E.model_iv(tk, S, K, tau, v, T))
                    v1_mid = float(E._price_arrays(tk, np.array(S), np.array(K), np.array(call), np.array(tau),
                                                   np.array(T), np.array(v))[0])
                if iv == iv:
                    z = np.log(K / F) / (iv * np.sqrt(tau / 252.0))
                out.append(dict(ticker=tk, expiry=ex, sample_date=sd, type=r.type, strike=K, close=r.close,
                                spot=S, fwd=round(F, 4), fwd_src=fsrc, tau=tau, T_cal=T, vix=v, iv=iv, z=z,
                                v1_iv=v1_iv, v1_mid=v1_mid, usable=bool(iv == iv and (call == (K >= F) or abs(z) <= 0.5))))
    o = pd.DataFrame(out)
    o.to_csv(f"{HERE}/iv_points.csv", index=False)
    # pre-registration: the printed summary covers expiries before 2022 only; 2022+ is scored once by fit_v2.py --check
    u = o[o.usable & (o.expiry < "2022-01-01")].copy()
    u["year"] = u.sample_date.str[:4]
    u["dte"] = pd.cut(u.tau, [0, 1.5, 6, 16, 40], labels=["1d", "5d", "15d", "30d"])
    u["atm"] = u.z.abs() <= 0.5
    print(f"points {len(o)} (all years), usable pre-2022 {len(u)}, forward from parity on {(o.fwd_src=='parity').mean():.0%} of rows")
    a = u[u.atm]
    t = a.groupby(["ticker", "year"]).apply(lambda x: pd.Series(dict(
        n=len(x), real_iv_over_vix=np.median(x.iv / (x.vix / 100)), v1_iv_over_vix=np.median(x.v1_iv / (x.vix / 100)),
        v1_minus_real_price=np.mean(x.v1_mid - x.close))), include_groups=False)
    print("\nATM (|z|<=0.5): median IV/VIX, real vs engine v1, and mean v1 price minus real close ($/share)")
    print(t.round(3).to_string())
    t2 = a.groupby(["ticker", "dte"], observed=True).apply(lambda x: pd.Series(dict(
        n=len(x), real=np.median(x.iv / (x.vix / 100)), v1=np.median(x.v1_iv / (x.vix / 100)))), include_groups=False)
    print("\nATM by DTE bucket")
    print(t2.round(3).to_string())


if __name__ == "__main__":
    main()
