"""Fit the volatility surface for SPY options with 0 or 1 session left, on real prices only.

Inputs: closes one session before expiry, 2018-2026 (desk/lab/realopt/iv_points.csv) and the saved Robinhood
quotes of December 2026 (data/archive). No trigger, signed move or P&L is read here.
s = implied standard deviation of ln(price) from now to expiry.
  s_atm = (VIX_est/100) * sqrt(tau/252) * exp(c0 + c1*ln(VIX_est/20))     separate c0 for next-day and same-day
  z = ln(K/F)/s_atm,  s = s_atm * clip(1 + a*z + b*z^2, 0.5, 3)           separate b for puts (z<0) and calls (z>0)
tau is the engine's session clock (overnight share 0.458, uniform inside the day).
Writes params_short.json.
"""
import json, os, sys
from datetime import date, datetime
import numpy as np
import pandas as pd
from scipy.optimize import brentq, least_squares
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "desk", "lab"))
import engine as E

W_ON = E.params()["w_on"]


def bs(F, K, s, call):
    d1 = np.log(F / K) / s + s / 2
    c = F * norm.cdf(d1) - K * norm.cdf(d1 - s)
    return np.where(call, c, c - F + K)


def impl(price, F, K, call):
    try:
        return brentq(lambda s: float(bs(F, K, s, call)) - price, 1e-5, 1.0)
    except ValueError:
        return np.nan


def closes():
    r = pd.read_csv(os.path.join(REPO, "desk/lab/realopt/iv_points.csv"))
    r = r[(r.ticker == "SPY") & r.usable & r.close.between(0.05, 6)].copy()
    r["n"] = [E._sessions_after(date.fromisoformat(a), date.fromisoformat(b)) for a, b in zip(r.sample_date, r.expiry)]
    r = r[r.n == 1]
    v = [E.vix_est(date.fromisoformat(d), s) for d, s in zip(r.sample_date, r.spot)]
    return pd.DataFrame(dict(src="close", day=r.sample_date, t="16:00", tau=1.0, F=r.fwd, K=r.strike,
                             call=r.type == "C", price=r.close, vix=v, same=False))


def quotes():
    q = pd.read_csv(os.path.join(REPO, "data/archive/option_quotes.csv.gz"))
    i = pd.read_csv(os.path.join(REPO, "data/archive/option_instruments.csv.gz")).rename(columns={"id": "instrument_id"})
    m = q.merge(i[["instrument_id", "symbol", "expiration_date", "strike", "type"]].drop_duplicates("instrument_id"), on="instrument_id")
    m = m[(m.symbol == "SPY") & (m.bid_price > 0)].copy()
    ts = pd.to_datetime(m.updated_at, utc=True, format="ISO8601").dt.tz_convert("America/New_York")
    m["day"], m["min"] = ts.dt.strftime("%Y-%m-%d"), ts.dt.hour * 60 + ts.dt.minute
    m["block"] = m["min"] // 5
    out = []
    for (d, ex, b), g in m.groupby(["day", "expiration_date", "block"]):
        n = E._sessions_after(date.fromisoformat(d), date.fromisoformat(ex))
        if n not in (0, 1) or not (575 <= g["min"].min() <= 960) or ex < d:
            continue
        g = g.assign(mid=(g.bid_price + g.ask_price) / 2)
        p = g.pivot_table(index="strike", columns="type", values="mid")
        if "call" not in p or "put" not in p or p.dropna().shape[0] < 3:
            continue
        p = p.dropna(); k0 = (p.call - p.put).abs().idxmin(); F = k0 + p.call[k0] - p.put[k0]
        left = max(960 - g["min"].min(), 0) / 390
        tau = (1 - W_ON) * left + n
        g = g[((g.strike >= F) & (g.type == "call")) | ((g.strike < F) & (g.type == "put"))]
        g = g[g.mid.between(0.05, 6)]
        out.append(pd.DataFrame(dict(src="quote", day=d, t=f"{g['min'].min()//60:02d}:{g['min'].min()%60:02d}", tau=tau,
                                     F=F, K=g.strike, call=g.type == "call", price=g.mid, vix=np.nan, same=n == 0,
                                     half=(g.ask_price - g.bid_price) / 2)))
    return pd.concat(out)


VIX_NOW = {}


def add_vix(q):
    """Quotes after the daily file ends (2026-12-11): VIX estimate from the previous VIX close and SPY close."""
    prev = json.load(open(os.path.join(HERE, "vix_recent.json")))
    q = q.copy()
    q["vix"] = [prev[d][0] * (f / prev[d][1]) ** E.params()["beta_vix"] for d, f in zip(q.day, q.F)]
    return q


def surface(par, vix, tau, F, K, same):
    s_atm = vix / 100 * np.sqrt(tau / 252) * np.exp(np.where(same, par["c0_same"], par["c0_next"]) + par["c1"] * np.log(vix / 20))
    z = np.log(K / F) / s_atm
    m = 1 + par["a"] * z + np.where(z < 0, par["b_put"], par["b_call"]) * z * z
    return s_atm * np.clip(m, 0.5, 3.0), z


NAMES = ["c0_next", "c0_same", "c1", "a", "b_put", "b_call"]


def fit(d):
    w = 1 / np.sqrt(d.groupby(["src", "day", "t", "same"]).price.transform("size"))
    def res(x):
        s, _ = surface(dict(zip(NAMES, x)), d.vix.values, d.tau.values, d.F.values, d.K.values, d.same.values)
        p = bs(d.F.values, d.K.values, s, d.call.values)
        return w.values * (p - d.price.values) / (0.05 + 0.25 * d.price.values)
    return least_squares(res, [-0.3, -0.3, 0.0, -0.15, 0.05, 0.05], loss="soft_l1", f_scale=0.3)


if __name__ == "__main__":
    c = closes(); c = c[((c.K >= c.F) & c.call) | ((c.K < c.F) & ~c.call)]
    q = add_vix(quotes())
    d = pd.concat([c, q], ignore_index=True)
    s, z = [], []
    f = fit(d); par = dict(zip(NAMES, [round(float(x), 5) for x in f.x]))
    s, z = surface(par, d.vix.values, d.tau.values, d.F.values, d.K.values, d.same.values)
    d["model"], d["z"] = bs(d.F.values, d.K.values, s, d.call.values), z
    par["w_on"] = W_ON
    json.dump(dict(params=par, n=len(d), dates=int(d.day.nunique()), created="2026-12-22"), open(os.path.join(HERE, "params_short.json"), "w"), indent=1)
    print(par)
    d["err"] = d.model - d.price
    near = d[d.price.between(0.25, 0.75)]
    for nm, g in (("all", d), ("priced 0.25 to 0.75", near)):
        print(nm); print(g.groupby(["src", "same", "call"]).agg(n=("err", "size"), days=("day", "nunique"), real=("price", "mean"), model=("model", "mean"), bias=("err", "mean"), mae=("err", lambda x: x.abs().mean())).round(3).to_string())
    print(near.groupby(["src", "day", "t", "same"]).agg(n=("err", "size"), vix=("vix", "mean"), real=("price", "mean"), model=("model", "mean")).round(3).to_string())
    d.to_csv(os.path.join(HERE, "cache", "fit_points.csv"), index=False)
