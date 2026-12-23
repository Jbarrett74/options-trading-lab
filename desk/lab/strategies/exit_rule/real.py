"""Real-price side of the exit-rule test. Rules: desk/specs/exit_rule_2026-12-22.md.
    python3 real.py            one row per trade to trades.csv, then the tables
    python3 real.py selftest   checks the fill and hedge code on simulated options where the right answer is known"""
import csv, gzip, math, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, LAB); sys.path.insert(0, HERE)
import engine as E
R, Q = E.R, E.Q
RATIO = {"SPY": 0.55 / 728.69, "QQQ": 0.55 / 663.91, "IWM": 0.55 / 265.60}
ENTRY, LAST = 15, 3
MULT = {"T50": 1.5, "T100": 2.0, "T200": 3.0, "NONE": None}
DRIFT = 0.00028                    # a session, 7% a year
OPEN = 0.54                        # share of a session's variance still ahead at the opening bell


def _n(x): return 0.5 * math.erfc(-x / math.sqrt(2))


def bs(S, K, tau, sig, cp, q, r=R):
    """Black-Scholes value and delta. tau in sessions."""
    T = tau * 1.45 / 365; F = S * math.exp((r - q) * T); sd = max(sig * math.sqrt(max(tau, 1e-6) / 252), 1e-9); d1 = (math.log(F / K) + sd * sd / 2) / sd; df = math.exp(-r * T)
    if cp == "call": return df * (F * _n(d1) - K * _n(d1 - sd)), _n(d1)
    return df * (K * _n(sd - d1) - F * _n(-d1)), -_n(-d1)


def iv(px, S, K, tau, cp, q, r=R):
    lo, hi = 0.01, 4.0
    if bs(S, K, tau, lo, cp, q, r)[0] >= px: return None        # below the no-volatility value: no implied vol
    for _ in range(45):
        m = (lo + hi) / 2
        if bs(S, K, tau, m, cp, q, r)[0] > px: hi = m
        else: lo = m
    return (lo + hi) / 2


def trade(bar, und, K, cp, q, r=R, cost=0.025, half=0.005, fee=0.04, gap=True, junk=True, drift=DRIFT):
    """bar: list of (high, low, close) or None per session, entry first, last sell date last. und: list of (open, high, low, close) of the ETF for the same sessions.
    Returns a dict with the result of every exit in shares of the price paid, or None if there is no real entry price."""
    n = len(bar) - 1
    if bar[0] is None: return None
    c0 = bar[0][2]; paid = c0 * (1 + cost); sg = 1 if cp == "call" else -1; tau = [ENTRY - j for j in range(n + 1)]
    vol = [iv(c0, und[0][3], K, tau[0], cp, q, r)]
    for j in range(1, n + 1):
        v = iv(bar[j][2], und[j][3], K, tau[j], cp, q, r) if bar[j] else None; vol.append(v if v else vol[-1])
    if vol[0] is None: return None
    out, day, how = {}, {}, {}
    for k, m in MULT.items():
        for j in range(1, n + 1):
            if m is None or bar[j] is None: continue
            tgt = paid * m; h, _, c = bar[j]; o = bs(und[j][0], K, tau[j] + OPEN, vol[j - 1], cp, q, r)[0] * (1 - cost)
            if gap and min(o, h) >= tgt: out[k], day[k], how[k] = min(o, h), j, "gap"; break
            if c >= tgt * 1.01: out[k], day[k], how[k] = tgt, j, "close"; break
            if h >= tgt * 1.01:
                own = und[j][1] if cp == "call" else und[j][2]; v2 = iv(c, und[j][3], K, tau[j], cp, q, r) or 0
                fair = bs(own, K, tau[j] + OPEN, 1.15 * max(vol[j - 1], v2), cp, q, r)[0]
                if not junk or fair >= 0.97 * tgt: out[k], day[k], how[k] = tgt, j, "high"; break
        if k not in out:
            real = bar[n] is not None; c = bar[n][2] if real else bs(und[n][3], K, tau[n], vol[n], cp, q, r)[0]
            out[k], day[k], how[k] = max(min(c * (1 - cost), c - half / 0.55 * paid), 0), n, "last" if real else "last-model"
    res = {k: out[k] / paid - 1 - 2 * fee / 55 for k in MULT}
    for k in ("T100", "T200", "NONE"):
        g = 0.0
        for j in range(day["T50"] + 1, day[k] + 1):             # sessions that start with T50 out and the longer exit in
            g += bs(und[j - 1][3], K, tau[j - 1], vol[j - 1], cp, q, r)[1] * (und[j][3] - und[j - 1][3] * (1 + drift))
        res["hedge_" + k] = g / paid
    return {**res, **{"day_" + k: day[k] for k in MULT}, **{"how_" + k: how[k] for k in MULT}, "c0": c0, "iv0": vol[0]}


