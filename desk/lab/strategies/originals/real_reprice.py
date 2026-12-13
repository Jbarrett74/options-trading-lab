"""Reprice sampled F1/F2 trades on real Robinhood expired-option daily bars (get_option_historicals).
Trade definition used for BOTH real and engine prices (so the comparison is like for like):
  entry at the CLOSE of the engine's entry day (daily option opens are unreliable: many 0.01 prints and
  open == close bars), same strikes, expiry = first real IWM expiry on or after the engine's expiry
  (IWM listed only Mon/Wed/Fri or Fri expiries when the engine assumed SPY's calendar);
  take profit at a later daily close when the conservative spread value >= 2x the entry debit; else
  settle at intrinsic on the expiry-day IWM close (no exit fee).
Real prices are last trades at the close, not quotes. Costs added on top of each print:
  (a) engine-fitted IWM half-width h = 0.0053 + 0.0070*p + 0.0027*p (|z| taken as 1), fitted on 644 real
      Robinhood IWM quotes (desk/lab/data/model_params.json);
  (b) harsh: max(0.02, 5% of price) per leg.
Plus $0.04 per contract per leg each way. Spreads whose entry debit is <= 0 or >= width are bad prints and
are excluded and counted."""
import math
import pandas as pd
import numpy as np
from common import E, OUT

FEE = 0.04


def hw(p, mode):
    if mode == "fit":
        return 0.0053 + 0.0070 * p + 0.0027 * p
    return max(0.02, 0.05 * p)


m = pd.read_csv(f"{OUT}/real_reprice_map.csv")
bars = pd.read_csv(f"{OUT}/real_bars.csv")
px = {(r.id8, r.date): r.close for r in bars.itertuples()}
dd = E._daily("IWM")
rows = []
for t in m.itertuples():
    a, b = t.id1[:8], t.id2[:8]
    if (a, t.entry) not in px:
        continue  # bars not fetched yet
    sess = [d for d in dd.index if t.entry <= str(d) <= t.real_expiry]
    exp = sess[-1]
    legs = [(1, t.K1, "C"), (-1, t.K2, "C")]
    W = t.K2 - t.K1
    r = dict(entry=t.entry, real_expiry=t.real_expiry, model_expiry=t.model_expiry, K1=t.K1, K2=t.K2, fins=t.fins)
    l0, s0 = px[(a, t.entry)], px[(b, t.entry)]
    r["real_mid_debit"] = l0 - s0
    if not (0 < l0 - s0 < W):
        r["status"] = "bad print"
        rows.append(r)
        continue
    r["status"] = "ok"
    for mode in ("fit", "harsh"):
        debit = (l0 + hw(l0, mode)) - (s0 - hw(s0, mode))
        pnl, why = None, "expiry"
        for d in sess[1:-1]:
            ds = str(d)
            if (a, ds) in px and (b, ds) in px:
                la, sb = px[(a, ds)], px[(b, ds)]
                val = (la - hw(la, mode)) - (sb + hw(sb, mode))
                if val >= 2 * debit:
                    pnl, why = (val - debit) * 100 - 4 * FEE, "tp " + ds
                    break
        if pnl is None:
            ST = float(dd.loc[exp, "close"])
            pnl = (E.settle_value(legs, ST) - debit) * 100 - 2 * FEE
        r[f"real_debit_{mode}"] = debit
        r[f"real_pnl_{mode}"] = pnl
        r[f"real_exit_{mode}"] = why
    # engine price of the identical trade (entry at the entry-day close, real expiry)
    de = pd.Timestamp(t.entry).date()
    S = float(dd.loc[de, "close"])
    p0 = E.price_spread("IWM", S, legs, (de, "16:00"), exp)
    debit = p0["entry"]
    pnl, why = None, "expiry"
    for d in sess[1:-1]:
        pv = E.price_spread("IWM", float(dd.loc[d, "close"]), legs, (d, "16:00"), exp)
        if pv["exit"] >= 2 * debit:
            pnl, why = (pv["exit"] - debit) * 100 - 4 * FEE, "tp " + str(d)
            break
    if pnl is None:
        pnl = (E.settle_value(legs, float(dd.loc[exp, "close"])) - debit) * 100 - 2 * FEE
    r.update(engine_mid_debit=p0["mid"], engine_debit=debit, engine_pnl=pnl, engine_exit=why, spot=S)
    rows.append(r)
d = pd.DataFrame(rows)
d.to_csv(f"{OUT}/real_reprice_trades.csv", index=False, float_format="%.4f")
ok = d[d.status == "ok"]


def st(x):
    x = np.asarray(x, float)
    return f"n={len(x)} mean={x.mean():+.2f} median={np.median(x):+.2f} win={np.mean(x > 0):.0%} t={x.mean() / (x.std(ddof=1) / math.sqrt(len(x))):+.2f}"


print("trades with bars:", len(d), " bad prints:", (d.status != "ok").sum())
print("mid debit real vs engine: mean real %.3f, engine %.3f, mean gap %.3f" % (
    ok.real_mid_debit.mean(), ok.engine_mid_debit.mean(), (ok.real_mid_debit - ok.engine_mid_debit).mean()))
for f in ("all", "F1", "F2"):
    s = ok if f == "all" else ok[ok.fins.str.contains(f)]
    print(f, "| engine", st(s.engine_pnl), "| real fit-cost", st(s.real_pnl_fit), "| real harsh", st(s.real_pnl_harsh))
