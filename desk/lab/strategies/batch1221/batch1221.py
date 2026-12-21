"""Research batch 2026-12-21 (desk/specs/batch_2026-12-21.md, pre-registered in commit 5742031).

Design stage for M1-M9. Signal at the close of day t, entry at the open of t+1 (no same-bar look-ahead),
held to expiry and settled at intrinsic. Engine in adopted mode through the v2designs helpers.
An idea goes on to validation only if it passes every design gate; this script stops at the first failure.
Read-only research: nothing here talks to a broker.
"""
import math, os, subprocess, sys
from datetime import date, timedelta
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "v2designs"))
from common import E, REF, tstat  # noqa: E402  (sets engine 'adopted' mode)

OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
START, END = date(2010, 6, 4), date(2017, 12, 29)
SS = list(E._sessions()); IDX = {d: i for i, d in enumerate(SS)}; SSET = set(SS)
SPY, IWM = E._daily("SPY"), E._daily("IWM")
S_REF = REF["SPY"]
STEP = {"bull_call": +1, "bear_put": -1}
MIRROR = {"bull_call": "bear_put", "bear_put": "bull_call"}


def expiry_after(d, h):
    """First Friday (or Thursday before a Friday holiday) at least h sessions after d (as batch1218)."""
    i = IDX[d]
    if i + h >= len(SS):
        return None
    x = SS[i + h]
    while True:
        if x.weekday() == 4 and x in SSET:
            return x
        if x.weekday() == 3 and x in SSET and (x + timedelta(days=1)) not in SSET:
            return x
        i2 = IDX[x] + 1
        if i2 >= len(SS):
            return None
        x = SS[i2]


def legs_for(kind, S0, step):
    if kind == "long_vol":
        kc, kp = round(S0 * 1.015) + step, round(S0 * 0.985) - step
        return [(+1, kc, "C"), (-1, kc + 1, "C"), (+1, kp, "P"), (-1, kp - 1, "P")]
    k = round(S0) + STEP[kind] * step
    return {"bull_call": [(+1, k, "C"), (-1, k + 1, "C")], "bear_put": [(+1, k, "P"), (-1, k - 1, "P")]}[kind]


def trade(e0, e, kind):
    """Entry at the open of e0 on the path scaled to the 2026-12-11 close; settle at the close of expiry e."""
    o, cT = float(SPY.loc[e0, "open"]), float(SPY.loc[e, "close"])
    v = E.vix_est(e0, o, "SPY")
    if v is None or not np.isfinite(v):
        return None
    s = S_REF / o; S0, ST = S_REF, cT * s
    when = (e0, "09:30")
    nfee = 4 if kind == "long_vol" else 2
    for step in range(11 if kind == "long_vol" else 15):
        legs = legs_for(kind, S0, step)
        p1 = E.price_spread("SPY", S0, legs, when, e, vix=v, cost_mult=1.0)
        lo, _ = E._payoff_bounds(legs)
        if (p1["entry"] - lo) * 100 + 0.04 * nfee <= 60:
            break
    else:
        return None
    p15 = E.price_spread("SPY", S0, legs, when, e, vix=v, cost_mult=1.5)
    sv = E.settle_value(legs, ST)
    pnl = (sv - p1["entry"]) * 100 - 0.04 * nfee
    pnl15 = (sv - p15["entry"]) * 100 - 0.04 * 1.5 * nfee
    # sensitivity: Black-Scholes on trailing rv20 x factor, half spread max(0.02, 5% of mid), same strikes
    rv = E.rv20_prev("SPY", e0)
    T = ((e - e0).days + 6.5 / 24) / 365.0
    rvp = {}
    for f in (1.0, 1.2, 1.4):
        ent = 0.0
        for q, k, cp in legs:
            mid = float(E.bs_price(S0, k, T, E.R, E.Q["SPY"], rv * f, cp))
            half = max(0.02, 0.05 * mid)
            ent += q * (mid + half if q > 0 else max(mid - half, 0.0))
        rvp[f] = (sv - ent) * 100 - 0.04 * nfee
    return dict(entry=e0, expiry=e, kind=kind, legs=";".join(f"{q:+d}x{k}{cp}" for q, k, cp in legs),
                debit=round(p1["entry"], 4), mid=round(p1["mid"], 4), vix_in=round(v, 2), S_T=round(ST, 2),
                pnl=round(pnl, 4), pnl15=round(pnl15, 4), rv1=round(rvp[1.0], 4), rv12=round(rvp[1.2], 4),
                rv14=round(rvp[1.4], 4))


