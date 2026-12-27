"""Contracts for the drop-day call test (desk/specs/closest_kinds_2026-12-27.md, test 1). Uses closes, VIX and past volatility up to the drop day only.
    python3 plan.py     writes days.csv (one line per drop day: fund, drop, expiry, allowed strikes) and lookups.csv (one line per contract lookup)
The strike picker and the yearly correction to implied vol are the ones of the sell-rule test (../exit_rule/plan.py)."""
import csv, glob, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, os.path.join(LAB, "strategies", "exit_rule"))
import importlib.util
spec = importlib.util.spec_from_file_location("sell_plan", f"{LAB}/strategies/exit_rule/plan.py"); P = importlib.util.module_from_spec(spec); spec.loader.exec_module(P)
M, E, FIX = P.M, P.E, P.FIX
FIRST, LASTDAY, GAP, DROP = "2018-02-01", "2026-12-11", 10, -0.01


def fridays(days):
    """Last session of every calendar week, so a Friday or the Thursday before a Friday holiday."""
    s = pd.Series(days, index=pd.to_datetime([str(d) for d in days])); return set(s.groupby(s.index.to_period("W")).max())


def main():
    days = [d for d in E._sessions() if str(d) <= LASTDAY]; at = {d: i for i, d in enumerate(days)}; fri = fridays(days); out = []
    for t in ("IWM", "SPY"):
        d = M.data(t); c = d["close"]; r = c / c.shift(1) - 1; last = -99
        for x in d.index:
            i = at.get(x)
            if i is None or str(x) < FIRST or not r[x] <= DROP or i - last <= GAP: continue
            e = min((days[j] for j in range(i + 12, min(i + 19, len(days))) if days[j] in fri), key=lambda q: (abs(at[q] - i - 15), at[q]), default=None)
            if e is None: continue                                   # expiry after the last day on file
            last = i; n = at[e] - i; row = d.loc[x]; ks = np.arange(np.ceil(row.close * 1.003), row.close * 1.35); o = np.ones_like(ks); T = n * 1.45 / 365
            sig, _ = E.model_iv(t, row.close * o, ks, n * o, row.vix * o, T_cal=T, rv20=row.rv * o); F = row.close * np.exp((E.R - E.Q[t]) * T)
            p = E._black(F, ks, sig * FIX[t][x.year] * np.sqrt(n / 252), np.exp(-E.R * T), np.ones(len(ks), bool)); err = np.log(p / (M.RATIO[t] * row.close))
            ok = [(k, abs(z)) for k, z in zip(ks, err) if abs(z) <= np.log(1.35)] or [(ks[np.argmin(abs(err))], 0.0)]; ok.sort(key=lambda q: q[1])
            out.append(dict(ticker=t, drop_day=str(x), drop=round(r[x], 5), close=row.close, expiry=str(e), sessions=n, strikes=" ".join(f"{k:.0f}" for k, _ in ok)))
    D = pd.DataFrame(out); have = {}
    for f in glob.glob(f"{LAB}/realopt/raw/*_ids.csv"):
        for q in csv.DictReader(open(f)):
            if len(q["id"] or "") == 36 and q["type"] == "call": have[(os.path.basename(f)[:3], q["expiry"], float(q["strike"] or q["plan_strike"]))] = q["id"]
    for q in csv.DictReader(open(f"{LAB}/strategies/exit_rule/contracts.csv")):
        if len(q["id"]) == 36 and q["type"] == "call": have[(q["ticker"], q["expiry"], float(q["strike"]))] = q["id"]
    D["strike"], D["id"] = "", ""
    for i, q in D.iterrows():
        for k in q.strikes.split():
            if (q.ticker, q.expiry, float(k)) in have: D.at[i, "strike"], D.at[i, "id"] = k, have[(q.ticker, q.expiry, float(k))]; break
    look = []
    for t in ("IWM", "SPY"):
        left = {i: {float(k): n for n, k in enumerate(q.strikes.split())} for i, q in D[(D.ticker == t) & (D.id == "")].iterrows()}
        while left:                                                  # greedy: the strike that serves the most days, then the best fit
            ks = sorted({k for v in left.values() for k in v}); best = max(ks, key=lambda k: (sum(k in v for v in left.values()), k % 5 == 0, -np.mean([v[k] for v in left.values() if k in v])))
            mine = [i for i, v in left.items() if best in v]; look.append((t, f"{best:.4f}", ",".join(sorted({D.at[i, "expiry"] for i in mine}))))
            for i in mine: D.at[i, "strike"] = f"{best:.0f}"; left.pop(i)
    D.to_csv(f"{HERE}/days.csv", index=False); pd.DataFrame(look, columns=["ticker", "strike", "expirations"]).to_csv(f"{HERE}/lookups.csv", index=False)
    print("drop days", D.groupby("ticker").size().to_dict(), "| 1.5% or worse", D[D["drop"] <= -0.015].groupby("ticker").size().to_dict(), "| sessions to expiry", D.sessions.value_counts().sort_index().to_dict())
    print("id already on file", int((D.id != "").sum()), "| lookups", len(look), "for", int((D.id == "").sum()), "contracts | years", D.drop_day.str[:4].value_counts().sort_index().to_dict())


if __name__ == "__main__": main()
