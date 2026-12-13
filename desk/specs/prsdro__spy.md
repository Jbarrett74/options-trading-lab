# prsdro/spy

## Source
- Repo: https://github.com/prsdro/spy (commit 36c18e5, 2026-06-21)
- Read 2026-12-13 by shallow clone (blobs over 1 MB skipped; read only, nothing run): README.md, analyst/studies_reference.md, KNOWLEDGE.md (call trigger confirmation section), backtest_gg_with_po.py (definitions and bar alignment only).
- This repo is also the source of our SPY 1-minute candles (backtests/spy_1min/fetch_data.sh; not committed because of the license).
- License: no LICENSE file. The README says "for educational and research purposes". No code copied; rules described in our own words.

## Claimed result
Price-level hit rates on SPY 1-minute data, 2000-01 to 2025-10 (about 6,500 days). No option P&L anywhere. The README says: "All statistics are historical and have not been independently verified." No train/test split was found in the documents read, so treat every figure as in-sample.
- Golden Gate (GG) completion baseline: bull 63.0% (n=3,411), bear 65.0% (n=3,200).
- Bilbo GG (1-hour Phase Oscillator filter): bull with PO high and rising 77.7% (n=372); bear with PO low and falling 90.2% (n=265).
- Call trigger confirmation: 73.8% (1,496 of 2,027) reach the next level.
- Trigger box credit spreads: 92.0-98.7% "win" (price does not reach the level) after a 1-hour hold.
- 10-minute compression to expansion: direction "correct" 91%; with 10-minute EMA21 > EMA48 and 180+ minute squeeze, 83.7% bullish (n=522).

## Indicator definitions (as documented)
- ATR levels: daily ATR(14) with Wilder smoothing, from regular-hours data. Levels are the previous regular-session close plus or minus 23.6% (trigger), 38.2% (GG entry, "the gate opens"), 61.8% (GG completion), 78.6%, 100% of ATR, and extensions.
- Pivot ribbon: EMAs 8, 13, 21, 48, 200.
- Phase Oscillator (PO): a 3-period EMA of ((price - EMA21) / (3 x ATR14)) x 100. Zones: high above +61.8, low below -61.8, mid between. Rising means the latest completed bar's PO is above the one before it.
- Bilbo study alignment: the 1-hour PO is taken from the last fully closed hourly bar at the moment of the GG entry (the code shifts hourly bars to their end time before the merge). That avoids look-ahead.

## Rules: directional signals that could drive a debit spread entry
None of these are option rules in the source. Option structure, expiry, width and exits are all DEFAULT (ours) unless marked stated.

| Signal | Trigger (stated) | Direction | Target (stated level) | Invalidation (stated) |
|---|---|---|---|---|
| S1 Bull Bilbo GG | SPY intraday high reaches prior close + 0.382 ATR (first time that day) while the last closed 1-hour PO is above +61.8 and rising | Up | prior close + 0.618 ATR, same day | a 10-minute close back below the +0.236 trigger cuts the completion rate to 45-51% |
| S2 Bear Bilbo GG | SPY intraday low reaches prior close - 0.382 ATR while the last closed 1-hour PO is below -61.8 and falling | Down | prior close - 0.618 ATR, same day | 10-minute close back above the -0.236 trigger |
| S3 Call trigger confirmation | SPY opens between the two triggers (inside the "trigger box"), then the first 3-minute close above the +0.236 trigger | Up | +0.382 ATR | stated only as a statistic (see Red flags) |
| S4 Compression release | 10-minute PO compression (squeeze of 30+ minutes) releases; direction taken from 10-minute EMA21 vs EMA48 | Up if EMA21 > EMA48, else down | measured as the move over the next 120 minutes | not stated |

Option layer, all DEFAULT (ours):
- Ticker SPY. Expiry: same day if listed, else the nearest expiry.
- Entry: at the first 1-minute close after the trigger, buying at the modeled ask and selling at the modeled bid.
- Strikes: long leg at the $1 strike nearest the trigger level, short leg at the $1 strike nearest the stated target level, so the spread spans exactly the move the signal predicts. Width = that distance, minimum $1.
- Skip if the conservative debit is above $0.59 (the $60 cap) or above half the width (reward to risk below 1.0, the playbook's check).
- Exit: sell when SPY touches the target level, or at the first 10-minute close through the invalidation trigger, or at 15:45 ET, whichever comes first. Never held to settlement.
- Gates: skip FOMC, CPI and jobs days (2022+, data/reference/events_calendar.json). No gamma gate in the backtest (no history).

## Parameters
ATR length 14 (Wilder), level fractions 0.236 / 0.382 / 0.618, PO EMA21 / ATR14 / smoothing 3, PO zone cut 61.8, PO timeframe 1 hour (S1, S2) or 10 minutes (S4), trigger bar 3 minutes (S3), invalidation 10-minute close, EMA 21/48 (S4), compression minimum 30 minutes; DEFAULT exits 15:45, debit cap $0.59.

## What our data can test
- SPY 1-minute 2000-2026 (the same data the studies used, extended to 2026-04-09): yes for every signal and every stated level.
- Option P&L: modeled by desk/lab/engine.py; no historical quotes. The study's hit rates can be reproduced without any option model.
- Events: 2022+ only.
- Overall: yes (all rule inputs available); option prices modeled.

## Fit to a $60 max loss
- A debit spread's max loss is the debit plus fees: debit x 100 + $0.16. Fits whenever the debit is at most $0.59.
- The trigger-to-target distance is 0.236 ATR (S1, S2) or 0.146 ATR (S3). At recent SPY levels that is a few dollars or less [Likely], so $1-$2-wide spreads span it.
- Verdict: fits. This is the one family in this batch whose natural structure fits $60.

## Variants worth testing (chosen before any result)
1. S1 bull Bilbo GG, call debit spread from GG entry to GG completion, DEFAULT exits: the strongest bull claim with a stated, non-outcome-conditioned trigger.
2. S2 bear Bilbo GG, put debit spread, DEFAULT exits: the strongest claim overall (90.2%); bearish moves are faster, which suits a same-day spread.
3. S1 + S2 pooled, but entry only before 12:00 ET: the study's own timing table shows completion falling through the day (bull 86% at the open to 16% at 15:00), so an early cutoff is stated evidence, not a fit to our results.
4. S3 call trigger confirmation, call debit spread trigger to +0.382: the largest sample (2,027) and the base rate 73.8% that does not condition on the outcome.

## Red flags
- Statistics that condition on the outcome (do not use them as entry evidence):
  - "Clean run hit rate 97.1%" (call trigger confirmation) counts only runs with no close back below the trigger before the target. That is a condition on the future path.
  - "Trigger holds: 84-89% GG completion" vs "breaks: 45-51%" splits trades by what happened after entry.
  - "Expansion direction correct 91% (max profit > max drawdown)": the direction is labelled at the release and the gain is measured from the compression midpoint, so part of the move may already be in the label [Likely].
  - Trigger box "GG open rates, held 1 hour: 82%": the study says most GGs open during the hold itself, so the condition and the outcome overlap.
- Hit rates are touches, not option P&L. A touch of the target does not mean a debit spread sells at its max value; same-day spreads near expiry sell near intrinsic, but bid/ask still applies.
- Many conditional cuts over one dataset (26 studies, several hundred cells); no train/test split found. The 94% weekly bear Bilbo has n=54.
- The README notes the 1-hour PO has a known accuracy gap from extended-hours ATR inflation.
- "Not independently verified" (README).