def run(entries, kind, h, lo=START, hi=END):
    """entries: list of entry sessions (already t+1 of the signal day)."""
    out = []
    for e0 in entries:
        if e0 is None or e0 < lo:
            continue
        e = expiry_after(e0, h)
        if e is None or e > hi:
            continue
        r = trade(e0, e, kind)
        if r is not None:
            out.append(r)
    return pd.DataFrame(out)


def nxt(d):
    i = IDX[d] + 1
    return SS[i] if i < len(SS) else None


# ------------------------------------------------------------------ signals (data up to the close of day t)
c, o, hgh, low, vol = SPY.close, SPY.open, SPY.high, SPY.low, SPY.volume
ret = c / c.shift(1) - 1
vix = E._vix_series().reindex(SPY.index)
vch = vix / vix.shift(1) - 1
ibs = (c - low) / (hgh - low)
idr, onr = c / o - 1, o / c.shift(1) - 1
hi20 = c.rolling(20).max()
iwm_c = IWM.close.reindex(SPY.index)
iwm_hi20 = IWM.close.rolling(20).max().reindex(SPY.index)
vm50 = vol.shift(1).rolling(50).mean()
qexp = pd.Series([(d.month in (3, 6, 9, 12) and d.weekday() == 4 and 15 <= d.day <= 21) for d in SPY.index],
                 index=SPY.index)
h20 = hgh.shift(1).rolling(20).max()
calm30 = (ret.abs() >= 0.01).astype(int).rolling(30).sum() == 0

COND = {
    "M1": (hgh > low) & (ibs <= 0.10),
    "M2": (ret > 0) & (vch >= 0.02),
    "M4": (idr.rolling(20).sum() <= -0.015) & (onr.rolling(20).sum() >= 0.015),
    "M5": (c >= hi20) & (iwm_c <= iwm_hi20 * 0.99),
    "M6": (vol >= 1.5 * vm50) & (ret > 0) & (c > o) & ~qexp,
    "M7": (hgh > h20) & (ret < 0),
    "M8": calm30,
}
SIG_DAYS = {k: [d for d, x in v.fillna(False).items() if x] for k, v in COND.items()}


def week_firsts():
    out = []
    for i, d in enumerate(SS):
        if i == 0 or SS[i - 1].isocalendar()[:2] != d.isocalendar()[:2]:
            out.append(d)
    return out


WEEK1 = week_firsts()
SIG_DAYS["M3"] = [SS[IDX[d] - 1] for d in WEEK1 if d.month in (11, 12, 1, 2, 3, 4) and IDX[d] > 0]


def month_end_signals():
    up, dn = [], []
    by_month = {}
    for d in SS:
        by_month.setdefault((d.year, d.month), []).append(d)
    for key, md in by_month.items():
        if len(md) < 4 or IDX[md[0]] == 0 or md[-1] == SS[-1]:
            continue
        sig = md[-4]
        mtd = float(c[sig]) / float(c[SS[IDX[md[0]] - 1]]) - 1
        if mtd >= 0.015:
            up.append(sig)
        elif mtd <= -0.015:
            dn.append(sig)
    return up, dn


M9_UP, M9_DN = month_end_signals()

IDEAS = {  # id: (kind, H, description)
    "M1": ("bull_call", 2, "IBS <= 0.10 -> bull call H2"),
    "M2": ("bear_put", 5, "SPY up and VIX up >= 2% -> bear put H5"),
    "M3": ("bull_call", 3, "first session of week Nov-Apr -> bull call H3"),
    "M4": ("bear_put", 5, "20d intraday sum <= -1.5% and overnight sum >= +1.5% -> bear put H5"),
    "M5": ("bear_put", 10, "SPY 20d closing high, IWM >= 1% below its 20d high -> SPY bear put H10"),
    "M6": ("bull_call", 5, "volume >= 1.5x 50d mean on an up, green day (no quarterly opex) -> bull call H5"),
    "M7": ("bear_put", 5, "new 20d intraday high, down close -> bear put H5"),
    "M8": ("long_vol", 10, "no 1% move in 30 sessions -> long call spread + long put spread 1.5% out H10"),
    "M9": ("mixed", 3, "4th-to-last session MTD >= +1.5% -> bear put, <= -1.5% -> bull call, H3"),
}


