"""Build desk/results/originals_registry.csv from the stage outputs (every variant tried)."""
import os
import pandas as pd
from common import OUT, LAB

REPO = os.path.dirname(os.path.dirname(LAB))
DATE = "2026-12-13"
FINAL = {"H1|IWM|bullcall|W2|ret<=-1.5|tp2", "H1|IWM|bullcall|W2|ret<=-1.0|tp2", "H2|IWM|bullcall|W2|opex|hold",
         "H5|IWM|bullput|W2|ret<=-1.5|hold"}
rows = []
sig = pd.read_csv(f"{OUT}/signal_stage_design.csv")
for _, r in sig.iterrows():
    rows.append(dict(family="originals", variant=f"signal|{r.hyp}|{r.ticker}|{r.signal}|H{r.H}",
                     source="underlying only (signal stage)", period="design 2005-2017", n=r.n,
                     win_rate=round(r.up_rate, 3), mean_pnl=round(r.mean_pct, 4), t_stat=round(r.t, 2),
                     **{"cost_x1.5_mean": ""}, max_loss="", verdict="signal stage",
                     date=DATE, notes=("mean_pnl = mean % return; win_rate = share up" if r.hyp != "H3" else
                                       "mean_pnl = realized|move|/implied sd (0.798 = fair); win_rate = median; t vs 0.798")))
opt = pd.read_csv(f"{OUT}/option_stage_design.csv")
h4 = pd.read_csv(f"{OUT}/h4_design.csv")
for df in (opt, h4):
    for _, r in df.iterrows():
        v = r.variant
        verdict = "finalist" if v in FINAL else "not selected"
        if r.get("max_loss_max", 0) > 60:
            verdict = "fail: max loss over $60"
        note = f"random-direction baseline mean {r.random_dir_mean:.2f}; median {r.median_pnl:.2f}; worst {r.worst:.2f}"
        if "fill_rate" in r and pd.notna(r.get("fill_rate")):
            note += f"; limit fill rate {r.fill_rate:.2f}"
        rows.append(dict(family="originals", variant=v, source="desk/lab/engine.py conservative fills",
                         period="design 2005-2017", n=int(r.n), win_rate=round(r.win_rate, 3),
                         mean_pnl=round(r.mean_pnl, 2), t_stat=round(r.t_stat, 2),
                         **{"cost_x1.5_mean": round(r.cost_x15_mean, 2)}, max_loss=round(r.max_loss_max, 2),
                         verdict=verdict, date=DATE, notes=note))
for p in ("validation", "holdout"):
    f = f"{OUT}/finalists_{p}.csv"
    if os.path.exists(f):
        for _, r in pd.read_csv(f).iterrows():
            rows.append(dict(family="originals", variant=r.variant, source="desk/lab/engine.py conservative fills",
                             period=r.period_label, n=int(r.n), win_rate=round(r.win_rate, 3),
                             mean_pnl=round(r.mean_pnl, 2), t_stat=round(r.t_stat, 2),
                             **{"cost_x1.5_mean": round(r.cost_x15_mean, 2)}, max_loss=round(r.max_loss_max, 2),
                             verdict=r.verdict, date=DATE, notes=r.notes))
cols = "family,variant,source,period,n,win_rate,mean_pnl,t_stat,cost_x1.5_mean,max_loss,verdict,date,notes".split(",")
pd.DataFrame(rows)[cols].to_csv(os.path.join(REPO, "desk/results/originals_registry.csv"), index=False)
print(len(rows), "rows")
