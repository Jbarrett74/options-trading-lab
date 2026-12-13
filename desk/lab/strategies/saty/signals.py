"""Signal stage for the saty family (spec desk/specs/prsdro__spy.md). Read-only research.

Detects S1 (bull Bilbo GG), S2 (bear Bilbo GG), S3 (call trigger confirmation, plus its bear mirror S3b as a
reference), S4 (10-minute compression release), plus the unfiltered GG baselines (GGbull, GGbear), on SPY 1-minute
RTH bars 2000-2026-04-09 (timestamps read as ET, see common.py). Entry = close of the bar on which the trigger
completes (1-minute bar for S1/S2, 3-minute for S3, 10-minute for S4). Nothing after the entry bar is used to
decide entry.

Outcomes (never used for selection): forward move to today's close and the next 1-3 closes (ATR units, signed in
the signal's direction), target touch, invalidation (10-minute close back through the trigger), target-before-stop,
target-before-prior-close touch, a symmetric +/-0.236 ATR bracket from entry, and the same geometry mirrored in the
opposite direction (the random-direction reference: with no edge, signal and mirror rates match on average).

Run: python3 desk/lab/strategies/saty/signals.py  -> cache/events.pkl, signal_stage.csv
"""
import os
import numpy as np
import pandas as pd

import common as C

LV = dict(trig=0.236, gate=0.382, comp=0.618)


def first_touch(h, l, j0, level, up):
    """index of first minute >= j0 whose high (up) / low (down) reaches level, else -1"""
    seg = h[j0:] >= level if up else l[j0:] <= level
    k = np.flatnonzero(seg)
    return j0 + int(k[0]) if len(k) else -1


def outcomes(day, mm, h, l, c, i, E_, up, target, inval, A, P, b10, row):
    """Fill outcome fields. i = minute index of entry (entry at close of minute i, time m[i]+1)."""
    sgn = 1 if up else -1
    j0 = i + 1
    t_end = mm[i] + 1
    # target
    if (E_ >= target if up else E_ <= target):
        jt, tt = i, t_end
    else:
        jt = first_touch(h, l, j0, target, up)
        tt = mm[jt] if jt >= 0 else 10_000
    row["tgt_hit"] = jt >= 0
    # invalidation: first 10-minute close through inval with bar end after the entry minute start
    ts = 10_000
    if inval is not None:
        sel = b10[b10.end > mm[i]]
        bad = sel.c.values < inval if up else sel.c.values > inval
        k = np.flatnonzero(bad)
        ts = int(sel.end.values[k[0]]) if len(k) else 10_000
    row["stop_hit"] = ts < 10_000
    row["tgt_before_stop"] = row["tgt_hit"] and tt < ts
    # hard level: prior close touch
    jp = first_touch(h, l, j0, P, not up)
    tp_ = mm[jp] if jp >= 0 else 10_000
    row["tgt_before_pc"] = row["tgt_hit"] and tt < tp_
    # mirrored geometry (random-direction reference)
    mt = 2 * E_ - target
    mi = None if inval is None else 2 * E_ - inval
    if (E_ <= mt if up else E_ >= mt):
        tmt = t_end
    else:
        jm = first_touch(h, l, j0, mt, not up)
        tmt = mm[jm] if jm >= 0 else 10_000
    tms = 10_000
    if mi is not None:
        sel = b10[b10.end > mm[i]]
        bad = sel.c.values > mi if up else sel.c.values < mi
        k = np.flatnonzero(bad)
        tms = int(sel.end.values[k[0]]) if len(k) else 10_000
    row["mir_tgt_hit"] = tmt < 10_000
    row["mir_tgt_before_stop"] = tmt < 10_000 and tmt < tms
    # symmetric bracket +/-0.236 ATR from entry (ties count against the signal)
    ju = first_touch(h, l, j0, E_ + sgn * 0.236 * A, up)
    jd = first_touch(h, l, j0, E_ - sgn * 0.236 * A, not up)
    tu = mm[ju] if ju >= 0 else 10_000
    td = mm[jd] if jd >= 0 else 10_000
    row["bracket"] = 1 if tu < td else (-1 if td <= tu and td < 10_000 else 0)
    # moves (ATR units, signed)
    row["mv_close"] = sgn * (c[-1] - E_) / A
    after = c[j0:]
    row["mfe"] = sgn * ((h[j0:].max() if up else l[j0:].min()) - E_) / A if len(after) else 0.0
    row["mae"] = sgn * ((l[j0:].min() if up else h[j0:].max()) - E_) / A if len(after) else 0.0
    k120 = np.searchsorted(mm, t_end + 120) - 1
    row["mv_120"] = sgn * (c[k120] - E_) / A if k120 > i else np.nan
    return row


