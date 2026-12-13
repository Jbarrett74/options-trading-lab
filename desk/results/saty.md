# saty family (prsdro/spy: Saty ATR levels, pivot ribbon, Phase Oscillator) as SPY debit spread entries

Date 2026-12-13. Spec: desk/specs/prsdro__spy.md. Scripts: desk/lab/strategies/saty/. Read-only research; no orders.

## Question
Do the prsdro/spy signals (S1 bull Bilbo GG, S2 bear Bilbo GG, S3 call trigger confirmation, S4 10-minute
compression release) predict SPY well enough that a 1- or 2-wide short-dated debit spread in the signal's direction,
max loss <= $60 incl. fees, makes money at conservative fills?

## Data problem found first (affects every agent using the engine's intraday path)
[Certain] backtests/spy_1min/data/candles_1m.csv.gz timestamps are US/Eastern wall time, not UTC. The 09:30 bar's
open equals the official open (2015-03-02 210.78, 2015-06-01 211.94, 2008-10-10 86.82 vs 86.76, 2024-03-05 510.24)
and read as ET every session has 390 bars. engine._build_intraday_cache converts them as UTC, so engine.intraday(),
spot_at(), load_days().entry and simulate_spread() marks for 2000-01-03..2026-04-09 are shifted 4 h (summer) or
5 h (winter): the engine's "09:30" bar is really 13:30/14:30 ET and winter sessions end at the real 15:00. The
loader example backtests/spy_1min/study_put_spread_distance.py has the same error. Engine pricing (price_spread,
model_iv, vix_est) is not affected. This study loads the file itself as ET (common.py) and uses the engine only for
pricing. engine.py was not edited (not this agent's file).
Also: the daily file and the 1-minute data differ by > 0.2% on many 2000-2010 days (opens in 2010, closes in
2000-2008); which is right is not found. Levels, ATR and forward closes here are built from the 1-minute RTH bars,
as the source does.

## Method
- Levels: prior RTH close +/- 0.236/0.382/0.618 x daily ATR14 (Wilder), ATR known at the prior close.
- PO: EMA3 of ((close - EMA21)/(3 x ATR14)) x 100, RTH-only bars, continuous across days. 1-hour bars anchored
  09:30; the PO used is the last hourly bar closed at the trigger minute. S4 compression tracker is OUR
  reconstruction (2 x stdev21 vs 2.0 / 1.854 x ATR14 on 10-minute bars) [Uncertain]; first release per day after
  >= 3 compressed bars, release bar end 10:00-13:45, direction EMA21 vs EMA48.
- Entry at the close of the trigger bar (1-min S1/S2, 3-min S3, 10-min S4). Gap opens already past the GG target
  skipped. Nothing after the entry bar decides entry.
- Signal stage (design 2005-2017 only): signed move to the close and the next 1-3 closes (ATR units), target hit,
  target before a 10-minute close back through the trigger, target before a touch of the prior close, a symmetric
  +/-0.236 ATR bracket, and the same target/stop geometry mirrored in the opposite direction (random-direction
  reference).
- Option stage: desk/lab/engine.py pricing (calibrated; held-out 1-wide mid MAE $0.058/share, 5-wide $0.158;
  0DTE leg mids biased +$0.36 near ATM; see desk/lab/calibration.md). Nearest listed expiry <= 7 calendar days
  (DTE 0-7), entries by 15:30, skip FOMC/CPI/jobs days (2022+ only). Strikes on a $1 grid: 'spec' = long at the
  strike nearest the trigger level, short W further (W = 1 or 2); 'fit' = step the long leg out of the money until
  the debit fits. Cap: conservative debit <= min(0.59, W/2). Exit at the first of: target touch (priced at spot =
  target), 10-minute close back through the trigger, S4 +120 min, 15:45. Buy ask / sell bid, $0.04 per contract
  per leg each way; cost x1.0 and x1.5. Random-direction baseline = mean of the trade and its mirror.
- Variants: 20 candidate option variants (S1, S2, S1+S2 before 12:00, S3, S4 x W1/W2 x spec/fit) plus 8 reference
  rows (unfiltered GG bull/bear) plus IV sensitivity (VIX input x1.2, x1.4) on one variant. More than 20 tried, so
  the t bar is 3.0.

## Signal stage, design 2005-2017 (desk/lab/strategies/saty/signal_stage_design.csv)
| Set | n | target hit | target before stop | mirror | bracket win/loss | move to close (ATR, t) | next 1 close (ATR, t) |
|---|---|---|---|---|---|---|---|
| GG bull, all | 1524 | 0.569 | 0.464 | 0.488 | 0.430/0.463 | +0.007 (0.50) | +0.025 (1.15) |
| S1 Bilbo bull | 102 | 0.412 | 0.343 | 0.392 | 0.333/0.422 | +0.017 (0.54) | +0.005 (0.08) |
| GG bear, all | 1450 | 0.595 | 0.454 | 0.548 | 0.414/0.515 | -0.028 (-1.85) | -0.086 (-3.53) |
| S2 Bilbo bear | 61 | 0.607 | 0.393 | 0.574 | 0.377/0.590 | -0.197 (-2.25) | -0.171 (-1.43) |
| S1+S2 before 12:00 | 106 | 0.557 | 0.387 | 0.538 | 0.358/0.575 | -0.081 (-1.46) | -0.057 (-0.71) |
| S3 call trigger | 992 | 0.738 | 0.418 | 0.488 | 0.379/0.493 | -0.008 (-0.52) | +0.030 (1.11) |
| S3b put trigger (ref) | 966 | 0.768 | 0.458 | 0.524 | 0.400/0.531 | -0.027 (-1.57) | -0.076 (-2.65) |
| S4 compression | 1516 | 0.538 | 0.538 | 0.562 | 0.440/0.462 | -0.021 (-1.70) | -0.047 (-2.12) |
Moves are signed in the signal's direction (negative = against the signal).
Reading: S3's 73.8% target hit reproduces the source's 73.8% exactly, but the target is only 0.146 ATR away and
the mirrored geometry is hit before its stop more often (0.488 vs 0.418). For every set the target-before-stop rate
is below its mirror and the bracket loses more than it wins: after a level break SPY tended to revert, not
continue. The Bilbo filter did not reproduce (S1 0.412 vs claimed 0.777; S2 0.607 vs 0.902) and our samples are
smaller (102/61 in 13 years vs 372/265 in 26); likely a definition gap (the source's hourly bars may include
extended hours) [Likely].

## Option stage, design 2005-2017 (option_stage_design.csv), cost x1.0, per spread, fees included
| Variant | n | win | mean | median | t | mid mean | x1.5 mean | random-dir mean |
|---|---|---|---|---|---|---|---|---|
| S1 W1 spec | 58 | 0.36 | -5.23 | -7.66 | -3.26 | -1.26 | -6.38 | -4.14 |
| S1 W1 fit | 82 | 0.34 | -5.12 | -7.16 | -4.29 | -1.10 | -6.22 | -4.15 |
| S1 W2 spec | 43 | 0.40 | -5.23 | -7.16 | -2.27 | -1.69 | -6.03 | -3.82 |
| S1 W2 fit | 82 | 0.35 | -5.12 | -8.16 | -3.71 | -1.47 | -6.06 | -4.20 |
| S2 W1 spec | 46 | 0.26 | -5.38 | -7.16 | -4.41 | -0.12 | -7.04 | -4.01 |
| S2 W1 fit | 46 | 0.26 | -5.38 | -7.16 | -4.41 | -0.12 | -7.04 | -4.71 |
| S2 W2 spec | 20 | 0.40 | -4.06 | -8.66 | -1.33 | +0.11 | -5.66 | -0.99 |
| S2 W2 fit | 46 | 0.37 | -5.27 | -8.66 | -3.25 | -0.57 | -6.59 | -3.92 |
| S1+S2 <12:00 W1 spec | 70 | 0.31 | -6.09 | -8.16 | -4.99 | -1.43 | -7.48 | -4.40 |
| S1+S2 <12:00 W1 fit | 86 | 0.33 | -5.63 | -7.16 | -5.40 | -1.08 | -6.98 | -4.44 |
| S1+S2 <12:00 W2 spec | 37 | 0.41 | -5.43 | -9.16 | -2.24 | -1.60 | -6.21 | -3.05 |
| S1+S2 <12:00 W2 fit | 86 | 0.37 | -5.40 | -9.16 | -4.24 | -1.29 | -6.43 | -3.95 |
| S3 W1 spec | 330 | 0.23 | -3.90 | -5.16 | -13.36 | +0.12 | -5.01 | -4.16 |
| S3 W1 fit | 610 | 0.17 | -4.31 | -5.16 | -22.59 | -0.15 | -5.47 | -4.41 |
| S3 W2 spec | 215 | 0.36 | -3.40 | -5.16 | -6.46 | +0.18 | -4.25 | -4.02 |
| S3 W2 fit | 610 | 0.27 | -4.01 | -5.16 | -15.77 | -0.15 | -4.98 | -4.12 |
| S4 W1 spec | 800 | 0.27 | -5.31 | -6.16 | -12.69 | -0.86 | -6.59 | -4.87 |
| S4 W1 fit | 1025 | 0.27 | -5.11 | -5.16 | -14.66 | -0.72 | -6.35 | -4.82 |
| S4 W2 spec | 494 | 0.31 | -5.54 | -8.16 | -6.34 | -1.72 | -6.52 | -6.01 |
| S4 W2 fit | 1025 | 0.30 | -5.25 | -7.16 | -10.56 | -1.18 | -6.33 | -4.79 |
| ref GG bull all W1 spec | 564 | 0.41 | -4.66 | -4.16 | -10.09 | -0.55 | -5.74 | -4.27 |
| ref GG bear all W1 spec | 918 | 0.25 | -5.38 | -7.16 | -22.10 | -0.70 | -6.79 | -3.83 |
Max loss per trade: $50.16 (W1) / $59.16 (W2) at x1.0; $59.24 at x1.5. Worst realised trade -$57.16.
0 of 20 candidate variants positive in design. At mid the trades are near zero (-$1.72 to +$0.18); the modeled
bid/ask plus fees (about $4-5 a round trip on a same-day exit) is the whole loss. No signal beat its own
random-direction baseline by a significant margin (best signal-minus-mirror t = +1.46, S3 W2 spec).
IV sensitivity (S3 W2 spec, VIX input x1.0/1.2/1.4): mean -3.40 / -4.04 / -3.90, n 215 / 139 / 81.

## Finalists (written before any validation or holdout look)
Pre-set rule: up to 4 variants with design n >= 50, positive mean at x1.0 and x1.5, beating the random-direction
baseline, ranked by design t. Result: NONE qualify. The family has no finalists and nothing goes to holdout.
Information-only check (not a finalist, cannot pass PREREG): the best in-design configuration (highest design mean
with n >= 50) = S3 call trigger, W2, spec strikes, is run once on validation 2018-2022 with the bootstrap
bankroll test. Holdout 2023+ is not looked at.

## Validation 2018-2022 (information only; one look)
S3 call trigger, W2, spec: n 53 (244 of 297 skipped because the 2-wide debit exceeded $0.59 at higher SPY
prices), win 22.6%, mean -$7.82, median -$11.16, t -5.08, mid mean -$4.02, x1.5 mean -$8.44, max loss $59.16.
Opposite-direction mean -$0.87, random-direction mean -$4.37 (signal minus mirror t -1.88). 48 of 53 were 0DTE.
Bootstrap (1,000 paths of the 53 trades, $1,000 start, one contract): 0.0% of paths unable to trade, median end
$587.52 (5th-95th pct $456-$727). Actual sequence ended $585.52, worst drawdown $450.00 (PREREG bar < $400: fail).
Holdout: not looked at.

## Verdict
No edge. 0 of 20 candidate variants positive in design; no finalists; the best in-design configuration lost more
in validation. Fails PREREG items 3, 4, 5 and 6. Do not trade these signals as debit spreads.
[Certain] numbers above are read from this study's output files. [Likely] the conclusion holds under the source's
exact PO definition too, because even the unfiltered GG and S3 sets (n ~1,000-1,500) show reversion after the
level break and the option P&L at mid is about zero.

## Caveats
- Option prices are modeled (no historical quotes). Engine error: held-out 1-wide mid MAE $0.058/share, 0DTE leg
  mids +$0.36 too high near ATM; widths before ~2012 were probably wider than modeled (makes results worse, not
  better). The loss is mostly the modeled bid/ask on two same-day round trips.
- Target exits are priced as if the spread traded at spot = target at that minute (slightly generous).
- Design 2005-2017 had no daily expiries: DTE 0-7 mix (0: 820, 1: 863, 2: 690, 3: 580, 4: 465, 7: 117 events);
  pre-2010-06 entries mostly had no expiry within 7 days and were skipped.
- Bilbo sets are small (102 and 61 design events) and did not reproduce the source's rates; S4's compression
  rule is our reconstruction [Uncertain].
- Event gate only exists from 2022; design trades include FOMC/CPI/jobs days.
- 1-minute vs daily-file price disagreements in 2000-2010 (source of truth not found).
- Multiple testing: 20 candidates + references + IV sensitivity; t bar 3.0. Not relevant here because nothing is
  positive.
- Limits: CLAUDE.md still says $45 per trade / $160 total; the brief, README and playbook say $60 / $200. This
  study used $60 as briefed; 18% of the design W1 trades had a max loss above $45 (debit above $0.44).

## Files
desk/lab/strategies/saty/: common.py (ET loader, levels, PO), signals.py, options.py, bankroll.py, registry.py,
signal_stage_design.csv, option_stage_design.csv, iv_sensitivity_design.csv, best_in_design_validation.csv,
bankroll_validation_best.csv. Per-trade pickles stay in the gitignored cache/ folder.
