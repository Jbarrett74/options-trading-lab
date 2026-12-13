# kapilcdave/floor-insurance-bot

## Source
- Repo: https://github.com/kapilcdave/floor-insurance-bot (commit 12af448, 2026-08-22)
- Read 2026-12-13 by shallow clone (read only, nothing run): README.md, .env.example, docs/CREDIT_STRUCTURE.md, docs/ATM_TREND_RESEARCH.md, docs/IMPLIED_MOVE_RESEARCH.md. Other research ledgers were only skimmed through the README.
- License: MIT (LICENSE file present). Copying is allowed with the notice kept; we describe the rules in our own words anyway.

## Claimed result
All negative or too small. Data: Alpaca one-minute option TRADE bars (not bid/ask), 2024-02-01 to 2026-07-17, chronological train / validation; a final holdout (2026-07-20 to 2026-08-18) is still sealed. Costs $0.02 per side slippage plus $0.10 fees per spread.
- Buffered put spread (the original bot): 36 structures declared in advance. Credit is 7% to 9% of the width at any width. The shipped $15 buffer met its $0.05 minimum on 7 of 615 sessions. Three structures survived costs; the best (`buf5_w5_stop1_hold`) made $4.36 per contract, about 3.9% a year at 5% account risk, and it is the best of 36 on the same sessions.
- ATM put spread with a daily SMA20 trend filter (the current hypothesis), 12 variants declared before results: none passed. SPY "above", 1.5x stop: -$3.55 per trade train (321), -$2.06 validation (99). SPY crossover, 2x stop: +$2.75 (20) / +$1.57 (9), too few. IWM crossover is kept in shadow mode only (23 / 11 trades).
- Implied-move put spread (one or 1.25 ATM-straddle moves below SPY): rejected; only 15 of 461 training sessions paid $0.15 at one move.
- $2-wing SPY iron fly: -$16.63 / -$13.98 per trade.
- In/out-of-sample: train and validation reported; holdout unopened.

## Rules (current ATM strategy, from README and .env.example defaults)
| Item | Rule |
|---|---|
| Ticker | SPY, QQQ or IWM (shipped default IWM; SPY tested) |
| Structure | Put credit spread |
| Entry day | Any regular session whose prior daily close passes the trend filter |
| Trend filter | `above`: prior close above its 20-day simple average (completed sessions only). `crossover`: prior close crossed from at-or-below to above. |
| Entry time | 09:45 ET (entry cutoff 14:00) |
| Expiry | Same day (0DTE) |
| Short strike | Nearest put strike at or below spot (at the money) |
| Width | $1 (long put exactly one width lower) |
| Minimum credit | $0.05 live |
| Stop | Close when the executable spread debit reaches 1.5x the entry credit (the ATM research also tried 2x and none) |
| Profit target | None by default (50% was tested and lost to holding) |
| Time exit | Flatten at 15:00 ET; never held to settlement |
| Re-entry | One entry per day |
| Settlement | Not applicable (closed at 15:00) |

Legacy buffered rule (for reference): 09:45 entry, short strike a fixed dollar buffer below spot ($5/$10/$15), width $1/$3/$5, stop when SPY trades down to $1 or $3 above the short strike (evaluated on minute lows), 50% target or hold, 15:00 flatten, minimum credit 5% of width.

## Parameters
trend window 20, trend mode above/crossover, entry 09:45, strike selection ATM, width $1, stop 1.5x credit, take profit none, hard close 15:00, min credit $0.05, max 1 entry per day.

## What our data can test
- SPY 1-minute 2000-2026: yes for the 09:45 price, the stop path (minute lows) and the 15:00 exit.
- SMA20 trend from daily closes: yes. QQQ and IWM daily: yes for the filter, but no QQQ/IWM intraday bars, so SPY only.
- ATM 0DTE credit: modeled only. Our model has no real 0DTE quotes; the source had real trade prints, which are closer to reality than our model.
- SPY same-day expiries did not exist on every weekday before late 2022 [Likely, not verified here].
- Overall: partly (all rule inputs exist for SPY; the option leg is modeled).

## Fit to a $60 max loss
- Max loss = ($1 - credit) x 100 + $0.16 fees. Fits when the credit is at least $0.41.
- An at-the-money short put on a $1 spread has about 50 delta, so the credit is typically near half the width [Likely]; the docs read do not report the ATM credit ("not found").
- Verdict: fits on days the conservative credit is at least $0.41. The rule needs a DEFAULT (ours) skip: no entry if the conservative credit is below $0.41.

## Variants worth testing (chosen before any result)
1. SPY, `above` filter, 1.5x stop, no target, 15:00 exit, skip if credit < $0.41: the source's main SPY row with our $60 cap added.
2. Same with no stop (hold to 15:00): the source found stops cost money in other families; this checks it here.
3. Same with no trend filter (every day): the baseline needed to see whether SMA20 adds anything.
4. SPY `crossover` filter, 2x stop: the source's only positive SPY row (20 / 9 trades); 26 years gives it a real sample.

## Red flags
- The author rejected every SPY variant on real trade prints; our modeled test can only check whether 2024-2026 was unusual.
- Trade prints are not executable quotes; the author says so.
- docs/CREDIT_STRUCTURE.md has an internal inconsistency: row `buf10_w3_stop1_tp0.5` shows a net average ($11.18) above its gross ($9.12), which cannot happen after costs. Also noted in our 2026-11-23 survey.
- A 1.5x stop on an ATM 0DTE spread triggers on ordinary noise; the stop rule dominates the result.
