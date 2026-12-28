"""desk/specs/weekend_2026-12-28.md: what a weekend costs an option buyer against a weeknight, at real closes of expired options.
    python3 weekend.py            checks, then the test
    python3 weekend.py checks     made-up prices only"""
import math, os, sys
import numpy as np, pandas as pd
from scipy.stats import norm
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, ".."); DATA = os.path.join(HERE, "..", "..", "data")
FUNDS = {t: pd.read_csv(f"{DATA}/{t.lower()}_daily.csv").set_index("date").close for t in ("SPY", "QQQ", "IWM")}
HALF = "2022"                                                              # 2018 to 2021, then 2022 to 2026


def bs(s, k, T, v, cp):
    w = v * np.sqrt(T); d1 = np.log(s / k) / w + w / 2
    return cp * (s * norm.cdf(cp * d1) - k * norm.cdf(cp * (d1 - w))), cp * norm.cdf(cp * d1)


def fit(px, s, k, T, cp):
    """Volatility that gives each price, by halving. Not found where the price is under what the option is worth at once."""
    lo, hi = np.full(len(px), .01), np.full(len(px), 6.0)
    for _ in range(60):
        m = (lo + hi) / 2; up = bs(s, k, T, m, cp)[0] > px; hi, lo = np.where(up, m, hi), np.where(up, lo, m)
    return np.where((lo > .0101) & (hi < 5.99), (lo + hi) / 2, np.nan)


def days(a, b): return (pd.to_datetime(b).to_numpy() - pd.to_datetime(a).to_numpy()) / np.timedelta64(1, "D")


def steps(b, key, sessions):
    """Pairs of closes on neighbouring sessions."""
    b = b.sort_values([key, "date"]).copy(); b["i"] = b.date.map({d: i for i, d in enumerate(sessions)}); p = b.groupby(key)
    b["d0"], b["i0"] = p.date.shift(1), p.i.shift(1)
    for c in [c for c in ("close", "call", "put") if c in b]: b[c + "0"] = p[c].shift(1)
    b = b[(b.i - b.i0) == 1].copy(); b["T0"], b["T1"] = days(b.d0, b.expiry), days(b.date, b.expiry); b["gap"] = b["T0"] - b["T1"]; b = b[(b["T0"] <= 35) & (b["T1"] >= 3)]
    b["kind"] = np.where(b.gap == 1, "weeknight", np.where(b.gap >= 3, "weekend", "")); return b[b.kind != ""]


def funds():
    L = []
    for d in ("exit_rule", "drop_call"):
        c = pd.read_csv(f"{S}/{d}/contracts.csv"); c = c[c.id.notna()]; c["type"] = c["type"] if "type" in c else "call"
        L.append(pd.read_csv(f"{S}/{d}/bars.csv.gz").query("interpolated == 0")[["id", "date", "close"]].merge(c[["id", "ticker", "expiry", "strike", "type"]], on="id"))
    b = steps(pd.concat(L).drop_duplicates(["id", "date"]), "id", list(FUNDS["SPY"].index)); x = pd.read_csv(f"{HERE}/exdiv.csv"); b = b[b.close0.between(.1, 2) & ~pd.MultiIndex.from_frame(b[["ticker", "date"]]).isin(pd.MultiIndex.from_frame(x[["ticker", "date"]]))].copy()
    b["s0"], b["s1"] = ([FUNDS[t].get(d, np.nan) for t, d in zip(b.ticker, b[c])] for c in ("d0", "date")); b["cp"] = np.where(b.type == "call", 1, -1); return price(b)


def price(b):
    b = b.dropna(subset=["s0", "s1"]).copy(); b["v"] = fit(b.close0.to_numpy(), b.s0.to_numpy(), b.strike.to_numpy(float), b["T0"].to_numpy() / 365, b.cp.to_numpy()); b = b[b.v.notna()]
    delta = bs(b.s0, b.strike, b["T0"] / 365, b.v, b.cp)[1]; b["hedged"] = 100 * (b.close - b.close0 - delta * (b.s1 - b.s0)) / b.close0; b["raw"] = 100 * (b.close / b.close0 - 1)
    b["priced"] = 100 * (bs(b.s1, b.strike, b["T1"] / 365, b.v, b.cp)[0] - b.close0 - delta * (b.s1 - b.s0)) / b.close0; b["clock"] = b.hedged - b.priced; return b


def stocks():
    c = pd.read_csv(f"{S}/earnings_run/pull/contracts.csv"); r = pd.concat(pd.read_csv(f"{S}/earnings_run/prices_{y}.csv") for y in (2025, 2026)).set_index("event")
    p = pd.read_csv(f"{HERE}/pairs.csv.gz").pivot(index=["event", "date"], columns="type", values="close").dropna().reset_index().merge(c[["event", "expiry", "strike"]], on="event")
    sessions = sorted(pd.read_csv(f"{S}/earnings_run/closes.csv.gz").date); b = steps(p, "event", sessions); b = b[(b[["call", "put", "call0", "put0"]].min(axis=1) >= .05) & (b.date != b.event.map(r.after))].copy()
    k = b.strike.astype(float); f0, f1, w0, w1 = k + b.call0 - b.put0, k + b.call - b.put, b.call0 + b.put0, b.call + b.put; one = np.ones(len(b)); T = b["T0"].to_numpy() / 365
    b["v"] = fit(b.call0.to_numpy(), f0.to_numpy(), k.to_numpy(), T, one); b = b[b.v.notna()]; f0, f1, w0, w1, k = (x[b.index] for x in (f0, f1, w0, w1, k)); delta = 2 * bs(f0, k, b["T0"] / 365, b.v, 1)[1] - 1
    b["hedged"] = 100 * (w1 - w0 - delta * (f1 - f0)) / w0; b["raw"] = 100 * (w1 / w0 - 1); b["ticker"] = b.event.map(c.set_index("event").symbol); return b


