"""Option stage for the saty family: debit verticals in the signal's direction, priced with desk/lab/engine.py
(calibrated surface + modeled bid/ask). Read-only research.

Rules (DEFAULT, ours, fixed before any option result was seen):
- Expiry: nearest listed SPY expiry on or after the entry date (engine.expiry_listed), skip if more than 7
  calendar days away (short-dated only).
- Entry at the signal's entry bar close (time = bar end), spot = that close, VIX = engine-style no-look-ahead
  estimate (previous VIX close scaled by the move since the prior close). Entries after 15:30 skipped. Skip when
  the target level is already reached at entry. Skip FOMC/CPI/jobs days (calendar 2022+ only).
- Strikes, $1 grid: 'spec' = long leg at the strike nearest the trigger level (S1/S2: GG entry 0.382; S3: the
  0.236 trigger; S4: spot), short leg W further in the signal's direction. Skip unless conservative debit <=
  min(0.59, W/2) (max loss <= $60 incl. fees, reward/risk >= 1). 'fit' = start at the spec strike and step the
  long leg $1 further out of the money (up to 6 steps) until the debit passes the same cap.
- Exit (first of): SPY touches the target (priced with spot = target at that minute's close time); first 10-minute
  close back through the invalidation level (S1/S2/S3); S4: 120 minutes after entry; 15:45 time exit. Never held
  to settlement. Conservative fills both ways, fees $0.04 per contract per leg each way, all x cost_mult.
- Random-direction reference: the same event traded in the opposite direction with mirrored geometry; the
  coin-flip baseline is the average of the two.
"""
import os
import sys
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd

import common as C
from signals import label

E = C.E
FEE = 0.04
MAX_DTE = 7


def nearest_expiry(d):
    for k in range(0, 35):
        x = d + timedelta(days=k)
        if x.weekday() >= 5:
            continue
        if x not in E._session_index():
            continue
        ok, _ = E.expiry_listed("SPY", d, x)
        if ok:
            return x
    return None


class Paths:
    def __init__(self):
        self.a, self.idx = C.load_minutes()
        b10 = C.resample(self.a, self.idx, 10)
        self.b10 = {d: g for d, g in b10.groupby("day")}

    def day(self, d):
        s, e = self.idx[d]
        return tuple(self.a[k][s:e] for k in ("m", "o", "h", "l", "c"))


def exit_point(P, d, i, up, target, inval, sig):
    """(time_minute, spot, reason) of the first exit; i = entry minute index."""
    mm, o, h, l, c = P.day(d)
    t_entry = int(mm[i]) + 1
    t_time = 945 if sig != "S4" else min(945, t_entry + 120)
    k_time = int(np.searchsorted(mm, t_time) - 1)  # last minute bar ending at or before t_time
    best = (t_time, float(c[k_time]), "time")
    if target is not None:
        seg = h[i + 1:k_time + 1] >= target if up else l[i + 1:k_time + 1] <= target
        k = np.flatnonzero(seg)
        if len(k):
            j = i + 1 + int(k[0])
            best = (int(mm[j]) + 1, float(target), "target")
    if inval is not None:
        g = P.b10[d]
        sel = g[(g.end > mm[i]) & (g.end <= t_time)]
        bad = sel.c.values < inval if up else sel.c.values > inval
        k = np.flatnonzero(bad)
        if len(k):
            t = int(sel.end.values[k[0]])
            if t < best[0] or (t == best[0] and best[2] != "target"):
                best = (t, float(sel.c.values[k[0]]), "inval")
    return best


def dt(d, minute):
    return datetime(d.year, d.month, d.day, minute // 60, minute % 60)


def price(S, legs, d, minute, expiry, pc, cm, ivf=1.0):
    v = C.vix_est(d, S, pc) * ivf
    return E.price_spread("SPY", S, legs, dt(d, minute), expiry, vix=v, cost_mult=cm)


def one_trade(P, r, up, trig, target, inval, W, place, cm, ivf=1.0):
    d = r.date
    expiry = nearest_expiry(d)
    if expiry is None or (expiry - d).days > MAX_DTE:
        return dict(skip="no short-dated expiry")
    cp = "C" if up else "P"
    sgn = 1 if up else -1
    k1 = float(round(trig))
    cap = min(0.59, W / 2.0)
    steps = range(0, 7) if place == "fit" else range(0, 1)
    p0 = None
    for s in steps:
        legs = [(+1, k1 + sgn * s, cp), (-1, k1 + sgn * (s + W), cp)]
        p0 = price(r.E, legs, d, int(r.minute), expiry, r.P, cm, ivf)
        if p0["entry"] <= cap + 1e-9:
            break
    else:
        return dict(skip="debit above cap")
    if p0["entry"] > cap + 1e-9:
        return dict(skip="debit above cap")
    t, S, why = exit_point(P, d, int(r.iloc), up, target, inval, r.sig)
    p1 = price(S, legs, d, t, expiry, r.P, cm, ivf)
    fees = 4 * FEE * cm
    pnl = (p1["exit"] - p0["entry"]) * 100 - fees
    pnl_mid = (p1["mid"] - p0["mid"]) * 100 - fees
    return dict(skip="", expiry=expiry, dte=(expiry - d).days, long_k=legs[0][1], short_k=legs[1][1], cp=cp,
                debit=p0["entry"], debit_mid=p0["mid"], exit_value=p1["exit"], exit_reason=why, exit_minute=t,
                exit_spot=S, pnl=round(pnl, 2), pnl_mid=round(pnl_mid, 2),
                max_loss=round(p0["entry"] * 100 + fees, 2))


def trades_for(P, events, W, place, cm, ivf=1.0):
    out = []
    for r in events.itertuples(index=False):
        if r.minute > 930:
            continue
        if r.event:
            continue
        up = bool(r.up)
        if (r.E >= r.target) if up else (r.E <= r.target):
            continue
        trig = r.E if r.sig == "S4" else r.trig_level
        tgt = None if r.sig == "S4" else r.target
        inval = None if r.sig == "S4" else r.inval
        base = dict(date=r.date, period=r.period, sig=r.sig, up=up, minute=r.minute, E=r.E)
        a = one_trade(P, r, up, trig, tgt, inval, W, place, cm, ivf)
        m = one_trade(P, r, not up, 2 * r.E - trig, None if tgt is None else 2 * r.E - tgt,
                      None if inval is None else 2 * r.E - inval, W, place, cm, ivf)
        # S4 mirror has no target/inval: time exit only, as for the signal
        row = dict(base, **{k: v for k, v in a.items()})
        row["mir_pnl"] = m.get("pnl", np.nan)
        row["mir_skip"] = m.get("skip", "")
        out.append(row)
    return pd.DataFrame(out)


def tstat(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) < 3 or x.std(ddof=1) == 0:
        return np.nan
    return x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))  # same-day trades: overlap 1