def run():
    a, idx = C.load_minutes()
    D = C.daily_levels(a, idx)
    h60 = C.add_po(C.resample(a, idx, 60))
    b10 = C.add_po(C.resample(a, idx, 10))
    h60_first = h60.groupby("day").cumcount() == 0
    h60_start = {d: int(k) for d, k in zip(h60.day[h60_first], np.flatnonzero(h60_first))}
    b10_groups = {d: g for d, g in b10.groupby("day")}
    po60, end60, h60_day = h60.po.values, h60.end.values, h60.day.values
    ev = []
    for d in sorted(idx):
        if d < C.DESIGN[0] or d not in D.index:
            continue
        P, A = D.loc[d, "pc"], D.loc[d, "atr_prev"]
        if not (A > 0 and P > 0):
            continue
        s, e = idx[d]
        mm, o, h, l, c = (a[k][s:e] for k in ("m", "o", "h", "l", "c"))
        g10 = b10_groups[d]
        L = lambda f: P + f * A  # noqa: E731
        base = dict(date=d, period=C.period(d), P=P, A=A, close=c[-1],
                    cn1=D.loc[d, "close_n1"], cn2=D.loc[d, "close_n2"], cn3=D.loc[d, "close_n3"])

        def po_at(minute):
            """PO of the last hourly bar fully closed at `minute` (bar end <= minute), and the bar before it.
            If no bar of today has closed, yesterday's last bar is used."""
            k0 = h60_start[d]
            k1 = k0
            while k1 < len(end60) and h60_day[k1] == d and end60[k1] <= minute:
                k1 += 1
            k = k1 - 1
            return po60[k], po60[k - 1]

        # ---- GG bull / bear (S1, S2 are the PO-filtered subsets)
        for up in (True, False):
            sgn = 1 if up else -1
            gate, comp, trig = L(sgn * LV["gate"]), L(sgn * LV["comp"]), L(sgn * LV["trig"])
            i = first_touch(h, l, 0, gate, up)
            if i < 0:
                continue
            gap_through = (o[i] >= comp) if up else (o[i] <= comp)
            if gap_through:
                continue
            E_ = c[i]
            po1, po0 = po_at(mm[i])
            if up:
                bilbo = po1 > 61.8 and po1 > po0
            else:
                bilbo = po1 < -61.8 and po1 < po0
            row = dict(base, sig="GGbull" if up else "GGbear", up=up, minute=int(mm[i]) + 1, E=E_,
                       gap_open=bool((o[i] >= gate) if up else (o[i] <= gate)) and i == 0, po=po1, bilbo=bilbo,
                       trig_level=gate, target=comp, inval=trig, iloc=i)
            ev.append(outcomes(d, mm, h, l, c, i, E_, up, comp, trig, A, P, g10, row))

        # ---- S3 call trigger confirmation (and bear mirror S3b), 3-minute closes
        if L(-LV["trig"]) < o[0] < L(LV["trig"]):
            b3 = (mm - C.OPEN_M) // 3
            last_in_bar = np.flatnonzero(np.r_[b3[1:] != b3[:-1], True])
            for up in (True, False):
                sgn = 1 if up else -1
                trig, tgt = L(sgn * LV["trig"]), L(sgn * LV["gate"])
                cl = c[last_in_bar]
                k = np.flatnonzero(cl > trig if up else cl < trig)
                if not len(k):
                    continue
                i = int(last_in_bar[k[0]])
                E_ = c[i]
                end = C.OPEN_M + (b3[i] + 1) * 3
                row = dict(base, sig="S3" if up else "S3b", up=up, minute=int(end), E=E_, gap_open=False,
                           po=np.nan, bilbo=True, trig_level=trig, target=tgt, inval=trig, iloc=i)
                ev.append(outcomes(d, mm, h, l, c, i, E_, up, tgt, trig, A, P, g10, row))

        # ---- S4 compression release on 10-minute bars (first per day, bar end 10:00-13:45)
        gi = g10.index.values
        for k in gi:
            if k < 3:
                continue
            end = int(b10.end.values[k])
            if end < 600 or end > 825:
                continue
            cp = b10.comp.values
            if cp[k - 1] and cp[k - 2] and cp[k - 3] and not cp[k]:
                up = bool(b10.ema21.values[k] > b10.ema48.values[k])
                i = int(np.searchsorted(mm, end) - 1)
                E_ = c[i]
                sgn = 1 if up else -1
                row = dict(base, sig="S4", up=up, minute=end, E=E_, gap_open=False, po=b10.po.values[k],
                           bilbo=True, trig_level=E_, target=E_ + sgn * 0.236 * A, inval=None, iloc=i)
                ev.append(outcomes(d, mm, h, l, c, i, E_, up, E_ + sgn * 0.236 * A, None, A, P, g10, row))
                break
    ev = pd.DataFrame(ev)
    for k in (1, 2, 3):
        ev[f"mv_n{k}"] = np.where(ev.up, 1, -1) * (ev[f"cn{k}"] - ev.E) / ev.A
    ev["event"] = [",".join(C.E.events(x)) for x in ev.date]
    return ev


