"""Modeled side of the exit-rule test (spec: desk/specs/exit_rule_2026-12-22.md).

Each session is an entry at the close. Buy one out-of-the-money call or put with 15 sessions left whose model price is the
same share of the spot price as a $0.55 option is today, and leave 3 sessions before expiry at the latest (12 sessions held).
Exits: a resting sell at 1.5x, 2x or 3x the price paid, or no target. Results are in % of the price paid.
Implied vol comes from each day's real VIX close through desk/lab/engine.py, times a fixed correction per ticker and type
measured on real closes (IVFIX). It is a model: the real-price side is what decides.
"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, LAB)
import engine as E
E.set_iv_model("adopted")

TODAY = {"SPY": 728.69, "QQQ": 663.91, "IWM": 265.60}      # 12/22/2026 closes (QQQ: 12:36pm quote)
RATIO = {t: 0.55 / p for t, p in TODAY.items()}            # price paid as a share of spot
IVFIX = {("IWM", "C"): 1.09, ("IWM", "P"): 0.93, ("QQQ", "C"): 0.99, ("QQQ", "P"): 0.95, ("SPY", "C"): 1.03, ("SPY", "P"): 1.05}
TAU0, HOLD = 15, 12                                       # bought 15 sessions before expiry, last sale 3 before
COST = 0.025                                               # half the bid/ask as a share of price, each way
MINHALF = 0.005 / 0.55                                     # never less than half a cent in today's dollars when selling
FEE = 0.04 / 55                                            # fee per side as a share of a $55 option
TARGETS = {"T50": 1.5, "T100": 2.0, "T200": 3.0, "NONE": None}


def data(t):
    d = E._daily(t).copy(); d = d[~d.index.duplicated()]
    v = E._vix_series(); d["vix"] = v.reindex(d.index).values; d["rv"] = E._rv20_series(t).reindex(d.index).values
    if t == "IWM":                                         # known bad rows, see desk/notes/data_quality.md
        d = d[d.index >= pd.Timestamp("2005-07-15").date()]
    return d[d.index >= pd.Timestamp("2005-01-03").date()].dropna(subset=["close", "vix", "rv"])


def price(t, S, K, tau, vix, rv, cp):
    T = np.asarray(tau) * 1.45 / 365.0                     # 15 sessions is about 21 to 22 calendar days
    sig, _ = E.model_iv(t, S, K, tau, vix, T_cal=T, rv20=rv)
    F = S * np.exp((E.R - E.Q[t]) * T)
    return E._black(F, K, sig * IVFIX[t, cp] * np.sqrt(np.asarray(tau) / 252.0), np.exp(-E.R * T), np.full(np.shape(sig), cp == "C"))


def strikes(t, S, vix, rv, cp):
    """Out-of-the-money strike whose model price is RATIO of spot (bisection, not rounded to a listed strike)."""
    lo, hi = np.ones_like(S) * 1e-4, np.ones_like(S) * 0.6; s = 1 if cp == "C" else -1; goal = RATIO[t] * S
    for _ in range(45):
        m = (lo + hi) / 2; p = price(t, S, S * np.exp(s * m), np.full_like(S, TAU0), vix, rv, cp); lo = np.where(p > goal, m, lo); hi = np.where(p > goal, hi, m)
    return S * np.exp(s * (lo + hi) / 2)


def run(t, cp, start, end, gap=True):
    """One row per entry session: % result of every exit."""
    d = data(t); ix = np.array(d.index); C, H, L, O, V, RV = (d[c].values.astype(float) for c in ("close", "high", "low", "open", "vix", "rv"))
    a = np.array([i for i in range(1, len(ix) - HOLD) if pd.Timestamp(start).date() <= ix[i] <= pd.Timestamp(end).date() and ix[i + HOLD] <= pd.Timestamp(end).date()])
    K = strikes(t, C[a], V[a], RV[a], cp); beta = E.params()["beta_vix"]
    mid0 = price(t, C[a], K, np.full(len(a), float(TAU0)), V[a], RV[a], cp); paid = mid0 * (1 + COST)
    res = {k: np.full(len(a), np.nan) for k in TARGETS}; hitday = {k: np.zeros(len(a), int) for k in TARGETS}
    ext = H if cp == "C" else L
    for j in range(1, HOLD + 1):
        i = a + j; tau = float(TAU0 - j)
        vo = V[i - 1] * (O[i] / C[i - 1]) ** beta; vx = V[i - 1] * (ext[i] / C[i - 1]) ** beta
        po = price(t, O[i], K, np.full(len(a), tau + 0.54), vo, RV[i - 1], cp); px = price(t, ext[i], K, np.full(len(a), tau + 0.27), vx, RV[i - 1], cp)
        pc = price(t, C[i], K, np.full(len(a), tau), V[i], RV[i], cp); px = np.maximum(np.maximum(px, po), pc)
        for k, m in TARGETS.items():
            if m is None: continue
            tgt = paid * m; live = np.isnan(res[k]); g = live & gap & (po * (1 - COST) >= tgt)
            res[k][g] = po[g] * (1 - COST) / paid[g] - 1; hitday[k][g] = j
            h = np.isnan(res[k]) & (px >= tgt * 1.01); res[k][h] = m - 1; hitday[k][h] = j
        if j == HOLD:
            for k in TARGETS:
                o = np.isnan(res[k]); res[k][o] = np.maximum(np.minimum(pc[o] * (1 - COST), pc[o] - MINHALF * paid[o]), 0) / paid[o] - 1
    out = pd.DataFrame({"date": ix[a], "ticker": t, "cp": cp, "K": K, "S": C[a], "vix": V[a], "paid": paid, **{k: 100 * (v - 2 * FEE) for k, v in res.items()}, "hit50": hitday["T50"]})
    return out


def report(start="2005-01-03", end="2017-12-31"):
    """Direction check for the spec's rule 4: every session is an entry, averaged by month. $ on a $55 option."""
    X = pd.concat([run(t, c, start, end) for t in ("SPY", "QQQ", "IWM") for c in "CP"]); X["ym"] = [d.year * 100 + d.month for d in X.date]
    def line(nm, g):
        o = []
        for a in ("T100", "T200", "NONE"):
            m = (g[a] - g.T50).groupby(g.ym).mean(); o.append(f"{a}-T50 {.55*(g[a]-g.T50).mean():+6.2f} (t {m.mean()/(m.std()/len(m)**.5):+.1f})")
        print(f"{nm:10s} n={len(g):6d} T50 {.55*g.T50.mean():+6.2f} ({100*(g.T50>0).mean():.0f}% win)  " + "  ".join(o))
    for c, nm in (("C", "calls"), ("P", "puts")):
        line("all " + nm, X[X.cp == c]); [line(f"  {t} {nm}", X[(X.cp == c) & (X.ticker == t)]) for t in ("SPY", "QQQ", "IWM")]


if __name__ == "__main__": report()
