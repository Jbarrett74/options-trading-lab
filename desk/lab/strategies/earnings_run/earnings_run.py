"""Test 1 of desk/specs/batch_2026-12-27.md: options bought ahead of an earnings report, on real daily closes.

    python3 desk/lab/strategies/earnings_run/earnings_run.py prices_2025.csv [prices_2026.csv] [--csv out.csv]

One row per report in the price files: stock and option closes on day 10, day 5, the last close before and the first close
after. A price counts as missing when it is 0.02 or less with the strike within 3% of the stock (a placeholder Robinhood
shows on the first day a strike exists), or when call minus put is more than 2% of the stock away from stock minus strike.
"""
import argparse, os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
WINDOWS = (("two weeks before", "day10", "before", (1, 2, 3, 10)), ("one week before", "day5", "before", (4, 5, 6, 11)),
           ("through the report", "before", "after", (7, 8, 9, 12)))


def clean(T):
    T, dropped = T.copy(), {}
    for k in ("day10", "day5", "before", "after"):
        c, p, s = T["call_" + k], T["put_" + k], T["stock_" + k]
        near = (T.strike / s - 1).abs() < 0.03
        bad = (near & ((c <= .02) | (p <= .02))) | (((c - p) - (s - T.strike)).abs() > .02 * s)
        dropped[k] = (int(c.isna().sum()), T.loc[bad, "event"].tolist())
        T.loc[bad, ["call_" + k, "put_" + k]] = np.nan
    return T, dropped


def cost(p, m):
    return m * (np.maximum(.015, .0125 * p) + .0004)


def result(buy, sell, m):
    """Return on the money paid. m = 0 before costs, 1 base, 1.5 hard."""
    return np.maximum(sell - cost(sell, m), 0) / (buy + cost(buy, m)) - 1


def tstat(x, week):
    x = x.dropna(); u = (x - x.mean()).groupby(week[x.index]).sum(); g = len(u)
    return x.mean() / (np.sqrt((u ** 2).sum() * g / (g - 1)) / len(x))


def variants(T, m):
    out = {}
    for name, a, b, ids in WINDOWS:
        ca, cb, pa, pb = (T[k] for k in ("call_" + a, "call_" + b, "put_" + a, "put_" + b))
        C, P = result(ca, cb, m), result(pa, pb, m)
        both = (np.maximum(cb - cost(cb, m), 0) + np.maximum(pb - cost(pb, m), 0)) / (ca + cost(ca, m) + pa + cost(pa, m)) - 1
        up = T["up_" + a] == 1
        ok = C.notna() & P.notna()                 # the same reports for all four lines of a window
        for i, side, r, other in ((ids[0], "call", C, P), (ids[1], "put", P, C), (ids[2], "both", both, None),
                                  (ids[3], "with the trend", C.where(up, P), P.where(up, C))):
            out[f"E{i}"] = (name, side, r.where(ok), None if other is None else other.where(ok), T[b])
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("files", nargs="+"); ap.add_argument("--csv"); ap.add_argument("--judge", nargs="*", default=[])
    a = ap.parse_args()
    T = pd.concat([pd.read_csv(f if os.path.exists(f) else os.path.join(HERE, f)) for f in a.files], ignore_index=True)
    T, dropped = clean(T)
    print(len(T), "reports,", T.report.min(), "to", T.report.max())
    print("prices missing or broken:", {k: f"{n} not listed, dropped {b}" for k, (n, b) in dropped.items()})
    V, rows = {m: variants(T, m) for m in (0, 1, 1.5)}, []
    for k in sorted(V[1], key=lambda s: int(s[1:])):
        name, side, r, other, sold = V[1][k]
        week = pd.to_datetime(sold).dt.strftime("%G-%V"); x = r.dropna()
        gate = "" if other is None else round(tstat((r - other) / 2, week), 2)
        rows.append(dict(variant=k, window=name, side=side, n=len(x), before_costs=round(55 * V[0][k][2].mean(), 2),
                         base=round(55 * x.mean(), 2), t=round(tstat(r, week), 2), hard=round(55 * V[1.5][k][2].mean(), 2),
                         wins=round(100 * (x > 0).mean()), median=round(55 * x.median(), 2), beats_opposite_t=gate,
                         best_5_removed=round(55 * x.sort_values()[:-5].mean(), 2)))
    R = pd.DataFrame(rows); print("dollars per $55 option, t by week of sale"); print(R.to_string(index=False))
    if a.csv:
        R.to_csv(a.csv, index=False)
    for k in a.judge:                              # the pass bar of the plan, step 3 and 4
        _, _, r, other, sold = V[1][k]; hard = V[1.5][k][2]; day = pd.to_datetime(T.report); week = pd.to_datetime(sold).dt.strftime("%G-%V")
        part = {"2025": day.dt.year == 2025, "Jan-Jun 2026": (day.dt.year == 2026) & (day.dt.month <= 6),
                "Jul-Dec 2026": (day.dt.year == 2026) & (day.dt.month > 6), "2026": day.dt.year == 2026, "all": day.dt.year > 0}
        print(k); got = {}
        for name, m in part.items():
            x = r[m].dropna(); got[name] = x.mean()
            print(f"  {name:13s} n {len(x):3d}  base {55 * x.mean():+7.2f}  t {tstat(r[m], week):+5.2f}  hard {55 * hard[m].mean():+7.2f}  wins {100 * (x > 0).mean():.0f}%")
        t, n = tstat(r, week), int(r.notna().sum()); beat = None if other is None else tstat((r - other) / 2, week)
        gates = {"Jan-Jun 2026 above 0": got["Jan-Jun 2026"] > 0, "Jul-Dec 2026 above 0": got["Jul-Dec 2026"] > 0, "hard costs above 0": hard.mean() > 0,
                 "n 100": n >= 100, "t 3.0": t >= 3, "beats the opposite by t 2": beat is None or beat >= 2}
        print("  " + ("PASS" if all(gates.values()) else "FAIL"), {g: bool(v) for g, v in gates.items()}, "beats opposite t", None if beat is None else round(beat, 2))


if __name__ == "__main__":
    main()
