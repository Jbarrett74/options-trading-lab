"""Research batch 2026-12-22 (desk/specs/batch_2026-12-22.md, pre-registered in commit 888f540).

Design stage for P1-P9, signals from other markets. Machinery comes from batch1221; the changes are the
cross-asset input, the 10:07 entry (P1) and the 15:30 same-day entry (P9). An idea goes on only if it passes
every design gate. Read-only research: nothing here talks to a broker.
"""
import math, os, sys
from datetime import date
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "batch1221"))
import batch1221 as B  # noqa: E402
E, S_REF, START, END, SS, IDX, SPY, MIRROR = B.E, B.S_REF, B.START, B.END, B.SS, B.IDX, B.SPY, B.MIRROR
OUT = os.path.join(HERE, "out"); os.makedirs(OUT, exist_ok=True)

X = pd.read_csv(os.path.join(os.path.dirname(os.path.dirname(HERE)), "data", "cross_asset",
                             "cross_asset_daily_2010_2017.csv.gz"))
X["date"] = pd.to_datetime(X.date).dt.date
CL = X.pivot(index="date", columns="symbol", values="close").reindex(SPY.index)
OP = X.pivot(index="date", columns="symbol", values="open").reindex(SPY.index)


def trade(e0, kind, h, hhmm):
    """One spread on the path scaled to the 2026-12-11 close. h None = expires the same day."""
    spot = float(SPY.loc[e0, "open"]) if hhmm == "09:30" else E.spot_at("SPY", e0, hhmm)
    e = e0 if h is None else B.expiry_after(e0, h)
    if spot is None or not np.isfinite(spot) or e is None or e > END:
        return None
    v = E.vix_est(e0, spot, "SPY")
    if v is None or not np.isfinite(v):
        return None
    S0, ST, when = S_REF, float(SPY.loc[e, "close"]) * S_REF / spot, (e0, hhmm)
    for step in range(15):
        legs = B.legs_for(kind, S0, step)
        p1 = E.price_spread("SPY", S0, legs, when, e, vix=v, cost_mult=1.0)
        if p1["entry"] * 100 + 0.08 <= 60:
            break
    else:
        return None
    p15 = E.price_spread("SPY", S0, legs, when, e, vix=v, cost_mult=1.5)
    sv = E.settle_value(legs, ST)
    return dict(entry=e0, expiry=e, kind=kind, legs=";".join(f"{q:+d}x{k}{cp}" for q, k, cp in legs),
                debit=round(p1["entry"], 4), mid=round(p1["mid"], 4), S_T=round(ST, 2),
                pnl=round((sv - p1["entry"]) * 100 - 0.08, 4), pnl15=round((sv - p15["entry"]) * 100 - 0.12, 4),
                pnl_mid=round((sv - p1["mid"]) * 100, 4))


def run(pairs, h, hhmm):
    rows = [trade(d, k, h, hhmm) for d, k in pairs if d is not None and START <= d <= END]
    return pd.DataFrame([r for r in rows if r])


# ------------------------------------------------------------------ signals
c = SPY.close
r = lambda s, n: s / s.shift(n) - 1
sma20, sma50 = c.rolling(20).mean(), c.rolling(50).mean()
OV = ["EWJ", "EWH", "FXI", "VGK", "EWG", "EWU"]
gap = OP[OV] / CL[OV].shift(1) - 1
up_tr, dn_tr = ((c > sma20) & (c > sma50)).shift(1), ((c < sma20) & (c < sma50)).shift(1)
days = lambda m: [d for d, x in m.fillna(False).items() if x]
nx = lambda ds: [B.nxt(d) for d in ds]
fri = []
for d in SS:
    if d.weekday() == 4 and START <= d <= END:
        x = E.spot_at("SPY", d, "10:00")
        if x is not None:
            fri.append((d, x / float(SPY.loc[d, "prev_close"]) - 1))
T = lambda ds, k: [(d, k) for d in ds]
IDEAS = {
    "P1": (T(days(up_tr.astype("boolean") & ((gap > 0).sum(axis=1) >= 4)), "bull_call")
           + T(days(dn_tr.astype("boolean") & ((gap < 0).sum(axis=1) >= 4)), "bear_put"), 5, "10:07",
           "desk daily filter without gamma (trend + 4 of 6 overseas funds), H5"),
    "P2": (T(nx(days((r(CL.HYG, 10) <= -0.005) & (r(c, 10) >= 0.005))), "bear_put"), 10, "09:30",
           "HYG 10d <= -0.5% while SPY 10d >= +0.5% -> bear put H10"),
    "P3": (T(nx(days(r(CL.TLT, 10) <= -0.03)), "bear_put"), 10, "09:30", "TLT 10d <= -3% -> bear put H10"),
    "P4": (T(nx(days(r(CL.XLU, 20) - r(c, 20) >= 0.04)), "bear_put"), 10, "09:30",
           "XLU 20d minus SPY >= 4 pts -> bear put H10"),
    "P5": (T(nx(days(r(CL.UUP, 10) >= 0.02)), "bear_put"), 10, "09:30", "UUP 10d >= +2% -> bear put H10"),
    "P6": (T(nx(days(r(CL.USO, 10) >= 0.08)), "bear_put"), 10, "09:30", "USO 10d >= +8% -> bear put H10"),
    "P7": (T(nx(days(r(CL.EEM, 20) - r(c, 20) >= 0.03)), "bull_call"), 10, "09:30",
           "EEM 20d minus SPY >= 3 pts -> bull call H10"),
    "P8": (T(nx(days((r(c, 1) <= -0.003) & (r(CL.TLT, 1) <= -0.003))), "bear_put"), 5, "09:30",
           "SPY and TLT both <= -0.3% -> bear put H5"),
    "P9": ([(d, "bull_call" if m > 0 else "bear_put") for d, m in fri if abs(m) >= 0.0025], None, "15:30",
           "Friday first-half-hour move >= 0.25% -> same-day spread at 15:30 in that direction"),
}


