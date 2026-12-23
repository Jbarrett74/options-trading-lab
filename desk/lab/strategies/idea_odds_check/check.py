"""Would tools/idea_odds.py have picked better trades? About 30 seconds. Result: desk/results/idea_odds_check.md
Past IWM and SPY options at real prices (exit_rule/trades.csv: sold at +50%, else 3 sessions before expiry), judged with prices known on the entry day.
"scaled" shrinks or stretches the past moves to today's volatility. The tool says TAKE only when both versions do."""
import os, sys
from datetime import datetime, time
from multiprocessing import Pool

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools"), ROOT]
import idea_odds as I  # noqa: E402

def load(k):
    d = pd.read_csv(os.path.join(ROOT, "desk/lab/data", f"{k.lower()}_daily.csv"))
    d.index = pd.to_datetime(d["date"])
    return d[["high", "low", "close"]].astype(float).sort_index()


B = {k: load(k) for k in ("SPY", "IWM")}


def at_close(d):
    return datetime.combine(pd.Timestamp(d).date(), time(16, 0), tzinfo=I.ET)


def one(r):
    b, e = B[r["ticker"]], pd.Timestamp(r["entry"])
    past = b[(b.index <= e) & (b.index > e - pd.DateOffset(years=5))]
    assert past.index[-1] == e and len(past) > 900
    c = dict(symbol=r["ticker"], kind=r["type"], strike=r["strike"], expiry=r["expiry"], sell_by=r["last"], spot=r["S0"],
             bid=r["c0"] * 0.975, ask=r["c0"] * 1.025, earnings="none")
    out = dict(type=r["type"], entry=r["entry"], ticker=r["ticker"], strike=r["strike"], real=55 * r["T50"], won=r["T50"] > 0.4)
    j = I.judge(c, past, at_close(e))
    wild = min(j["rv20"], j["rv60"]) >= j["iv"]
    for tag, ways in (("as_is", [v[0] for v in j["odds"].values()]), ("scaled", list(j["now"].values()))):
        out[tag], out[tag + "_v"] = 55 * np.mean([v[1] for v in ways]) / (100 * c["ask"]), "TAKE" if wild and min(v[1] for v in ways) > 0 else "SKIP"
    out["both_v"] = j["verdict"]                                         # the tool's own answer: as is and scaled both above $0
    now, half, got = at_close(e), (c["ask"] - c["bid"]) / 2, None       # the tool's pricing on the path the ETF really took
    path = b[(b.index > e) & (b.index <= pd.Timestamp(r["last"]))]
    for d, x in path.iterrows():
        left = j["T"] - (at_close(d) - now).total_seconds() / (365 * 86400)
        if I.price(c["kind"], x["high" if c["kind"] == "call" else "low"], c["strike"], left, j["iv"]) - half >= j["sale"] - 1e-9:
            got = j["sale"]
            break
    out["path_hit"] = got is not None
    got = got if got is not None else max(float(I.price(c["kind"], path["close"].iloc[-1], c["strike"], left, j["iv"])) - half, 0)
    out["path"] = 55 * (got - c["ask"]) / c["ask"] - 0.08
    return out


if __name__ == "__main__":
    t = pd.read_csv(os.path.join(ROOT, "desk/lab/strategies/exit_rule/trades.csv"), dtype={"expiry": str, "entry": str, "last": str})
    t = t[t.ticker.isin(["SPY", "IWM"])]
    with Pool(min(4, os.cpu_count() or 1)) as p:
        x = pd.DataFrame(p.map(one, t.to_dict("records"), chunksize=6))
    late = x.entry >= "2022"
    print("dollars on a $55 option,", x.entry.min(), "to", x.entry.max())
    for name, g in [(f"{k} {n}", x[(x.type == k) & m]) for k in ("call", "put") for n, m in (("all", late | ~late), ("2018-21", ~late), ("2022-26", late))]:
        print(f"{name:<13} n {len(g):>3} | real {g.real.mean():+7.2f} hit {100 * g.won.mean():.0f}% | forecast {g.as_is.mean():+7.2f}, scaled {g.scaled.mean():+7.2f} | "
              f"tool on the real path {g.path.mean():+7.2f} hit {100 * g.path_hit.mean():.0f}%")
    for k, g in x.groupby("type"):
        for tag in ("as_is", "scaled"):
            top, q = g[tag] >= g[tag].median(), g[g[tag + "_v"] == "TAKE"]
            print(f"{k} {tag}: TAKE {len(q)} of {len(g)}, real {q.real.mean():+.2f} | better half {g[top].real.mean():+.2f}, worse half {g[~top].real.mean():+.2f} | "
                  f"rank correlation {g[tag].corr(g.real, method='spearman'):+.2f}")
    for tag in ("as_is", "both"):
        print(f"TAKE, {tag}:", x[x[tag + "_v"] == "TAKE"][["ticker", "type", "strike", "entry", "real"]].to_dict("records"))
