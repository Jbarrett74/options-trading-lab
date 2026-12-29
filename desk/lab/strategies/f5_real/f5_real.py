"""F5 of fear_indexes on real option closes from 2018 on. Rules: desk/specs/f5_real_2026-12-29.md.
    python3 f5_real.py days     the trades to price: buy day, expiry, strikes to try (no result of any kind)
    python3 f5_real.py          the test"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, "..")
for p in ("fear_indexes", "exit_rule"): sys.path.insert(0, os.path.join(S, p))
import real as RL, signals as F, term as T
E, M = RL.E, T.M; IX = list(F.IX); POS = {d: i for i, d in enumerate(IX)}; HOLD = 5; START = F.day("2018-01-01")


def entries(sig):
    """Signal at a close, buy at the next close, no new buy before the last one is sold."""
    out, free = [], -1
    for d in sorted(x for x in sig if x >= START):
        b = POS[d] + 1
        if b >= free and b + HOLD < len(IX): out.append((d, IX[b])); free = b + HOLD
    return out


def days():
    co, _, mean, _ = T.fit(T.closes()); D = M.data("SPY"); rows = []
    for sig, buy in entries(F.f5()):
        fr = buy + pd.Timedelta(days=21); fr = min((fr + pd.Timedelta(days=k) for k in range(-3, 4)), key=lambda z: z.weekday() != 4)
        e = max(x for x in IX if x <= fr) if fr <= IX[-1] else F.day("2026-12-24") if str(fr) == "2026-12-25" else fr; left = int(np.busday_count(buy, e)) if fr > IX[-1] else POS[e] - POS[buy]
        r = D.loc[buy]; ks = np.arange(np.ceil(r.close * 1.002), r.close * 1.3); o = np.ones_like(ks); g = np.exp(co[1] * (T.NEAR[buy] - mean)) if T.NEAR[buy] == T.NEAR[buy] else 1
        Tm = left * 1.45 / 365; vol = E.model_iv("SPY", r.close * o, ks, left * o, r.vix * o, T_cal=Tm, rv20=r.rv * o)[0] * M.IVFIX["SPY", "C"] * g
        p = E._black(r.close * np.exp((E.R - E.Q["SPY"]) * Tm), ks, vol * np.sqrt(left / 252), np.exp(-E.R * Tm), np.ones(len(ks), bool)); near = np.argsort(abs(np.log(p / (M.RATIO["SPY"] * r.close))))[:4]
        rows.append({"ticker": "SPY", "drop_day": str(buy), "signal": str(sig), "expiry": str(e), "left": left, "strike": f"{ks[near[0]]:.0f}", "strikes": " ".join(f"{ks[i]:.0f}" for i in near), "id": ""})
    d = pd.DataFrame(rows); d.to_csv(f"{HERE}/days.csv", index=False); print(len(d), "trades,", d.left.min(), "to", d.left.max(), "sessions left, by year", d.drop_day.str[:4].value_counts().sort_index().to_dict())


def price(rows, **kw):
    """rows: (buy date, expiry, strike, {date: (high, low, close)}). Dollars on a $55 option."""
    U = E._daily("SPY"); U = U[~U.index.duplicated()].sort_index(); out, miss = [], []
    for buy, exp, k, b in rows:
        i = POS[buy]; w = IX[i:i + HOLD + 1]; bar = [b.get(str(x)) for x in w]; und = [tuple(U.loc[x, ["open", "high", "low", "close"]].astype(float)) for x in w]
        if bar[0] is None: miss.append((str(buy), "no real close on the buy day")); continue
        x = bar[0][2] / (RL.RATIO["SPY"] * und[0][3])
        if not .4 <= x <= 2.5 or bar[0][2] < .08: miss.append((str(buy), f"price {x:.2f} times the target")); continue
        RL.ENTRY = POS[exp] - i if exp in POS else int(np.busday_count(buy, exp)); t = RL.trade(bar, und, float(k), "call", E.Q["SPY"], gap=False, **kw)
        if t is None: miss.append((str(buy), "price below intrinsic value")); continue
        out.append({"buy": buy, "r": 55 * t["T50"], "own": 55 * t["own_T50"], "how": t["how_T50"], "x": x, "up": und[-1][3] > und[0][3], "nobar": sum(z is None for z in bar)})
    return pd.DataFrame(out), miss


def load(folder):
    c = pd.read_csv(f"{S}/{folder}/contracts.csv"); c = c[c.id.notna() & (c.ticker == "SPY")]; c = c[c.type == "call"] if "type" in c else c
    b = pd.read_csv(f"{S}/{folder}/bars.csv.gz"); b = b[(b.interpolated == 0) & b.close.notna()]; B = {i: {r.date: (r.high, r.low, r.close) for r in g.itertuples()} for i, g in b.groupby("id")}; return c, B


def st(s): return (s.mean(), s.mean() / (s.std(ddof=1) / len(s) ** .5), len(s)) if len(s) > 2 else (np.nan, np.nan, len(s))
def welch(a, b): return (a.mean() - b.mean()) / (a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)) ** .5


def main():
    c, B = load("f5_real"); f5 = [(F.day(r.drop_day), F.day(r.expiry), r.strike, B.get(r.id, {})) for r in c.itertuples()]; hit = {b for b, *_ in f5}
    c, B = load("exit_rule"); base = [(IX[POS[F.day(r.expiry)] - 15], F.day(r.expiry), r.strike, B.get(r.id, {})) for r in c.itertuples() if F.day(r.expiry) in POS]; base = [z for z in base if z[0] not in hit and z[0] >= START]
    f = lambda n, s: "{:34s} n {:3d} mean {:+6.2f} t {:+5.2f} won {:3.0f}%".format(n, len(s), *st(s)[:2], 100 * (s > 0).mean())
    for nm, kw in (("DECISION: closes only", dict(rule="closes")), ("closes only, costs x1.5", dict(rule="closes", cost=.0375, half=.0075, fee=.06)), ("resting order, highs checked", dict(rule="fixed"))):
        A, m = price(f5, **kw); O, mo = price(base, **kw); print("\n" + nm); print(f("F5", A.r)); print(f("ordinary days", O.r)); print(f"F5 against ordinary t {welch(A.r, O.r):+.2f} | SPY's own luck out {A.own.mean():+.2f}, t {st(A.own)[1]:+.2f}, against ordinary t {welch(A.own, O.own):+.2f}")
        h = A.buy < F.day("2022-01-01"); print(f("  2018 to 2021", A.r[h])); print(f("  2022 to 2026", A.r[~h])); print(f("  cheating: SPY known to end higher", A.r[A.up]))
        if nm.startswith("DEC"): print("  left out", m, "| ordinary left out", len(mo), "| price against target, middle", round(A.x.median(), 2), "ordinary", round(O.x.median(), 2), "| sales", A.how.value_counts().to_dict(), "| sessions without a price", A.nobar.sum(), "| worst", round(A.r.min(), 2), "| without the best 5", round(A.r.sort_values()[:-5].mean(), 2)); A.to_csv(f"{HERE}/trades.csv", index=False, float_format="%.4f")
    full = sorted(F.f5()); keep = F.X.copy()
    for cut in ("2019-06-28", "2022-06-30", "2024-12-31"):
        F.X = keep[keep.index <= F.day(cut)]; F.IX = np.array(F.X.index); print("data cut at", cut, "gives the same signals:", sorted(F.f5()) == [d for d in full if d <= F.day(cut)])


if __name__ == "__main__": days() if sys.argv[1:] == ["days"] else main()
