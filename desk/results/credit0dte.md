# credit0dte: SPY same-day $1-wide put credit spreads (max loss $60)

Family specs: desk/specs/kapilcdave__floor-insurance-bot.md, tishan-perera__spy-credit-spread-bot.md,
harunsaglam85__spy-0dte-trader.md. Scripts: desk/lab/strategies/credit0dte/. Read-only research; no orders.

## Pre-registered option-stage variants (written 2026-12-13 before any option-stage result)

All: SPY, short put K, long put K-1, same-day expiry, one entry per day, conservative fills (buy ask, sell bid,
calibrated engine bid/ask) plus $0.04 per contract per leg each way. Stops and targets are checked at every
1-minute bar close on the modeled conservative close value and filled at that value. Filters use only data known
before the open (prior close, prior VIX close, prior 20-day realized vol). Sessions whose last bar is before
15:50 ET (half days, gaps) are skipped. "Fits $60" = conservative credit >= 0.41.

| id | source | entry | short strike | filter | exits | min credit |
|---|---|---|---|---|---|---|
| A1 | kapilcdave | 09:45 | ATM: nearest $1 strike at or below spot | prior close > SMA20 | stop when debit >= 1.5x credit; else 15:00 | 0.41 |
| A2 | kapilcdave | 09:45 | ATM | SMA20 above | no stop; 15:00 | 0.41 |
| A3 | kapilcdave | 09:45 | ATM | none | 1.5x stop; 15:00 | 0.41 |
| A4 | kapilcdave | 09:45 | ATM | SMA20 crossover | 2x stop; 15:00 | 0.41 |
| A5 | kapilcdave + cap | 09:45 | cap-fit: lowest strike from floor(spot) up to +0.5% whose credit >= 0.41 | SMA20 above | 1.5x stop; 15:00 | 0.41 |
| B1 | tishan | 10:15 | floor(spot - 1.0 x EM), EM = spot x VIX_prev/100 x sqrt(min left/(390x252)) | SMA20 above; skip FOMC/CPI/jobs days (2022+ only) | hold to 15:45 | 0.41 |
| B2 | tishan, uncapped | 10:15 | as B1 | as B1 | 15:45 | 0.01 (does NOT fit $60) |
| C1 | harunsaglam85 R3D, $1 wide | 10:15 | 0.20 delta (engine model) | Mon/Wed/Fri; VIX_prev 15-22; stand-in gate VIX_prev/RV20 >= 1.05 | 50% target, 2x stop, 15:45 | 0.41 |
| C2 | as C1, uncapped | 10:15 | 0.20 delta | as C1 | as C1 | max(0.08, 0.009 x VIX_prev) (source rule; does NOT fit $60) |
| C3 | as C2 without the stand-in gate | 10:15 | 0.20 delta | Mon/Wed/Fri; VIX 15-22 | as C1 | as C2 |
| C4 | R3D gates, cap-fit strike | 10:15 | cap-fit (as A5) | as C1 | as C1 | 0.41 |

Stand-ins and gaps:
- VIX3M is not in our data, so harunsaglam85's VIX3M/VIX >= 1.05 contango gate cannot be applied. Stand-in:
  prior VIX close / prior 20-day realized vol >= 1.05 (both annualised, %). This is a different quantity
  (implied minus realized, not term structure). The RSI(14) > 75 and 1.5%-above-VWAP advisory block is not applied.
- Events: the calendar covers 2022 onward only. Before 2022 the event skip in B1/B2 cannot be applied, so B1/B2
  in design (2005-2017) and validation 2018-2021 trade every event day. No dates were reconstructed from memory.
- SPY same-day expiries did not exist on most weekdays before 2022 (engine.expiry_listed approximation). Before
  then the trades are synthetic 0DTE options priced by the model.

Sensitivities (not used to choose finalists): cost x1.5; vol level x0.8 and x1.2 on the engine's VIX input;
stop and target triggered on modeled mids instead of the conservative value.
Random-direction baseline: same days, same rule mirrored to a call credit spread, side chosen by coin flip
(1,000 draws).

## Amendment 1 (2026-12-13, after the first design run)
What had been seen: trade counts for all variants, and design P&L for A5, B2, C2, C3 and C4. A1-A4, B1 and C1
had zero design trades. Reason: at 2005-2017 prices (SPY $85-270) a $1 spread is 0.4-1.2% of spot, and the
nearest strike below spot sits about 0.3% out of the money, so the at-the-money credit never reached 0.41. Today
(SPY about 700) the same rule is a 0.14%-wide spread right at the money, a different bet.
Added: A1s-A5s and C4s, the same rules run on each session's path multiplied by 700 / prior close, with $1
strikes. Model prices scale with spot, so P&L is per spread in today's dollars. This brings the family to 17
option-stage variants (bar t >= 2.0 by PREREG; t >= 3 is also reported because the signal grid was examined).
B and C at 1 expected move or 0.20 delta pay far below 0.41 at 700 as well, so they were not rescaled.

## Timestamp check (2026-12-13)
This family's loader (common.intraday_table) read the 1-minute file as US/Eastern from its first run (2015-03-02
09:30 bar opens 210.78). After the engine fix (commit 203539e), sim.py matches engine.simulate_vertical to the
cent on 225 trades: 57 on 2026 5-minute days and 168 on 1-minute days sampled 2005-2026 (check_sim.py). The
signal and design stages were re-run after the fix and are unchanged.

## Finalists (chosen from design results only, written before any validation run)
Only 4 variants both fit $60 and trade: A5, A5s, C4, C4s. All four FAIL the design bar already (mean negative,
t between -5.6 and -19.5, worse than the random-direction baseline). They are carried to validation once for
the record and to see whether later years differ (the floor-insurance author lost on 2024-26 prints). Holdout is
opened only if one passes validation. B2 (the only positive design row, +$0.59, t 1.27) is excluded because its
max loss is $99 > $60.