def compare(b, col="hedged", night=None, end=None):
    """Weekend minus weeknight, each date counted once. Returns (difference, t, weekend average, weeknight average, dates in each)."""
    a, z = (x.groupby("date")[col].mean() for x in (b[b.kind == "weekend"] if end is None else end, b[b.kind == "weeknight"] if night is None else night))
    if len(a) < 5 or len(z) < 5: return (np.nan,) * 4 + (len(a), len(z))
    return a.mean() - z.mean(), (a.mean() - z.mean()) / math.sqrt(a.var() / len(a) + z.var() / len(z)), a.mean(), z.mean(), len(a), len(z)


def last(b):
    """N2: Friday with 7 days left to Monday with 4, against weeknights that start 4 to 11 days before expiry."""
    return dict(end=b[(b.kind == "weekend") & (b["T0"] == 7) & (b["T1"] == 4)], night=b[(b.kind == "weeknight") & b["T0"].between(4, 11)])


def show(name, r): print(f"   {name:46s} weekend {r[2]:+6.2f}% ({r[4]} dates), weeknight {r[3]:+6.2f}% ({r[5]}), difference {r[0]:+6.2f} points, t {r[1]:+.2f}")


def checks(b, runs=20):
    """The same options, days and starting prices with a made-up stock and made-up closes: fair in calendar days, then fair in trading days. Average of 20 runs."""
    print("made-up prices on the real dates, average of 20 runs:"); at = {d: i for i, d in enumerate(sorted(b.date.unique()))}; who = b.date.map(at).to_numpy(); open_days = np.array(sorted(FUNDS["SPY"].index))
    left = lambda d, e: pd.Series((np.searchsorted(open_days, e, side="right") - np.searchsorted(open_days, d, side="right")) / 252, b.index)
    for name, t0, t1, one in (("fair in calendar days", b["T0"] / 365, b["T1"] / 365, 1 / 365), ("fair in trading days", left(b.d0, b.expiry), left(b.date, b.expiry), 1 / 252)):
        v, R = b.v * np.sqrt(b["T0"] / 365 / t0), []
        for seed in range(runs):
            w = v * math.sqrt(one); c = b.drop(columns=["v"]); c["s1"] = c.s0 * np.exp(w * np.random.default_rng(seed).standard_normal(len(at))[who] - w * w / 2); c["close"] = bs(c.s1, c.strike, t1, v, c.cp)[0]; R.append(compare(price(c)))
        m = np.array(R).mean(axis=0); print(f"   {name:46s} weekend {m[2]:+6.2f}%, weeknight {m[3]:+6.2f}%, difference {m[0]:+6.2f} points, spread between runs {np.array(R)[:, 0].std(ddof=1):.2f}")


def main():
    b = funds(); print(f"index funds: {len(b)} steps, {b.id.nunique()} options, {b.date.nunique()} dates, {b.date.min()} to {b.date.max()}, {b.groupby('ticker').size().to_dict()}, {b.groupby('type').size().to_dict()}"); checks(b)
    if sys.argv[1:] == ["checks"]: return
    s = stocks(); print(f"large stocks: {len(s)} steps, {s.event.nunique()} pairs, {s.ticker.nunique()} stocks, {s.date.min()} to {s.date.max()}"); early, late = b[(b.date >= "2018") & (b.date < HALF)], b[b.date >= HALF]
    for code, need, cut in (("N1 every weekend", -2.0, lambda x: {}), ("N2 the last weekend", -4.0, last)):
        print(code); R = {n: compare(x, **cut(x)) for n, x in (("index funds, all years", b), ("2018 to 2021", early), ("2022 to 2026", late), ("large stocks 2025 and 2026", s))}
        for n, r in R.items(): show(n, r)
        d = [r[0] for r in R.values()]; t = R["index funds, all years"][1]; print("   " + ("HOLDS" if d[0] <= need and t <= -3 and max(d) < 0 else "weekends are cheaper by the same bar" if d[0] >= -need and t >= 3 and min(d) > 0 else "does not reach the bar"))
        for n, x in (("without taking out the stock's move", dict(col="raw")), ): show("info: " + n, compare(b, **x, **cut(b)))
        for n, x in (("calls", b[b.type == "call"]), ("puts", b[b.type == "put"]), *((t, b[b.ticker == t]) for t in FUNDS)): show("info: " + n, compare(x, **cut(x)))
        show("info: each result cut at 100%", compare(b.assign(hedged=b.hedged.clip(-100, 100)), **cut(b.assign(hedged=b.hedged.clip(-100, 100))))); m = b.groupby("date").hedged.mean().sort_values(); y = b[~b.date.isin([*m.index[:5], *m.index[-5:]])]; show("info: without the 5 best and 5 worst dates", compare(y, **cut(y)))
    print("the clock of the odds tool, real minus priced"); R = [compare(x, "clock") for x in (b, early, late)]
    for n, r in zip(("index funds, all years", "2018 to 2021", "2022 to 2026"), R): show(n, r)
    print("   " + ("WRONG, it needs its own fix" if abs(R[0][1]) >= 3 and R[1][0] * R[2][0] > 0 and R[0][0] * R[1][0] > 0 else "stays"))


if __name__ == "__main__": main()
