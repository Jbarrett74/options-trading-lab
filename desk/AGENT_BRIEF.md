# Brief for every desk research agent (2026-12-13)

Read first: desk/README.md, desk/PREREG.md, desk/specs/INDEX.md and your family's spec files.

Hard rules
- Read-only toward the broker. NEVER place, cancel or change any order. Never change scheduled tasks.
- Never invent numbers. Write "not found" when data is missing. Tag claims [Certain]/[Likely]/[Uncertain].
- No account numbers, names, emails or keys in any file.
- Max loss per trade must be <= $60 including fees ($0.04 per contract per leg each way). Defined risk only.

Data
- SPY 1-minute 2000-01-03 to 2026-04-09: backtests/spy_1min/data/candles_1m.csv.gz (ts,o,h,l,c,v). ts is US/Eastern wall-clock time and rows are newest first until October 2025, so sort first. Loader example: desk/lab/engine.py. Do not copy the loaders in backtests/spy_1min/, they read the file wrong.
- desk/lab/data/: spy/qqq/iwm daily, spy/qqq/iwm 5-minute (recent), vix_daily_rh.csv. VIX history 1993-2026: backtests/vrp_study/prices_spy_vix.csv.
- Events 2022+: data/reference/events_calendar.json.
- Option prices: desk/lab/engine.py (calibrated model) once it exists with desk/lab/calibration.md. If it is not there yet, do the signal stage only, and use a clearly labelled stand-in (Black-Scholes, IV = VIX/100 times a skew factor, half-spread 0.05 per leg) marked PROVISIONAL. Re-run with the engine if it appears before you finish.

Method (PREREG.md is binding)
1. Signal stage: does the rule predict the underlying (direction, move size, chance to finish past a strike)? Design period 2005-2017 only.
2. Option stage: P&L per trade at conservative fills, cost x1.0 and x1.5.
3. Choose at most 4 finalists per family using design results only, and write them into your results file BEFORE running validation.
4. Validation (2018-2022) once per finalist. Holdout (2023+) once, only for finalists that pass validation.
5. t-stat uses n divided by the holding overlap (1 for same-day trades). If you tried more than 20 variants, the bar is t >= 3.

Outputs (only your own files, to avoid git conflicts)
- desk/results/<family>.md: question, method, every variant tried, finalists, validation/holdout outcomes, verdict, caveats.
- desk/results/<family>_registry.csv with header: family,variant,source,period,n,win_rate,mean_pnl,t_stat,cost_x1.5_mean,max_loss,verdict,date,notes
- Scripts under desk/lab/strategies/<family>/.
- Commit only your files. End the message with the attribution lines your session gives you,
  then git pull --rebase origin main and git push origin main (retry up to 4 times).

Report back in under 30 lines: finalists, the design/validation/holdout table, verdict per finalist, the biggest caveat, commit hash.