def summarize(tr, label_, W, place):
    t = tr[tr.skip == ""]
    both = t[~t.mir_pnl.isna()]
    rnd = (both.pnl + both.mir_pnl) / 2
    return dict(variant=f"{label_}|W{W}|{place}", set=label_, W=W, place=place, n_events=len(tr), n=len(t),
                skipped_cap=int((tr.skip == "debit above cap").sum()),
                skipped_expiry=int((tr.skip == "no short-dated expiry").sum()),
                win_rate=round((t.pnl > 0).mean(), 3) if len(t) else np.nan,
                mean_pnl=round(t.pnl.mean(), 2) if len(t) else np.nan,
                median_pnl=round(t.pnl.median(), 2) if len(t) else np.nan,
                t_stat=round(tstat(t.pnl), 2), mean_pnl_mid=round(t.pnl_mid.mean(), 2) if len(t) else np.nan,
                mean_debit=round(t.debit.mean(), 3) if len(t) else np.nan,
                max_loss=round(t.max_loss.max(), 2) if len(t) else np.nan,
                worst=round(t.pnl.min(), 2) if len(t) else np.nan,
                target_exit=round((t.exit_reason == "target").mean(), 3) if len(t) else np.nan,
                mirror_mean=round(both.mir_pnl.mean(), 2) if len(both) else np.nan,
                random_dir_mean=round(rnd.mean(), 2) if len(both) else np.nan,
                sig_minus_mirror_t=round(tstat(both.pnl - both.mir_pnl), 2))


SETS_CANDIDATE = ["S1_bilbo_bull", "S2_bilbo_bear", "S12_before_noon", "S3_call_trigger", "S4_compression"]
SETS_REFERENCE = ["GGbull_all", "GGbear_all"]


def run(periods, sets, combos, cms=(1.0, 1.5), ivf=1.0, tag="design"):
    ev = pd.read_pickle(os.path.join(C.CACHE, "events.pkl"))
    S = label(ev)
    P = Paths()
    rows, alltr = [], []
    for name in sets:
        evs = S[name]
        evs = evs[evs.period.isin(periods)]
        for W, place in combos:
            res = {}
            for cm in cms:
                tr = trades_for(P, evs, W, place, cm, ivf)
                tr["variant"] = f"{name}|W{W}|{place}"
                tr["cost_mult"] = cm
                alltr.append(tr)
                res[cm] = tr
            for per in periods:
                s = summarize(res[cms[0]][res[cms[0]].period == per], name, W, place)
                s["period"] = per
                if len(cms) > 1:
                    t15 = res[cms[1]]
                    t15 = t15[(t15.period == per) & (t15.skip == "")]
                    s["cost_x1.5_mean"] = round(t15.pnl.mean(), 2) if len(t15) else np.nan
                    s["cost_x1.5_max_loss"] = round(t15.max_loss.max(), 2) if len(t15) else np.nan
                s["iv_factor"] = ivf
                rows.append(s)
                print(s["variant"], per, s["n"], s["mean_pnl"], s["t_stat"], s.get("cost_x1.5_mean"),
                      s["random_dir_mean"], flush=True)
    return pd.DataFrame(rows), pd.concat(alltr, ignore_index=True)


COMBOS = [(1, "spec"), (1, "fit"), (2, "spec"), (2, "fit")]

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "design"
    if mode == "design":
        summ, tr = run(["design"], SETS_CANDIDATE + SETS_REFERENCE, COMBOS)
        summ.to_csv(os.path.join(C.HERE, "option_stage_design.csv"), index=False)
        tr.to_pickle(os.path.join(C.CACHE, "trades_design.pkl"))

    if mode == "ivsens":
        # IV sensitivity (VIX input x 1.0/1.2/1.4) for the best design variant, design period only
        rows = []
        for f in (1.0, 1.2, 1.4):
            s, _ = run(["design"], ["S3_call_trigger"], [(2, "spec")], cms=(1.0, 1.5), ivf=f)
            rows.append(s)
        pd.concat(rows).to_csv(os.path.join(C.HERE, "iv_sensitivity_design.csv"), index=False)
    if mode == "oos":
        # one look at validation for the best in-sample configuration (not a finalist; see results file)
        s, tr = run(["validation"], ["S3_call_trigger"], [(2, "spec")], cms=(1.0, 1.5))
        s.to_csv(os.path.join(C.HERE, "best_in_design_validation.csv"), index=False)
        tr.to_pickle(os.path.join(C.CACHE, "trades_validation_best.pkl"))
