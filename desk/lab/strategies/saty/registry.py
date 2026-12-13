"""Write desk/results/saty_registry.csv from the summary CSVs in this folder."""
import os
import pandas as pd
import common as C

H = C.HERE
rows = []
sig = pd.read_csv(os.path.join(H, "signal_stage_design.csv"))
for r in sig.itertuples():
    rows.append(dict(family="saty", variant=f"signal:{r.set}", source="prsdro/spy", period="design", n=r.n,
                     win_rate=r.tgt_before_stop, mean_pnl="", t_stat=r.mv_close_t, **{"cost_x1.5_mean": ""},
                     max_loss="", verdict="no edge (signal below its mirrored geometry)", date="2026-12-13",
                     notes=f"signal stage; win_rate=target before 10-min stop (mirror {r.mirror_tgt_before_stop});"
                           f" t_stat=move to close in ATR, mean {r.mv_close_mean_atr}; target hit {r.tgt_hit}"))
opt = pd.read_csv(os.path.join(H, "option_stage_design.csv"))
for r in opt.itertuples():
    ref = r.set.startswith("GG")
    rows.append(dict(family="saty", variant=r.variant, source="prsdro/spy", period="design", n=r.n,
                     win_rate=r.win_rate, mean_pnl=r.mean_pnl, t_stat=r.t_stat,
                     **{"cost_x1.5_mean": opt.loc[r.Index, "cost_x1.5_mean"]}, max_loss=r.max_loss,
                     verdict="reference (unfiltered GG)" if ref else "fail design (mean < 0)", date="2026-12-13",
                     notes=f"engine pricing; mid mean {r.mean_pnl_mid}; random-direction mean {r.random_dir_mean};"
                           f" DTE 0-7; skipped cap {r.skipped_cap}"))
ivs = pd.read_csv(os.path.join(H, "iv_sensitivity_design.csv"))
for r in ivs[ivs.iv_factor != 1.0].itertuples():
    rows.append(dict(family="saty", variant=f"{r.variant}|iv{r.iv_factor}", source="prsdro/spy", period="design",
                     n=r.n, win_rate=r.win_rate, mean_pnl=r.mean_pnl, t_stat=r.t_stat,
                     **{"cost_x1.5_mean": ivs.loc[r.Index, "cost_x1.5_mean"]}, max_loss=r.max_loss,
                     verdict="fail design", date="2026-12-13", notes="VIX input scaled by iv factor"))
v = pd.read_csv(os.path.join(H, "best_in_design_validation.csv")).iloc[0]
b = pd.read_csv(os.path.join(H, "bankroll_validation_best.csv")).iloc[0]
rows.append(dict(family="saty", variant=v.variant, source="prsdro/spy", period="validation", n=v.n,
                 win_rate=v.win_rate, mean_pnl=v.mean_pnl, t_stat=v.t_stat, **{"cost_x1.5_mean": v["cost_x1.5_mean"]},
                 max_loss=v.max_loss, verdict="fail validation (info only, not a finalist)", date="2026-12-13",
                 notes=f"best in-design config; random-direction mean {v.random_dir_mean}; bootstrap ruin "
                       f"{b.ruin_pct}% median end ${b.median_end}; worst drawdown ${b.worst_drawdown_actual}"))
cols = "family,variant,source,period,n,win_rate,mean_pnl,t_stat,cost_x1.5_mean,max_loss,verdict,date,notes".split(",")
pd.DataFrame(rows)[cols].to_csv(os.path.join(C.REPO, "desk", "results", "saty_registry.csv"), index=False)
print(len(rows))
