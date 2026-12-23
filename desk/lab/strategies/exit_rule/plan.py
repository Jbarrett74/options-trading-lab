"""Pick the contracts for the real-price side of the exit-rule test and group the id lookups. Uses entry-day data only.
Writes onfile.csv (contracts whose id and entry-day close are already in the repo) and lookups.csv (one line per lookup)."""
import glob, os, sys
import numpy as np, pandas as pd
from datetime import date
HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, HERE)
import model as M
E = M.E; ENTRY = 15
# real implied vol over the engine's, cheap calls, by year (iv_points.csv, real8_bars.csv, 12/22/2026 quotes; gaps filled by eye). Only used to land near the target price.
FIX = {"IWM": {2017: 1.2, 2018: 1.0, 2019: 1.0, 2020: 1.05, 2021: 1.1, 2022: 1.1, 2023: 1.4, 2024: 1.65, 2025: 1.35, 2026: 1.15},
       "SPY": {2017: 1.0, 2018: 1.12, 2019: 1.1, 2020: 1.0, 2021: 0.98, 2022: 1.0, 2023: 1.15, 2024: 1.22, 2025: 1.15, 2026: 1.1}}


def expiries():
    days = [d for d in E._sessions()]; out = []
    for y in range(2018, 2027):
        for m in range(1, 13):
            f = date(y, m, 1); f = date(y, m, 1 + (4 - f.weekday()) % 7 + 14)
            if f <= date(2026, 11, 20): out.append(max(d for d in days if d <= f))
    return days, out


def onfile():
    rd = lambda k: pd.concat([pd.read_csv(f).assign(ticker=os.path.basename(f)[:3]) for f in glob.glob(f"{LAB}/realopt/raw/*_{k}.csv")])
    P = pd.concat([pd.read_csv(f) for f in glob.glob(f"{LAB}/realopt/plans/*.csv")]); I = rd("ids"); B = rd("bars"); I["K"] = I.plan_strike.astype(float)
    L = P[P.set == "L"].assign(K=lambda d: d.strike.astype(float)).drop_duplicates(["ticker", "expiry", "type", "K"])[["ticker", "expiry", "type", "K"]]   # only strikes fixed 30 sessions before expiry
    m = I.merge(L, on=["ticker", "expiry", "type", "K"]); m = m[m.id.notna()]
    B["close"] = pd.to_numeric(B.close, errors="coerce"); B = B[B.interpolated.astype(str).isin(["0", "0.0"])]
    D = P[P.td_before == ENTRY][["ticker", "expiry", "sample_date", "spot"]].drop_duplicates()
    b = B[["id", "sample_date", "close"]].merge(m[["id", "ticker", "expiry", "type", "strike"]], on="id").merge(D, on=["ticker", "expiry", "sample_date"]).drop_duplicates("id"); b["strike"] = b.strike.astype(float)
    b = b[np.where(b.type == "call", b.strike > b.spot, b.strike < b.spot) & (b.close >= .08)]; b["x"] = b.close / (b.ticker.map(M.RATIO) * b.spot); b["err"] = abs(np.log(b.x))
    b = b.sort_values("err").drop_duplicates(["ticker", "expiry", "type"]); return b[b.x.between(.4, 2.5)].sort_values(["ticker", "type", "expiry"])


if __name__ == "__main__":
    of = onfile(); of.drop(columns="err").round(4).to_csv(f"{HERE}/onfile.csv", index=False); have = set(zip(of.ticker, of.expiry, of.type)); days, ex = expiries(); cand = []
    for t in ("IWM", "SPY"):
        d = M.data(t)
        for e in ex:
            if (t, str(e), "call") in have: continue
            s = days[days.index(e) - ENTRY]; r = d.loc[s]; ks = np.arange(np.ceil(r.close * 1.005), r.close * 1.3); o = np.ones_like(ks)
            T = ENTRY * 1.45 / 365; sig, _ = E.model_iv(t, r.close * o, ks, ENTRY * o, r.vix * o, T_cal=T, rv20=r.rv * o); F = r.close * np.exp((E.R - E.Q[t]) * T)
            p = E._black(F, ks, sig * FIX[t][s.year] * np.sqrt(ENTRY / 252), np.exp(-E.R * T), np.ones(len(ks), bool)); err = np.log(p / (M.RATIO[t] * r.close))
            ok = [(k, abs(z)) for k, z in zip(ks, err) if abs(z) <= np.log(1.35)] or [(ks[np.argmin(abs(err))], 0)]
            cand.append((t, str(e), dict(ok)))
    look = []
    for t in ("IWM", "SPY"):
        left = {e: c for tt, e, c in cand if tt == t}
        while left:                                            # greedy: the strike that serves the most months, then the best fit
            ks = sorted({k for c in left.values() for k in c}); best = max(ks, key=lambda k: (sum(k in c for c in left.values()), k % 5 == 0, -np.mean([c[k] for c in left.values() if k in c])))
            es = sorted(e for e, c in left.items() if best in c); look.append((t, "call", f"{best:.4f}", ",".join(es))); [left.pop(e) for e in es]
    pd.DataFrame(look, columns=["ticker", "type", "strike", "expirations"]).to_csv(f"{HERE}/lookups.csv", index=False)
    print("on file:", of.groupby(["ticker", "type"]).size().to_dict(), "| new contracts:", len(cand), "in", len(look), "lookups")