def quarantine_dates():
    """Dates of SPY daily rows in the audit branch quarantine list (not applied; counted only)."""
    try:
        txt = subprocess.run(["git", "show", "audit/2026-12-19:desk/lab/data/quarantine.csv"], cwd=HERE,
                             capture_output=True, text=True, check=True).stdout
    except Exception:
        return None
    from io import StringIO
    q = pd.read_csv(StringIO(txt))
    q = q[q.dataset == "spy_daily"]
    out = set()
    for k in q.key.astype(str):
        if ":" in k:
            a, b = k.split(":")
            out |= {d for d in SS if date.fromisoformat(a) <= d <= date.fromisoformat(b)}
        else:
            try:
                out.add(date.fromisoformat(k))
            except ValueError:
                pass
    return out


def welch(a, b):
    return (a.mean() - b.mean()) / math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))


def main():
    QD = quarantine_dates()
    des_entries = [d for d in SS if START <= d <= END]
    base_cache = {}

    def base(kind, h, entries=None, tag="every session"):
        key = (kind, h, tag)
        if key not in base_cache:
            base_cache[key] = run(entries if entries is not None else des_entries, kind, h)
        return base_cache[key]

    lines, reg, trades = [], [], []
    for k, (kind, h, desc) in IDEAS.items():
        if k == "M9":
            a_up = run([nxt(d) for d in M9_UP], "bear_put", h); a_up["leg_dir"] = "up->bear_put"
            a_dn = run([nxt(d) for d in M9_DN], "bull_call", h); a_dn["leg_dir"] = "down->bull_call"
            a = pd.concat([a_up, a_dn], ignore_index=True)
            m_up = run(list(a_up.entry), "bull_call", h) if len(a_up) else pd.DataFrame()
            m_dn = run(list(a_dn.entry), "bear_put", h) if len(a_dn) else pd.DataFrame()
            mir = pd.concat([m_up, m_dn], ignore_index=True)
            b1, b2 = base("bear_put", h), base("bull_call", h)
            nu, nd = len(a_up), len(a_dn)
            n = nu + nd
            bmean = (nu * b1.pnl.mean() + nd * b2.pnl.mean()) / n
            bvar = (nu / n) ** 2 * b1.pnl.var(ddof=1) / len(b1) + (nd / n) ** 2 * b2.pnl.var(ddof=1) / len(b2)
            g8a = (a.pnl.mean() - bmean) / math.sqrt(a.pnl.var(ddof=1) / n + bvar)
            blabel = f"mix bear_put/bull_call H{h} ({nu} up, {nd} down), base n {len(b1)}/{len(b2)}"
        else:
            entries = [nxt(d) for d in SIG_DAYS[k]]
            a = run(entries, kind, h)
            if k == "M3":
                b = base(kind, h, [d for d in WEEK1 if START <= d <= END], "week firsts")
                blabel = f"{kind} H{h} first session of every week, n {len(b)}"
            else:
                b = base(kind, h)
                blabel = f"{kind} H{h} every session, n {len(b)}"
            mir = run(list(a.entry), MIRROR[kind], h) if kind in MIRROR and len(a) else pd.DataFrame()
            g8a = welch(a.pnl, b.pnl) if len(a) >= 2 else float("nan")
            bmean = b.pnl.mean()
        n = len(a)
        if n < 2:
            lines.append(f"{k}: n {n} -> fail: n < 30")
            reg.append(dict(id=k, n=n, verdict="fail: n < 30", desc=desc))
            continue
        a = a.copy(); a["id"] = k
        trades.append(a)
        x, x15 = a.pnl.values, a.pnl15.values
        t = tstat(x)
        overlap = n / a.expiry.nunique()
        t_adj = t / math.sqrt(overlap)
        if len(mir):
            pm = a[["entry", "pnl"]].merge(mir[["entry", "pnl"]], on="entry", suffixes=("", "_m"))
            exc = (pm.pnl.values - pm.pnl_m.values) / 2.0
            g8b, mir_mean = tstat(exc), float(pm.pnl_m.mean())
        else:
            g8b, mir_mean = float("nan"), float("nan")
        need_b = kind != "long_vol"
        ok = (n >= 30 and x.mean() > 0 and x15.mean() > 0 and t_adj >= 3.0 and g8a >= 2
              and (g8b >= 2 if need_b else True))
        reasons = []
        if n < 30: reasons.append("n < 30")
        if x.mean() <= 0: reasons.append("mean <= 0")
        if x15.mean() <= 0: reasons.append("x1.5 <= 0")
        if not t_adj >= 3.0: reasons.append("t_adj < 3")
        if not g8a >= 2: reasons.append("gate 8a")
        if need_b and not g8b >= 2: reasons.append("gate 8b")
        verdict = "PASS design" if ok else "fail: " + ", ".join(reasons)
        ent_q = (sum(1 for _, r in a.iterrows() if {SS[IDX[r.entry] - 1], r.entry, r.expiry} & QD)
                 if QD is not None else None)
        row = dict(id=k, kind=kind, h=h, n=n, win=round(float((x > 0).mean()), 3), mean=round(float(x.mean()), 2),
                   median=round(float(np.median(x)), 2), t=round(t, 2), overlap=round(overlap, 2),
                   t_adj=round(t_adj, 2), x15=round(float(x15.mean()), 2), base_mean=round(float(bmean), 2),
                   vs_base=round(float(x.mean() - bmean), 2), g8a_t=round(g8a, 2), mirror_mean=round(mir_mean, 2),
                   g8b_t=round(g8b, 2) if need_b else None, rv10=round(float(a.rv1.mean()), 2),
                   rv12=round(float(a.rv12.mean()), 2), rv14=round(float(a.rv14.mean()), 2),
                   avg_debit=round(float(a.debit.mean()), 3), worst=round(float(x.min()), 2),
                   best=round(float(x.max()), 2), trades_touching_quarantined_rows=ent_q,
                   verdict=verdict, desc=desc, base=blabel)
        reg.append(row)
        lines.append(f"{k} {desc}: n {n} mean {x.mean():.2f} median {np.median(x):.2f} t {t:.2f} "
                     f"(overlap {overlap:.2f}, t_adj {t_adj:.2f}) win {(x > 0).mean():.3f} x1.5 {x15.mean():.2f} | "
                     f"base [{blabel}] mean {bmean:.2f} vs base {x.mean() - bmean:+.2f} t {g8a:.2f} | "
                     f"mirror mean {mir_mean:.2f} excess t {g8b:.2f} | BS rv20 x1.0/1.2/1.4 "
                     f"{a.rv1.mean():.2f}/{a.rv12.mean():.2f}/{a.rv14.mean():.2f} | -> {verdict}")
    base_lines = [f"baseline {kk[0]} H{kk[1]} ({kk[2]}): n {len(v)} mean {v.pnl.mean():.2f} t {tstat(v.pnl.values):.2f} "
                  f"x1.5 {v.pnl15.mean():.2f} BS rv20 x1.0/1.2/1.4 {v.rv1.mean():.2f}/{v.rv12.mean():.2f}/{v.rv14.mean():.2f}"
                  for kk, v in base_cache.items()]
    qline = ("quarantine (audit branch, NOT applied): " +
             (f"{len(QD)} SPY daily dates listed" if QD is not None else "list not found"))
    txt = "\n".join(lines + [""] + base_lines + [qline])
    print(txt)
    open(os.path.join(OUT, "batch1221_design.txt"), "w").write(txt + "\n")
    pd.DataFrame(reg).to_csv(os.path.join(OUT, "batch1221_design.csv"), index=False)
    if trades:
        pd.concat(trades, ignore_index=True).to_csv(os.path.join(OUT, "batch1221_design_trades.csv"), index=False)
    passed = [r["id"] for r in reg if str(r.get("verdict", "")).startswith("PASS")]
    print("design passes:", passed if passed else "none")
    return passed


if __name__ == "__main__":
    main()
