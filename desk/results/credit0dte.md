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

## Question
Can a SPY same-day $1-wide put credit spread with max loss <= $60 (credit >= 0.41) make money after costs, in
the three source versions: floor-insurance ATM with SMA20 filter and 1.5x stop, tishan's expected-move version
with event skips, and a $1-wide version of harunsaglam85's 0.20-delta R3D rule?

## Signal stage (model-free, design 2005-2017, signal_grid.csv)
Chance SPY closes below the short strike, mean intrinsic loss of the $1 spread at the close, break-even credit
(= loss + $0.0008 fees, held to the close). All days, real $1 strikes [Certain, computed]:

| entry | strike | median distance | P(close < short) | P(close < long) | break-even |
|---|---|---|---|---|---|
| 09:45 | first strike above spot | +0.32% | 68.8% | 26.8% | 0.474 |
| 09:45 | nearest at/below spot (ATM rule) | -0.33% | 26.8% | 7.7% | 0.160 |
| 10:15 | 0.84 EM (about 0.20 delta) | -1.15% | 4.3% | 1.0% | 0.024 |
| 10:15 | 1.0 EM (tishan) | -1.30% | 3.0% | 0.65% | 0.016 |
| 13:00 | ATM | -0.33% | 20.2% | 3.7% | 0.100 |

SMA20-above days lower the break-even modestly (09:45 ATM 0.129, 10:15 1.0 EM 0.0097). The harun gate days
(MWF, VIX 15-22, VIX/RV20 >= 1.05) do not lower it (10:15 0.84 EM 0.022).

Break-even vs real quotes (signal_vs_real.csv): design days with VIX 17-23, strikes and width scaled to the
real day's spot, same clock time, against the three real 0DTE chains we have (11-11 11:11, 11-13 10:41, 12-01
09:45 ET):
- At the money: real conservative credit 0.37 / 0.40 / 0.41 vs break-even 0.41 / 0.42 / 0.45. Below break-even
  on all three, by 0.02 to 0.04.
- Short strike 0.11-0.16% in the money (where 0.41+ is paid): real 0.54 / 0.41 / 0.47 vs break-even 0.53 /
  0.50 / 0.54. Below break-even on 2 of 3 (11-11 is 0.01 above).
- 0.3-1.0% out of the money: real minus break-even ranges from -0.14 (11-11) to +0.15 (11-13). Mixed, and those
  spreads pay 0.01-0.27, far under 0.41.
Conclusion of the signal stage: no strike distance gives a $1 spread that both pays 0.41 and is priced above
its historical loss. [Likely; only 3 real chains, all in Nov-Dec 2026.]

## Option stage: design 2005-2017 (summary_design.csv)
| variant | n | win | mean | median | t | cost x1.5 | real-width | vs random (paired t) |
|---|---|---|---|---|---|---|---|---|
| A1-A4, A1s-A4s, B1, C1 | 0 | | | | | | | credit never reached 0.41 |
| A5 | 1360 | 31.9% | -8.15 | -23.16 | -10.7 | -10.03 | -5.44 | -1.82 (t -2.3) |
| A5s | 1987 | 24.4% | -11.50 | -24.16 | -19.5 | -14.49 | -6.34 | -2.82 (t -5.5) |
| C4 | 322 | 45.7% | -10.38 | -8.16 | -5.6 | -12.83 | -6.65 | -4.52 (t -2.1) |
| C4s | 498 | 44.4% | -14.52 | -31.66 | -9.5 | -18.60 | -8.56 | -4.29 (t -2.9) |
| B2 (> $60) | 425 | 71.1% | +0.59 | +0.84 | 1.3 | +0.77 | +0.91 | not eligible |
| C2, C3 (> $60) | 4, 5 | | -3.41, -1.36 | | | | | not eligible |
Vol level x0.8 / x1.2 and mid-triggered stops leave every capped row negative (-7.6 to -16.2).
A5s loses money in every year 2005-2022.

## Validation 2018-2022 (run once, summary_validation.csv)
| variant | n | win | mean | median | t | cost x1.5 | vs random (paired t) | verdict |
|---|---|---|---|---|---|---|---|---|
| A5 | 818 | 30.3% | -9.53 | -23.16 | -10.4 | -11.82 | -3.51 (t -4.2) | fail |
| A5s | 804 | 24.4% | -11.34 | -23.16 | -13.3 | -15.50 | -3.53 (t -4.6) | fail |
| C4 | 213 | 44.6% | -12.49 | -12.16 | -5.3 | -14.56 | -2.58 (t -1.1) | fail |
| C4s | 213 | 45.5% | -13.35 | -25.16 | -5.9 | -17.55 | -3.01 (t -1.4) | fail |
Holdout (2023+) not opened: no finalist passed validation.

## Bankroll (finalist_stats.csv)
$1,000, one contract, 1,000 bootstrap paths of the validation trades: 100% of paths fall below the $59.16
needed for the next trade (median ending equity $41-48). Chronological design + validation drawdown $6,000-32,000,
far past the $400 bar.

## Real expired-option bars (gate 9)
Robinhood 5-minute trade bars for SPY 0DTE puts on 12/07, 12/09 and 12/10 (722-727 strikes). At 09:45 ET, $1
spreads near spot printed 0.37-0.54. The model's mid for the same spreads was 0.39-0.47 (nat 0.34-0.41). Prints
are not quotes and the legs do not trade at the same moment: the bars' high-low range was up to $0.60 on a $2
option. All three days ended near a full loss by 15:00. A trade-by-trade reprice of 2018-2022 is not possible:
0DTE intraday option bars exist only for recent 2026 contracts, and daily bars cannot give a 09:45 entry price.
Gate 9 is therefore not met for any finalist, and all of them had already failed.

## Verdict
No edge. Every $1-wide 0DTE put credit spread that fits $60 lost money in design and validation, with costs x1.0,
x1.5 and at real penny-wide widths, and did worse than the same rule in a random direction. The expected-move and
0.20-delta versions cannot fit $60 at $1 wide (credit 0.01-0.15, never 0.41). The only positive row (B2, 1 EM
out, +$0.59, t 1.3) has a $99 max loss, depends on far-OTM wing pricing the engine gets wrong [Uncertain], and is
excluded.

## Caveats
- Option prices are modeled. Engine 0DTE widths are 3-5x real near the money (real $0.01-0.02 vs model
  $0.03-0.07), so the base rows overstate costs. The real-width run (half-width x0.3) is still -$5 to -$10 a trade.
- Exits fill at the modeled conservative close value. On 3-21% of A5/C4 trades at low historical prices this
  exceeded the $1 width (losses up to -$71 on a $59 max loss). A real trader would let the spread expire instead.
  The rescaled A5s has none of these.
- Before 2022 these are synthetic 0DTE options: SPY had no same-day expiry on most days.
- Events: the calendar starts in 2022. Event skips in B1/B2 apply only from 2022, so design and 2018-2021
  validation trade through events. No dates were reconstructed.
- VIX3M not available: VIX/RV20 >= 1.05 is a stand-in and measures something different.
- Trades are one per day, but days cluster in regimes (2008, 2020). 17 option-stage variants plus a signal grid
  were examined, so the bar is t >= 2 (t >= 3 if the grid is counted). No row comes close to either bar.
- The real-quote comparison uses three chains from Nov-Dec 2026 at VIX 18-22, and the real-bar check uses 3 days.
