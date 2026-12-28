"""desk/specs/calm_stretch_2026-12-28.md: do options bought after 30 calm sessions pay on names M8 was never tried on?
    python3 calm_stretch.py
Prices and Cboe implied volatility indexes come from ../cheap_options (test 5 of closest_kinds)."""
import math, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "cheap_options"))
from cheap_options import C, V, T as MONTH, r, ct, day, quarter, PER, BASE, HARD  # noqa: E402

NAMES, INDEX = [s for s in C.columns if s != "SPY"], ["QQQ", "IWM", "DIA"]
RUN, SOLD, LEFT, COPIES = 30, 10, 16 / 365, 1000
cdf = np.vectorize(lambda x: .5 * (1 + math.erf(x / math.sqrt(2))))


def pair(s, v, T):
    """Value of a call and a put with strike 1 on a stock at s, no rates."""
    w = v * math.sqrt(T); d1 = (np.log(s) + w * w / 2) / w; d2 = d1 - w
    return s * (2 * cdf(d1) - 1) - (2 * cdf(d2) - 1)


def build(V):
    """Everything that depends on the implied volatility indexes. Values at or below zero are faults in the source file (amendment 1)."""
    global COST, WORTH, GROSS, KNOWN, CALM, IV
    IV = V = V.where(V > 0); COST = pd.DataFrame(pair(np.ones(C.shape), (V / 100).to_numpy(), MONTH), index=C.index, columns=C.columns)
    sold = pair((C.shift(-SOLD) / C).to_numpy(), (V.shift(-SOLD) / 100).to_numpy(), LEFT)
    WORTH = dict(end=(C.shift(-21) / C - 1).abs(), sale=pd.DataFrame(sold, index=C.index, columns=C.columns)); GROSS = {k: 55 * (x / COST - 1) for k, x in WORTH.items()}
    implied = V / 100 / math.sqrt(252); usual = implied.rolling(756, min_periods=504).mean().shift(1); move = r.abs(); level = dict(usual=1.0 * usual, expected=1.5 * implied.shift(1))
    KNOWN = {k: (move.notna() & x.notna()).rolling(RUN).sum().eq(RUN) for k, x in level.items()}
    CALM = {k: (move.le(x) & move.notna() & x.notna()).rolling(RUN).sum().eq(RUN) for k, x in level.items()}


def net(k, c): return GROSS[k] - 55 * c - (55 * c * WORTH[k] / COST if k == "sale" else 0)


TEST = dict(Z1=("usual", "end"), Z2=("usual", "sale"), Z3=("expected", "end"), Z4=("expected", "sale"))
SAY = dict(usual="30 sessions under the usual implied move", expected="30 sessions under 1.5 times the move implied the evening before", end="held 21 sessions", sale="sold after 10")


def measure(S, ok, k, a, b, cols, copies=0, seed=1):
    m = (day >= a) & (day <= b); g = GROSS[k].loc[m, cols].where(ok.loc[m, cols]); e = (g - g.mean()).to_numpy(); s = (S.loc[m, cols] & g.notna()).to_numpy()
    i, j = np.nonzero(s); q = quarter[m][i]
    if len(i) < 30: return dict(n=len(i))
    base, hard = (net(k, c).loc[m, cols].to_numpy()[i, j] for c in (BASE, HARD)); n, t = ct(base, q); ex, te = ct(e[i, j], q)
    d = dict(n=len(i), quarters=len(set(q)), names=len(set(j)), net=n, t=t, hard=hard.mean(), extra=ex, te=te, won=100 * (base > 0).mean(), ordinary=np.nanmean(net(k, BASE).loc[m, cols].where(g.notna()).to_numpy()))
    if copies:
        rng, raw, L = np.random.default_rng(seed), S.loc[m, cols].to_numpy(), int(m.sum()); val = np.isfinite(e); z = np.where(val, e, 0.0); out = []
        for h in rng.integers(40, L - 40, copies):
            x = np.roll(raw, h, axis=0) & val; c = x.sum(); out += [(z * x).sum() / c] if c else []
        d["beats"] = 100 * np.mean(ex > np.array(out)); d["top5"] = np.quantile(out, .95)
    return d


def show(name, d):
    if "net" not in d: return print(f"   {name:34s} {d['n']} buys, too few")
    print(f"   {name:34s} {d['n']:5d} buys, {d['quarters']:2d} quarters, {d['names']:2d} names | {d['net']:+6.2f} on $55, t {d['t']:+.2f}, hard costs {d['hard']:+6.2f}, won {d['won']:.0f}% | ordinary {d['ordinary']:+6.2f}, extra {d['extra']:+6.2f}, t {d['te']:+.2f}" + (f", beats {d['beats']:.1f}% of moved copies (95% line {d['top5']:+.2f})" if "beats" in d else ""))


def checks():
    a, b = PER["design"]; rng = np.random.default_rng(1); print("checks, design years:")
    same = pd.DataFrame(pair(np.ones(C.shape), (IV / 100).to_numpy(), 30 / 365), index=C.index, columns=C.columns); print(f"   an option sold the moment it is bought returns {float((same / COST).stack().min()):.4f} to {float((same / COST).stack().max()):.4f} of its price, worst trade {min(float(g.stack().min()) for g in GROSS.values()):.1f} on $55")
    for k, n in (("end", 21), ("sale", SOLD)):
        fut = r.rolling(n).std().shift(-n) * math.sqrt(252) * 100; x = IV / fut; every = IV.notna(); show(f"cheating, {SAY[k]}", measure(x.le(x.quantile(.2)), every, k, a, b, NAMES)); show(f"random 20%, {SAY[k]}", measure(pd.DataFrame(rng.random(C.shape) < .2, index=C.index, columns=C.columns), every, k, a, b, NAMES))


def main():
    build(V); checks(); a, b = PER["design"]; passed, hint = [], []
    for z, (c, k) in TEST.items():
        print(f"{z} {SAY[c]}, {SAY[k]}"); d = measure(CALM[c], KNOWN[c], k, a, b, NAMES, COPIES); w = measure(CALM[c], KNOWN[c], k, a, b, [s for s in NAMES if s not in INDEX])
        show("design", d); show("  without QQQ, IWM, DIA", w); show("  SPY, for information", measure(CALM[c], KNOWN[c], k, a, b, ["SPY"]))
        better = d["extra"] > 0 and d["te"] >= 2 and d["beats"] > 95 and w["extra"] > 0; good = better and d["n"] >= 100 and d["quarters"] >= 10 and d["net"] > 0 and d["hard"] > 0 and d["t"] >= 3
        print("   design:", "PASS" if good else "fail, a hint" if better else "fail"); passed += [z] if good else []; hint += [z] if better and not good else []
        if good:
            for p in ("validation", "holdout"): show(p, measure(CALM[c], KNOWN[c], k, *PER[p], NAMES, COPIES))
    print("passed design:", passed or "none", "| hints:", hint or "none")
    mid = V.where(V > 0).rolling(5, center=True, min_periods=3).median(); build(V.where((V / mid).ge(1 / 1.6) & (V / mid).le(1.6))); print("for information, without odd index values:")
    for z, (c, k) in TEST.items(): show(z, measure(CALM[c], KNOWN[c], k, a, b, NAMES, COPIES))


if __name__ == "__main__": main()
