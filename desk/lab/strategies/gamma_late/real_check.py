"""Gate 5 of gamma_late: reprice recent trigger days on real Robinhood 5-minute option bars and compare with the model.

python3 real_check.py save    copy the 5-minute option and SPY bars out of data/archive into real_bars_5min.csv
python3 real_check.py [day]   reprice every trigger day in that file, from that day on

Buy at the 15:30 ET price plus $0.01, sell at the last price before 16:00 minus $0.01, $0.04 fees each way.
The option bars are marks, not trades or quotes. Some last marks are a few minutes old, so a second exit is shown:
the chosen strike repriced at SPY's last price with the median volatility of its neighbours.
"""
import gzip, glob, json, math, os, sys
from datetime import date
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import run as RUN
FS = RUN.FS
OUT = os.path.join(HERE, "real_bars_5min.csv")
# official closes, Robinhood daily bars pulled 2026-12-22
CLOSE = {"2026-12-10": 703.50, "2026-12-11": 705.29, "2026-12-14": 697.43, "2026-12-15": 688.57, "2026-12-16": 696.15, "2026-12-17": 719.14}
VIX = json.load(open(os.path.join(HERE, "vix_recent.json")))


def save():
    rows = []
    for f in sorted(glob.glob(os.path.join(RUN.D.REPO, "data/archive/robinhood/*.jsonl.gz"))):
        for l in gzip.open(f, "rt"):
            r = json.loads(l)
            if r["tool"] not in ("get_option_historicals", "get_equity_historicals") or r["input"].get("interval") != "5minute":
                continue
            try:
                o = json.loads(r["output"]) if isinstance(r["output"], str) else r["output"]
            except ValueError:
                continue  # an error message was saved instead of data
            for x in (o.get("data") or {}).get("results") or []:
                sym = x.get("occ_symbol") or x["symbol"]
                if not sym.startswith("SPY"):
                    continue
                for b in x["bars"]:
                    if not b.get("interpolated") and b["begins_at"][11:16] in ("20:25", "20:30", "20:55") and b["begins_at"][:10] >= "2026-12-10":
                        rows.append((b["begins_at"][:10], b["begins_at"][11:16], sym, float(b["open_price"]), float(b["close_price"])))
    d = pd.DataFrame(rows, columns=["day", "utc", "symbol", "open", "close"]).drop_duplicates(["day", "utc", "symbol"], keep="last")
    keep = d[d.symbol.str.len() > 3].day.unique()
    d[d.day.isin(keep)].sort_values(["day", "symbol", "utc"]).to_csv(OUT, index=False)
    print(d[d.day.isin(keep)].groupby("day").symbol.nunique())


def main():
    d = pd.read_csv(OUT); g = RUN.D.gamma(); out = []; err = []
    d = d[d.day >= (sys.argv[1] if len(sys.argv) > 1 else "2026-12-10")]
    for day, x in d.groupby("day"):
        spy = x[x.symbol == "SPY"].set_index("utc"); o = x[x.symbol != "SPY"].copy()
        if o.empty or "20:30" not in spy.index:
            continue
        prev = max(k for k in CLOSE if k < day); sig, ent, ex = spy.close["20:25"], spy.open["20:30"], spy.close["20:55"]
        r = sig / CLOSE[prev] - 1; call = r > 0
        o["exp"] = "20" + o.symbol.str[6:8] + "-" + o.symbol.str[8:10] + "-" + o.symbol.str[10:12]
        o["K"], o["call"] = o.symbol.str[13:].astype(float) / 1000, o.symbol.str[12] == "C"
        o = o[(o.call == call) & (o.exp == o.exp.min())]
        a, b = o[o.utc == "20:30"].set_index("K").open, o[o.utc == "20:55"].set_index("K").close
        d0 = date.fromisoformat(day); T = (date.fromisoformat(o.exp.iloc[0]) - d0).days / 365
        v0, pc = VIX[day]; vx = lambda s: v0 * (s / pc) ** RUN.E.params()["beta_vix"]
        t0 = (1 - RUN.PAR["w_on"]) * 30 / 390 + 1
        ks = np.array(sorted(a.index, reverse=not call))
        fit = [k for k in ks if a[k] + 0.01 <= RUN.MAX_ASK + 1e-9 and (k > ent if call else k < ent)]
        if not fit:
            continue  # the saved bars do not hold the contract the rule would buy
        k = fit[0]; edge = k == ks[0]
        F1 = ex * math.exp((RUN.R - RUN.Q) * T)
        iv = {j: FS.impl(b[j], F1, j, call) for j in ks if j in b.index}
        near = np.median([iv[j] for j in iv if abs(j - k) <= 3 and iv[j] == iv[j]]); smooth = float(FS.bs(F1, k, near, call))
        m0 = float(RUN.mid(ent, k, vx(ent), t0, T, False, call)[0]); m1 = float(RUN.mid(ex, k, vx(ex), 1.0, T, False, call)[0])
        row = pd.Series(dict(day=day, prev=CLOSE[prev], entry=ent, exit=ex, next=date.fromisoformat(o.exp.iloc[0])))
        buy, sell = a[k] + 0.01, max(b[k] - 0.01, 0); RUN.E.vix_prev, keep = (lambda _d, v=v0: v), RUN.E.vix_prev
        daily = RUN.E._daily; RUN.E._daily = lambda t="SPY", p=pc, q=d0: pd.DataFrame({"prev_close": [p]}, index=[q])
        mod = RUN.trade(row, "L", call); RUN.E._daily, RUN.E.vix_prev = daily, keep
        out.append(dict(day=day, gex_bn=round(g.gex_prev.get(day, np.nan) / 1e9, 2), state=("N" if g.gex_prev.get(day) < 0 else "") + ("Q" if g.low20_prev.get(day) is True else ""),
                        r_pct=100 * r, side="call" if call else "put", spy_last30_bp=(1 if call else -1) * (ex / ent - 1) * 1e4, K=k, buy=buy, sell=sell,
                        real=100 * (sell - buy) - 0.08, real_smooth=100 * (max(smooth - 0.01, 0) - buy) - 0.08, model=mod[0], model_K=mod[2] * pc / RUN.REF, model_buy=mod[3], first_strike=edge))
        err += [(day, float(RUN.mid(ent, j, vx(ent), t0, T, False, call)[0]) - a[j], float(a[j])) for j in ks]
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
    q = pd.DataFrame(out); print(q.round(2).to_string(index=False))
    print("sum real %.0f, real with smoothed exits %.0f, model %.0f, days %d" % (q.real.sum(), q.real_smooth.sum(), q.model.sum(), len(q)))
    e = pd.DataFrame(err, columns=["day", "miss", "price"]); e = e[e.price.between(0.25, 1.0)]
    print("model minus real mark at 15:30, options priced 0.25 to 1.00:"); print(e.groupby("day").miss.agg(["size", "mean", "min", "max"]).round(3))


if __name__ == "__main__":
    save() if sys.argv[1:] == ["save"] else main()