def label(ev):
    """Map events to the spec's signal sets (a row can belong to several sets)."""
    sets = {
        "GGbull_all": ev[(ev.sig == "GGbull")],
        "S1_bilbo_bull": ev[(ev.sig == "GGbull") & ev.bilbo],
        "GGbear_all": ev[(ev.sig == "GGbear")],
        "S2_bilbo_bear": ev[(ev.sig == "GGbear") & ev.bilbo],
        "S12_before_noon": ev[ev.sig.isin(["GGbull", "GGbear"]) & ev.bilbo & (ev.minute <= 720)]
        .sort_values("minute").drop_duplicates("date"),
        "S3_call_trigger": ev[ev.sig == "S3"],
        "S3b_put_trigger_ref": ev[ev.sig == "S3b"],
        "S4_compression": ev[ev.sig == "S4"],
    }
    return sets


def summarize(sets):
    rows = []
    for name, g in sets.items():
        for per in ("design", "validation", "holdout"):
            x = g[g.period == per]
            if per != "design" and name not in ("__never__",):
                pass
            n = len(x)
            if n == 0:
                continue
            t = lambda v: v.mean() / (v.std(ddof=1) / np.sqrt(len(v))) if len(v) > 2 else np.nan  # noqa: E731
            rows.append(dict(
                set=name, period=per, n=n,
                entry_before_noon=round((x.minute <= 720).mean(), 3),
                tgt_hit=round(x.tgt_hit.mean(), 3), tgt_before_stop=round(x.tgt_before_stop.mean(), 3),
                mirror_tgt_before_stop=round(x.mir_tgt_before_stop.mean(), 3),
                tgt_before_pc=round(x.tgt_before_pc.mean(), 3),
                bracket_win=round((x.bracket == 1).mean(), 3), bracket_loss=round((x.bracket == -1).mean(), 3),
                mv_close_mean_atr=round(x.mv_close.mean(), 4), mv_close_t=round(t(x.mv_close), 2),
                up_to_close=round((x.mv_close > 0).mean(), 3),
                mv_120_mean_atr=round(x.mv_120.mean(), 4),
                mv_n1_mean_atr=round(x.mv_n1.mean(), 4), mv_n1_t=round(t(x.mv_n1.dropna()), 2),
                mv_n2_mean_atr=round(x.mv_n2.mean(), 4), mv_n3_mean_atr=round(x.mv_n3.mean(), 4),
                mv_n3_t=round(t(x.mv_n3.dropna()), 2),
                mean_abs_atr_dollars=round(x.A.mean(), 2)))
    return pd.DataFrame(rows)


if __name__ == "__main__":
    ev = run()
    ev.to_pickle(os.path.join(C.CACHE, "events.pkl"))
    sets = label(ev)
    s = summarize(sets)
    # signal stage is reported on DESIGN only (validation/holdout rows are kept in the pickle, not printed, until
    # finalists are fixed)
    sd = s[s.period == "design"]
    sd.to_csv(os.path.join(C.HERE, "signal_stage_design.csv"), index=False)
    pd.set_option("display.width", 250)
    print(sd.to_string(index=False))