def main():
    t_ = B.tstat; cache = {}
    every = [d for d in SS if START <= d <= END]

    def base(kind, h, hhmm):
        key = (kind, h, hhmm)
        if key not in cache:
            cache[key] = run(T([d for d, _ in fri] if h is None else every, kind), h, hhmm)
        return cache[key]

    reg, lines, tr = [], [], []
    for k, (pairs, h, hhmm, desc) in IDEAS.items():
        a = run(pairs, h, hhmm); a["id"] = k; tr.append(a)
        mir = run([(d, MIRROR[q]) for d, q in zip(a.entry, a.kind)], h, hhmm)
        x, x15, n = a.pnl.values, a.pnl15.values, len(a)
        w = {q: (a.kind == q).mean() for q in ("bull_call", "bear_put")}
        if k == "P9":
            w = {"bull_call": 0.5, "bear_put": 0.5}
        bm = sum(w[q] * base(q, h, hhmm).pnl.mean() for q in w if w[q])
        bv = sum(w[q] ** 2 * base(q, h, hhmm).pnl.var(ddof=1) / len(base(q, h, hhmm)) for q in w if w[q])
        g8a = (x.mean() - bm) / math.sqrt(x.var(ddof=1) / n + bv)
        pm = a[["entry", "pnl"]].merge(mir[["entry", "pnl"]], on="entry", suffixes=("", "_m"))
        g8b = t_((pm.pnl - pm.pnl_m).values / 2)
        ov = n / a.expiry.nunique(); t = t_(x); ta = t / math.sqrt(ov)
        why = [s for s, bad in (("n < 30", n < 30), ("mean <= 0", x.mean() <= 0), ("x1.5 <= 0", x15.mean() <= 0),
                                ("t_adj < 3", not ta >= 3), ("gate 8a", not g8a >= 2), ("gate 8b", not g8b >= 2)) if bad]
        v = "PASS design" if not why else "fail: " + ", ".join(why)
        reg.append(dict(id=k, desc=desc, n=n, n_bull=int((a.kind == "bull_call").sum()), win=round(float((x > 0).mean()), 3),
                        mean=round(float(x.mean()), 2), median=round(float(np.median(x)), 2), t=round(t, 2),
                        overlap=round(ov, 2), t_adj=round(ta, 2), x15=round(float(x15.mean()), 2),
                        at_mid=round(float(a.pnl_mid.mean()), 2), base=round(float(bm), 2), g8a_t=round(g8a, 2),
                        mirror=round(float(pm.pnl_m.mean()), 2), g8b_t=round(g8b, 2), avg_debit=round(float(a.debit.mean()), 3),
                        worst=round(float(x.min()), 2), best=round(float(x.max()), 2), verdict=v))
        q = reg[-1]
        extra = "" if k != "P1" else "  [bull %d: %.2f, bear %d: %.2f]" % (
            (a.kind == "bull_call").sum(), a.pnl[a.kind == "bull_call"].mean(), (a.kind == "bear_put").sum(), a.pnl[a.kind == "bear_put"].mean())
        lines.append(f"{k} {desc}: n {n} mean {q['mean']:+.2f} median {q['median']:+.2f} win {q['win']:.1%} t {q['t']} "
                     f"(overlap {q['overlap']}, t_adj {q['t_adj']}) x1.5 {q['x15']:+.2f} at mid {q['at_mid']:+.2f} | base "
                     f"{q['base']:+.2f} t {q['g8a_t']} | mirror {q['mirror']:+.2f} excess t {q['g8b_t']} -> {v}{extra}")
    lines.append("")
    lines += [f"baseline {q} H{h} {hm}: n {len(b)} mean {b.pnl.mean():+.2f} at mid {b.pnl_mid.mean():+.2f}"
              for (q, h, hm), b in cache.items()]
    txt = "\n".join(lines); print(txt)
    open(os.path.join(OUT, "batch1222_design.txt"), "w").write(txt + "\n")
    pd.DataFrame(reg).to_csv(os.path.join(OUT, "batch1222_design.csv"), index=False)
    pd.concat(tr, ignore_index=True).to_csv(os.path.join(OUT, "batch1222_design_trades.csv"), index=False)


if __name__ == "__main__":
    main()