def load():
    C = pd.read_csv(f"{HERE}/contracts.csv"); C = C[C.id.notna()]; B = {}
    with gzip.open(f"{HERE}/bars.csv.gz", "rt") as f:
        for r in csv.DictReader(f):
            if r["interpolated"] == "0" and r["close"] not in ("", None): B.setdefault(r["id"], {})[r["date"]] = (float(r["high"]), float(r["low"]), float(r["close"]))
    return C, B


def run(**kw):
    C, B = load(); days = list(E._sessions()); at = {d: i for i, d in enumerate(days)}; rows, miss = [], []
    for c in C.itertuples():
        e = pd.Timestamp(c.expiry).date(); i = at[e]; w = days[i - ENTRY:i - LAST + 1]; d = E._daily(c.ticker); b = B.get(c.id, {}); bar = [b.get(str(x)) for x in w]; und = [tuple(d.loc[x, ["open", "high", "low", "close"]].astype(float)) for x in w]
        if bar[0] is None: miss.append((c.ticker, c.type, c.expiry, c.strike, "no real price on the entry day")); continue
        x = bar[0][2] / (RATIO[c.ticker] * und[0][3])
        if not 0.4 <= x <= 2.5 or bar[0][2] < 0.08: miss.append((c.ticker, c.type, c.expiry, c.strike, f"price {bar[0][2]:.2f} is {x:.2f} times the target")); continue
        t = trade(bar, und, float(c.strike), c.type, Q[c.ticker], **kw)
        if t is None: miss.append((c.ticker, c.type, c.expiry, c.strike, "entry price below intrinsic value")); continue
        rows.append({"ticker": c.ticker, "type": c.type, "expiry": c.expiry, "strike": c.strike, "entry": str(w[0]), "last": str(w[-1]), "S0": und[0][3], "x": x, "nobar": sum(z is None for z in bar), **t})
    return pd.DataFrame(rows), pd.DataFrame(miss, columns=["ticker", "type", "expiry", "strike", "why"])


def stat(s):
    s = s.dropna(); return s.mean(), s.mean() / (s.std(ddof=1) / math.sqrt(len(s))) if len(s) > 2 else float("nan"), len(s)


def monthly(T, col): return T.groupby("expiry")[col].mean()


def diffs(T, alt):
    a = T.assign(raw=T[alt] - T.T50, hed=T[alt] - T.T50 - T["hedge_" + alt]); return monthly(a, "raw"), monthly(a, "hed")


def twenty(T, k, n=20000, seed=7):
    """20 trades in a row, one a month from a random start month, one ticker drawn each month."""
    rng = np.random.default_rng(seed); g = [x[k].values for _, x in T.groupby("expiry")]; M = len(g); tot, st = [], 0
    for _ in range(n):
        s = rng.integers(0, M); v = np.array([rng.choice(g[(s + j) % M]) for j in range(20)]); tot.append(55 * v.sum()); run = best = 0
        for z in v: run = run + 1 if z < 0 else 0; best = max(best, run)
        st += best >= 3
    return np.percentile(tot, [10, 50, 90]), st / n, float(np.mean(np.array(tot) > 0))


def report():
    T, miss = run(); T.to_csv(f"{HERE}/trades.csv", index=False, float_format="%.5f"); A = T[T.type.eq("call") & T.ticker.isin(["IWM", "SPY"])]
    print("trades", T.groupby(["type", "ticker"]).size().to_dict(), "| months with a main trade", A.expiry.nunique(), "| left out", len(miss)); print(miss.why.str.replace(r"[\d.]+", "#", regex=True).value_counts().to_string())
    print("price paid x target: median %.2f, middle half %.2f to %.2f | no real price on the last date %d | sessions without a real bar %.1f%%" % (A.x.median(), A.x.quantile(.25), A.x.quantile(.75), (A.how_NONE == "last-model").sum(), 100 * A.nobar.sum() / (13 * len(A))))
    H = {"all": A, "2018-21": A[A.expiry < "2022"], "2022-26": A[A.expiry >= "2022"], "IWM": A[A.ticker == "IWM"], "SPY": A[A.ticker == "SPY"]}
    print("\nEach exit on its own, $ on a $55 option (win rate, t by month)")
    for nm, X in H.items(): print(f" {nm:8s} n={len(X):3d} " + "  ".join(f"{k}: {55*stat(monthly(X,k))[0]:+6.2f} ({100*(X[k]>0).mean():.0f}%, t {stat(monthly(X,k))[1]:+.1f})" for k in MULT))
    print(" hit rate " + "  ".join(f"{k} {100*(~A['how_'+k].str.startswith('last')).mean():.0f}%" for k in list(MULT)[:3]), "| how T50 fills", A.how_T50.value_counts().to_dict(), "| median session of the T50 fill", A[~A.how_T50.str.startswith("last")].day_T50.median())
    print("\nLonger exit minus +50%, $ on a $55 option: raw (t) | with the ETF's luck taken out (t)")
    for nm, X in H.items():
        for alt in ("T100", "T200", "NONE"): a, b = diffs(X, alt); print(f" {nm:8s} {alt:5s} raw {55*stat(a)[0]:+6.2f} (t {stat(a)[1]:+.2f}) | hedged {55*stat(b)[0]:+6.2f} (t {stat(b)[1]:+.2f}) n={stat(a)[2]}")
    for nm, kw in (("costs x1.5", dict(cost=.0375, half=.0075, fee=.06)), ("fills at the target only", dict(gap=False)), ("no stray-price filter", dict(junk=False))):
        X, _ = run(**kw); X = X[X.type.eq("call") & X.ticker.isin(["IWM", "SPY"])]; print(f" {nm:25s}" + "  ".join(f"{alt} raw {55*stat(diffs(X,alt)[0])[0]:+.2f}, hedged {55*stat(diffs(X,alt)[1])[0]:+.2f} (t {stat(diffs(X,alt)[1])[1]:+.1f})" for alt in ("T100", "T200")) + f"  T50 itself {55*stat(monthly(X,'T50'))[0]:+.2f}")
    print("\nWithout the 5 best trades of each exit, $ a trade: " + "  ".join(f"{k} {55*A[k].sort_values().iloc[:-5].mean():+.2f}" for k in MULT))
    for k in ("T50", "T100", "T200"): p, s3, up = twenty(A, k); print(f"20 in a row, {k:5s} total $: 10th {p[0]:+.0f}, middle {p[1]:+.0f}, 90th {p[2]:+.0f} | ends ahead {100*up:.0f}% | at least one run of 3 losses {100*s3:.0f}%")
    O = T[~T.index.isin(A.index)]
    print("\nNot used for the decision:"); [print(f" {t} {s} n={len(X)} " + "  ".join(f"{k} {55*X[k].mean():+.2f} ({100*(X[k]>0).mean():.0f}%)" for k in MULT)) for (t, s), X in O.groupby(["type", "ticker"])]


