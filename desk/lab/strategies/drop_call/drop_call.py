"""Test 1 of desk/specs/closest_kinds_2026-12-27.md: a cheap call after a sharp drop, at real option prices.
    python3 drop_call.py            the table and the verdicts
Reads days.csv, contracts.csv and bars.csv.gz (plan.py, pull.py). Fills, costs and the +50% sale are trade() of the sell-rule test."""
import csv, gzip, importlib.util, math, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); EX = os.path.join(os.path.dirname(HERE), "exit_rule"); sys.path.insert(0, EX)
s = importlib.util.spec_from_file_location("sell_real", f"{EX}/real.py"); R = importlib.util.module_from_spec(s); s.loader.exec_module(R)
E = R.E; HARD = dict(cost=.0375, half=.0075, fee=.06)
VAR = {"D1": (-0.010, 1), "D2": (-0.010, 0), "D3": (-0.015, 1), "D4": (-0.015, 0)}


def load():
    D = pd.read_csv(f"{HERE}/days.csv"); C = pd.read_csv(f"{HERE}/contracts.csv")[["ticker", "drop_day", "strike", "id"]]; D = D.drop(columns=["strike", "id"]).merge(C, on=["ticker", "drop_day"], how="left"); B = {}
    with gzip.open(f"{HERE}/bars.csv.gz", "rt") as f:
        for r in csv.DictReader(f):
            if r["interpolated"] == "0" and r["close"] not in ("", None): B.setdefault(r["id"], {})[r["date"]] = (float(r["high"]), float(r["low"]), float(r["close"]))
    return D, B


def run(D, B, wait, **kw):
    days = list(E._sessions()); at = {str(d): i for i, d in enumerate(days)}; rows, miss = [], []
    for q in D.itertuples():
        if not isinstance(q.id, str): miss.append("no contract"); continue
        i, e = at[q.drop_day] + wait, at[q.expiry]; w = days[i:e - R.LAST + 1]; d = E._daily(q.ticker); b = B.get(q.id, {}); bar = [b.get(str(x)) for x in w]; und = [tuple(d.loc[x, ["open", "high", "low", "close"]].astype(float)) for x in w]
        if bar[0] is None: miss.append("no real price on the buy day"); continue
        x = bar[0][2] / (R.RATIO[q.ticker] * und[0][3])
        if not 0.4 <= x <= 2.5 or bar[0][2] < 0.08: miss.append("price too far from the target"); continue
        R.ENTRY = e - i; t = R.trade(bar, und, float(q.strike), "call", R.Q[q.ticker], **kw)
        if t is None: miss.append("price below intrinsic value"); continue
        rows.append(dict(ticker=q.ticker, drop_day=q.drop_day, drop=q.drop, buy=str(w[0]), expiry=q.expiry, strike=q.strike, paid=bar[0][2], x=x, pnl=55 * t["T50"], luck=55 * (t["T50"] - t["own_T50"]), day=t["day_T50"], how=t["how_T50"], fund=und[-1][3] / und[0][3] - 1))
    return pd.DataFrame(rows), pd.Series(miss, dtype=str).value_counts().to_dict()


def ct(x, c):
    """Average and t clustered by c."""
    x = np.asarray(x, float); n = len(x)
    if n < 3: return float("nan"), float("nan"), float("nan")
    g = pd.Series(x - x.mean()).groupby(np.asarray(c)).sum().to_numpy(); se = math.sqrt(len(g) / (len(g) - 1) * (g ** 2).sum()) / n; return x.mean(), x.mean() / se, se


def main():
    D, B = load(); base = pd.read_csv(f"{EX}/trades.csv"); base = base[(base.type == "call") & base.ticker.isin(["IWM", "SPY"])]; m0, t0, se0 = ct(55 * base.T50, base.entry.str[:7]); print(f"ordinary days (sell-rule test): n {len(base)}, {m0:+.2f} a trade, t {t0:+.2f}")
    keep = []
    for k, (lim, wait) in VAR.items():
        T, miss = run(D[D["drop"] <= lim], B, wait); H, _ = run(D[D["drop"] <= lim], B, wait, **HARD); mon = T.buy.str[:7]; m, t, se = ct(T.pnl, mon); lm, lt, _ = ct(T.luck, mon); h = H.pnl.mean(); vs = (m - m0) / math.hypot(se, se0)
        half = [T[T.buy < "2022"].pnl.mean(), T[T.buy >= "2022"].pnl.mean()]; fund = [T[T.ticker == f].pnl.mean() for f in ("IWM", "SPY")]; ok = dict(halves=min(half) > 0, funds=min(fund) > 0, hard=h > 0, n=len(T) >= 100, t=t >= 3, beats=vs >= 2 and lt >= 2)
        print(f"\n{k}: drop {100*lim:.1f}% or worse, bought at the close {'of the next session' if wait else 'of the drop day'} | n {len(T)}, left out {miss}")
        print(f"   average {m:+.2f} on $55, t {t:+.2f}, won {100*(T.pnl>0).mean():.0f}%, margin of error {se:.2f} | hard costs {h:+.2f} | 2018-21 {half[0]:+.2f}, 2022-26 {half[1]:+.2f} | IWM {fund[0]:+.2f} (n {(T.ticker=='IWM').sum()}), SPY {fund[1]:+.2f} (n {(T.ticker=='SPY').sum()})")
        print(f"   against ordinary days {m-m0:+.2f}, t {vs:+.2f} | from the direction {lm:+.2f}, t {lt:+.2f} | from the option itself {m-lm:+.2f} | price paid x target, median {T.x.median():.2f} | sold at +50% {100*(~T.how.str.startswith('last')).mean():.0f}%")
        print("   " + ("PASS" if all(ok.values()) else "fail: " + ", ".join(a for a, b in ok.items() if not b))); keep.append(T.assign(variant=k))
    pd.concat(keep).round(5).to_csv(f"{HERE}/trades.csv", index=False)


if __name__ == "__main__": main()
