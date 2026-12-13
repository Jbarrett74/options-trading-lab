"""Bootstrap bankroll test on the validation trades of the best in-design configuration (information only).
1,000 paths, each resampling the n out-of-sample trades with replacement, one contract per trade, start $1,000.
Ruin = equity below the largest max loss (cannot open another trade). Also PREREG worst drawdown on the actual
ordered sequence."""
import os
import numpy as np
import pandas as pd
import common as C

tr = pd.read_pickle(os.path.join(C.CACHE, "trades_validation_best.pkl"))
t = tr[(tr.skip == "") & (tr.cost_mult == 1.0)].sort_values(["date", "minute"])
p = t.pnl.values
ml = t.max_loss.max()
rng = np.random.default_rng(20261213)
ends, ruined = [], 0
for _ in range(1000):
    eq = 1000.0
    dead = False
    for x in rng.choice(p, size=len(p), replace=True):
        if eq < ml:
            dead = True
            break
        eq += x
    ruined += dead or eq < ml
    ends.append(eq)
cum = 1000 + np.cumsum(p)
dd = (np.maximum.accumulate(np.r_[1000, cum]) - np.r_[1000, cum]).max()
out = dict(variant="S3_call_trigger|W2|spec", period="validation", n=len(p), start=1000, max_loss=ml,
           ruin_pct=100 * ruined / 1000, median_end=round(float(np.median(ends)), 2),
           p5_end=round(float(np.percentile(ends, 5)), 2), p95_end=round(float(np.percentile(ends, 95)), 2),
           actual_end=round(float(cum[-1]), 2), worst_drawdown_actual=round(float(dd), 2))
pd.DataFrame([out]).to_csv(os.path.join(C.HERE, "bankroll_validation_best.csv"), index=False)
print(out)