def selftest(n=6000, seed=3):
    """Simulated stock with a known volatility, options priced fairly. With no costs and no drift no exit can beat another."""
    rng = np.random.default_rng(seed); st = 78
    def sim(vol, ivol, mu, cost, half, fee, cp="call", junkhigh=0.0, **kw):
        out = []
        for _ in range(n):
            S = 250.0; K = S * math.exp((1 if cp == "call" else -1) * 1.25 * vol * math.sqrt(ENTRY / 252)); bar, und = [], []
            z = rng.standard_normal((ENTRY - LAST + 1, st + 1)); w = np.r_[math.sqrt(1 - OPEN), np.full(st, math.sqrt(OPEN / st))] * vol / math.sqrt(252); frac = np.r_[1 - OPEN, np.full(st, OPEN / st)]
            for j in range(ENTRY - LAST + 1):
                path = S * np.exp(np.cumsum(z[j] * w - w ** 2 / 2 + mu * frac)) if j else np.full(st + 1, S); S = path[-1]; und.append((path[0], path.max(), path.min(), S)); left = ENTRY - j + OPEN * (1 - np.arange(st + 1) / st)
                hi = path.argmax() if cp == "call" else path.argmin(); near = np.argsort(-path if cp == "call" else path)[:6]
                px = [bs(path[i], K, left[i], ivol, cp, 0, 0)[0] for i in {*near.tolist(), 0, 1, 2, st}]; c = bs(S, K, ENTRY - j, ivol, cp, 0, 0)[0]
                h = max(px) * (3 if rng.random() < junkhigh and j else 1); bar.append((h, min(px), c))
            t = trade(bar, und, K, cp, 0, 0, cost=cost, half=half, fee=fee, drift=mu, **kw); out.append(t)
        X = pd.DataFrame(out); r = {}
        for a in ("T100", "T200", "NONE"):
            d = X[a] - X.T50; h = d - X["hedge_" + a]; r[a] = f"raw {100*d.mean():+5.1f} +/-{100*d.std()/n**.5:.1f}, hedged {100*h.mean():+5.1f} +/-{100*h.std()/n**.5:.1f}"
        return f"T50 {100*X.T50.mean():+5.1f} hit {100*(X.how_T50!='last').mean():.0f}% | " + " | ".join(f"{k}-T50 {v}" for k, v in r.items())
    z = dict(cost=0, half=0, fee=0)
    print("results in % of the price paid"); print("fair price, no drift        ", sim(.2, .2, 0, **z)); print("same, puts                  ", sim(.2, .2, 0, cp="put", **z)); print("fair price, 7% a year       ", sim(.2, .2, DRIFT, **z))
    print("options 20% too expensive   ", sim(.2, .24, 0, **z)); print("options 20% too cheap       ", sim(.2, .16, 0, **z)); print("stray highs on 5% of days   ", sim(.2, .2, 0, junkhigh=.05, **z)); print("  same, filter off          ", sim(.2, .2, 0, junkhigh=.05, junk=False, **z))


if __name__ == "__main__": selftest() if sys.argv[1:] == ["selftest"] else report()
