"""How quiet is the week from 12/24 to 12/31? A few seconds. Result: desk/results/idea_odds_check.md
Daily moves in the 12 sessions after 12/23, 2022 to 2025, over each stock's own usual move, against the same thing for every other start day.
Report days are left out. Daily prices come from the pulls saved on 2026-12-23 and 2026-12-24."""
import os, sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
sys.path[:0] = [os.path.join(ROOT, "tools"), ROOT]
import idea_odds as I  # noqa: E402

old, new = (I.saved_bars(datetime(2026, 12, 24, h, 59, tzinfo=timezone.utc)) for h in (4, 23))
reports, quiet, usual, names = I.load_reports(files=30), [], [], 0
for s in sorted(set(old) | set(new)):
    f = pd.concat([d[s] for d in (old, new) if s in d])
    f = f[~f.index.duplicated(keep="last")].sort_index()
    if len(f) <= 800:
        continue
    names, r = names + 1, np.log(f["close"]).diff().values
    if reports.get(s):
        r = np.where(I.report_days(f, [pd.Timestamp(d) for d in reports[s]]), np.nan, r)
    vol = np.sqrt((I.usual_vol(r, 20) ** 2 + I.usual_vol(r, 60) ** 2) / 2)
    starts = {int(f.index.searchsorted(pd.Timestamp(f"{y}-12-23"), "right")) - 1 for y in range(2022, 2026)}
    for k in range(61, len(f) - 13):
        z = r[k + 1:k + 13] / vol[k] if vol[k] > 0 else np.array([np.nan])
        if np.isfinite(z).all():
            (quiet if k in starts else usual).append(z)
quiet, usual = np.array(quiet), np.array(usual)
print(names, "stocks and funds,", len(quiet), "Christmas windows,", len(usual), "others")
for name, a, b in (("first five sessions", 0, 5), ("next seven", 5, 12)):
    q, u = quiet[:, a:b], usual[:, a:b]
    print(f"{name}: {np.sqrt((q ** 2).mean() / (u ** 2).mean()):.2f} of a usual move (root mean square), {np.abs(q).mean() / np.abs(u).mean():.2f} (average size)")
