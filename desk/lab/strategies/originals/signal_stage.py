"""Signal stage, design period 2005-2017 only (pre-registered in desk/specs/claude_originals.md).
H1/H5: forward return from the t+1 entry price to the close H sessions after entry, one trade at a time.
H2: opex-week Monday entry to monthly-expiry Friday close vs other weeks.
H3: realized |move| to the 4th-session close / model implied 1-sd move, gated vs ungated."""
import math
from datetime import date

import numpy as np
import pandas as pd

from common import E, DESIGN, TICKERS, OUT, features, signal_mask, SIGNAL_NAMES, tstat

rows = []
for tk in TICKERS:
    d = features(tk)
    ent = d.entry.values
    cl = d.close.values
    idx = d.index
    ind = np.array([DESIGN[0] <= x <= DESIGN[1] for x in idx])
    for H in (2, 4):
        def run(mask):
            out = []
            i = 0
            n = len(d)
            while i < n - H - 1:
                if mask[i] and ind[i + 1] and not np.isnan(ent[i + 1]):
                    e = ent[i + 1]
                    x = cl[i + 1 + H]
                    out.append(x / e - 1)
                    i = i + 1 + H  # one at a time
                else:
                    i += 1
            return np.array(out)
        base = run(np.ones(len(d), bool))
        rows.append(dict(hyp="H1/H5", ticker=tk, signal="all days", H=H, n=len(base), mean_pct=base.mean() * 100,
                         up_rate=(base > 0).mean(), t=tstat(base), diff_t=np.nan))
        for s in SIGNAL_NAMES:
            r = run(signal_mask(d, s))
            # t of difference vs all-days mean (Welch)
            dt = (r.mean() - base.mean()) / math.sqrt(r.var(ddof=1) / len(r) + base.var(ddof=1) / len(base))
            rows.append(dict(hyp="H1/H5", ticker=tk, signal=s, H=H, n=len(r), mean_pct=r.mean() * 100,
                             up_rate=(r > 0).mean(), t=tstat(r), diff_t=dt))

    # H2 opex week: first session of the week with the third Friday -> that Friday (or Thursday if holiday) close
    wk = pd.Series(idx, index=idx)
    iso = [(x.isocalendar()[0], x.isocalendar()[1]) for x in idx]
    df = pd.DataFrame({"d": idx, "wk": iso, "i": np.arange(len(idx))})
    opex, other = [], []
    for w, g in df.groupby("wk"):
        first, last = g.iloc[0], g.iloc[-1]
        if not (DESIGN[0] <= first.d <= DESIGN[1]) or len(g) < 3:
            continue
        r = cl[last.i] / ent[first.i] - 1
        if np.isnan(r):
            continue
        has_tf = any(x.weekday() == 4 and 15 <= x.day <= 21 for x in g.d) or any(
            x.weekday() == 3 and 15 <= x.day + 1 <= 21 for x in g.d)
        (opex if has_tf else other).append(r)
    opex, other = np.array(opex), np.array(other)
    dt = (opex.mean() - other.mean()) / math.sqrt(opex.var(ddof=1) / len(opex) + other.var(ddof=1) / len(other))
    rows.append(dict(hyp="H2", ticker=tk, signal="opex week", H=0, n=len(opex), mean_pct=opex.mean() * 100,
                     up_rate=(opex > 0).mean(), t=tstat(opex), diff_t=dt))
    rows.append(dict(hyp="H2", ticker=tk, signal="other weeks", H=0, n=len(other), mean_pct=other.mean() * 100,
                     up_rate=(other > 0).mean(), t=tstat(other), diff_t=np.nan))

    # H3: first session each week, |move| from entry to 4th session close vs model ATM implied sd
    ratios = {g: [] for g in ("none", "1.15", "1.30", "1.50")}
    vr = d.vrp_ratio.values
    for w, g in df.groupby("wk"):
        f = g.iloc[0]
        i = int(f.i)
        if not (DESIGN[0] <= f.d <= DESIGN[1]) or i < 1 or i + 4 >= len(d) or np.isnan(ent[i]):
            continue
        S = ent[i]
        vx = E.vix_est(f.d, S, tk)
        if vx is None:
            continue
        exp = idx[i + 4]
        tau = E.tau_days((f.d, "10:07"), exp)
        iv, _ = E.model_iv(tk, S, S, tau, vx)
        sd = float(iv) * math.sqrt(tau / 252)
        ratio = abs(math.log(cl[i + 4] / S)) / sd
        ratios["none"].append(ratio)
        for gname in ("1.15", "1.30", "1.50"):
            if vr[i - 1] >= float(gname):
                ratios[gname].append(ratio)
    for gname, v in ratios.items():
        v = np.array(v)
        # under the model, E|Z| = 0.798 for a normal move; below 0.798 = realized smaller than implied
        rows.append(dict(hyp="H3", ticker=tk, signal=f"vix/rv20>={gname}", H=4, n=len(v), mean_pct=v.mean(),
                         up_rate=np.median(v), t=(v.mean() - 0.798) / (v.std(ddof=1) / math.sqrt(len(v))),
                         diff_t=np.nan))

res = pd.DataFrame(rows)
res.to_csv(f"{OUT}/signal_stage_design.csv", index=False, float_format="%.4f")
pd.set_option("display.width", 200)
print(res.to_string())
