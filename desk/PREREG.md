# Pre-registration: how a strategy earns real money (written 2026-12-13, before any v2 result)

Nothing here changes after results are seen. Changes go under "Amendments" at the bottom with a reason.

## Data
- SPY 1-minute bars 2000-01-03 to 2026-04-09 (backtests/spy_1min/data/candles_1m.csv.gz), extended to December 2026 with Robinhood bars where available.
- VIX daily close (backtests/vrp_study/prices_spy_vix.csv, extended with Robinhood index bars).
- Events calendar 2022 onward (data/reference/events_calendar.json).
- No historical option quotes exist here. Option prices are modeled by desk/lab/engine.py, which is calibrated to real Robinhood quotes. Every result reports the model's measured pricing error.
- No historical open interest exists, so gamma (GEX) cannot be backtested. The gamma check is tested forward only, as a paper gate.

## Periods (fixed)
- Design: 2005-01-01 to 2017-12-31. Rules and parameters are chosen here only.
- Validation: 2018-01-01 to 2022-12-31. Looked at once per candidate.
- Holdout: 2023-01-01 to the latest data. Looked at once, only for candidates that pass validation.

## Fills and costs
- Conservative: buy at modeled ask, sell at modeled bid, plus $0.04 per contract per leg each way.
- Robustness: the result must still be positive with costs 50% higher.

## Pass bar (all required)
1. Max loss per trade at most $60 including fees.
2. At least 100 trades in design plus validation.
3. Mean P&L per trade positive in design, in validation and in holdout, at conservative fills.
4. t-stat at least 2.0 on design plus validation, with n divided by the holding overlap. If more than 20 variants were tried in a family, the bar is 3.0.
5. Positive with costs 50% higher.
6. Bankroll test: starting at $1,000, sized at one contract, the worst drawdown stays under $400.
7. Then 20 paper trades live with the gamma gate logged. Live mean must not be worse than the backtest mean minus two standard errors.

## Bookkeeping
- Every variant tried is logged in desk/registry.csv (family, variant, period, n, mean, t, verdict). Nothing is deleted. The risk gate treats a strategy as passed only if its verdict there is exactly PASS.
- "Profitable" means passing this bar. If nothing passes, the report says so.

## Amendments
- 2026-12-13, data bug (before any v2 result was reported to the user): the SPY 1-minute file's timestamps are US/Eastern wall-clock time, not UTC. The engine and older scripts read them as UTC, so intraday entries and stops were shifted by 4-5 hours. Engine fixed in desk/lab/engine.py; every SPY intraday result produced before the fix must be re-run. QQQ/IWM results use daily data only and are not affected. Old studies in docs/findings.md sections 7-12 used the same wrong conversion (entry was really about 2-3pm ET and the exit price came from the 8pm after-hours bar) and are flagged there.
- 2026-12-13, stricter gates added after the first results, never looser: (8) a finalist must beat the same trade taken in a random direction (or on random days) by t >= 2, because random-direction IWM debit spreads came out positive, which points to a pricing bias; (9) every finalist must be repriced on real expired-option bars (Robinhood get_option_historicals, available back to about 2018) and stay positive.
- 2026-12-14, engine v2 plan (written before any harvested price was analysed). The user approved rebuilding the engine on real option prices.
  - Data: Robinhood expired monthly options on SPY, QQQ and IWM, expiries 2018-01 to 2026-11, daily closes only. Probes found expired contracts back to late 2017 and none for 2015. Intraday bars on a 2018 contract were all gap-fill, so no intraday real prices exist for the older years. Fixed grid in desk/lab/realopt/make_plan.py: 30, 15, 5 and 1 sessions before expiry, strikes at 0, 1, 2 and 5 percent from spot.
  - Fit: implied vol is backed out of each real close (Black-76 on the put-call-parity forward). The v2 surface is fitted on expiries 2018-2021 only. Its error is then checked once on expiries 2022-2026 and must beat engine v1 per ticker. The ATM level may use only inputs known at the time (VIX close and the ticker's own trailing 20-day realized vol). v1's smile and term shape are kept unless the 2018-2021 data rejects them.
  - Use: before 2018 there is no real check, so v2 is a model there. Gate 9 (reprice finalists on real bars) stays.
  - Bid/ask: no historical quotes exist in this data. The half-width model stays fitted on the 2026 quotes and is [Uncertain] for older years.
  - Retired families stay retired. None of them failed only because of the engine: Saty broke even at mid and lost to the bid/ask, 0DTE credit needs same-day prices v2 does not have, the IWM dip call failed on real prices directly, and the regime gates never reached t 3. v2 is for new designs and fair QQQ/IWM pricing.
- 2026-12-22, correction to the 2026-12-13 data bug note: the 1-minute file is also stored newest bar first until October 2025. The old studies behind docs/findings.md sections 7-12 took the last evening bar as the entry and an early-afternoon bar as the close. They were rerun with the bars sorted, and every no-edge verdict holds (numbers in docs/findings.md). desk/lab/engine.py sorts the file, so desk results are not affected by the order. No gate changes.
- 2026-12-15, engine v2 outcome: the one-time 2022+ check ran on params frozen in commit dfce4c8. v2 beat v1 for IWM (ATM price error $1.56 -> $0.55 per share) and did not beat it for SPY or QQQ (ties at the money, worse out of the money). Per the plan's per-ticker rule, v2 is used for IWM only (engine "adopted" mode). Harvest was stopped partway to save usage; 791 check points on 17 expiries. Details: desk/results/engine_v2.md.
- 2026-12-22, new data, no gate changes: the line above that says gamma cannot be backtested is out of date. A daily index gamma estimate exists from 2011-05-02 on (SqueezeMetrics GEX, public mirror github.com/caribbel/DIX, kept local). It is one firm's whole-index estimate, not the desk's own SPY map, so the forward test in desk/lab/gamma/FORWARD_TEST.md goes on unchanged. First use: desk/specs/gamma_late_2026-12-22.md.
