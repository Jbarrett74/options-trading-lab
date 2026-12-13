# YichengYang-Ethan/0dte-strategy

## Source
- Repo: https://github.com/YichengYang-Ethan/0dte-strategy (commit 83bc0a0, 2026-04-21)
- Read 2026-12-13 by shallow clone (read only, nothing run): README.md, docs/R0_RIP_2026_04_21.md, docs/r0_post_mortem_2026_04_21.md, ARCHITECTURE_R0_REBUILD.md (wall and target definitions, by search), src/gex/calculator.py, src/signal/generator.py (the v5 rule).
- License: the README says MIT, but there is no LICENSE file. Treated as no license. No code copied.

## Claimed result
The author says every hypothesis was falsified. Data: Theta Data SPXW 0DTE, minute quotes, trades, Greeks and OI, 952 days (2022-07 to 2026-04), ATM +/-3% strikes.
- v5 1DTE swing rule (negative gamma + spot near the put wall, buy next-day 0.70-delta call): 574-day test, profit factor 1.23-1.77 by bucket (ORIG_IS 30 trades PF 1.77; ORIG_OOS 17 trades PF 1.77; EXT_OOS 87 trades PF 1.23). Adding 2023 as another OOS year: profit factor 0.75-0.91 across signal modes. Attribution: most of the edge coincided with a prior-day SPY drop (mean reversion), not the gamma mechanism. A debit spread ate about 95% of the edge; a long call about 41%. The 0.15 threshold was tightened from 0.3 after seeing the extended OOS data.
- R0 wall-pin test: walls computed at 14:30 ET predicted the 15:55 SPX price WORSE than "spot stays where it is". Mean absolute error vs a flat forecast: dominant wall +36% worse, weighted walls +15% worse, discrete target +44% worse over all 952 days. A 24-cell grid of entry times and windows found zero passing cells.
- Momentum check (negative gamma + spot at an extreme of the wall range): 49 of 49 cells consistent with a random walk.
- One-shot pre-registered rescue (A2, six features at 09:45): best single-feature lift 1.19x against a 2x bar. FAIL. Archived by a pre-committed rule.
- What survived: dealers look net short both calls and puts across VIX terciles (on trade-signed flow), and unconditional 0.20-delta OTM calls with a -40% stop had +378% median winners on 9.7% of winning days.
- Archived short-vol branch: ATM GEX skew predicted intraday realized variance compression, statistically significant but small (R-squared gain +0.008 over persistence), too small to pay for a short straddle's costs.

## Why it was falsified (author's reasoning, summarised)
- Walls were systematically further from the 15:55 close than the 14:30 spot was, so the market was less pinned to walls than to its own inertia.
- Dealer short gamma exists but does not predict direction or pinning at any tested horizon; futures hedging (not testable without ES data) may absorb it.
- The v5 edge was mostly a mean-reversion effect that happened to coincide with negative-gamma days, and it failed on an added year.

## How it computes GEX, walls and flip (our words)
- Per strike: gamma x OI x 100 x spot squared x 0.01 (dollars of delta per 1% move). Calls added, puts subtracted (dealers assumed short everything customers bought). When OI is zero (same-day 0DTE), intraday volume is used as a stand-in.
- Regime: positive if the sum over strikes is above zero, negative otherwise.
- Call wall: the strike at or above spot with the largest positive GEX. Put wall: the strike at or below spot with the most negative GEX.
- Flip ("zero GEX"): linear interpolation between adjacent strikes where per-strike GEX changes sign, preferring a crossing within 2% of spot. This is a per-strike sign change, not a scenario recompute.
- Position in range = (spot - put wall) / (call wall - put wall).

## Rules (the only fully specified trading rule: v5)
| Item | Rule |
|---|---|
| Ticker | SPX (SPY delayed quotes mentioned for execution) |
| Entry | End of day |
| Condition | Negative gamma regime AND position in range below 0.15 |
| Structure | Buy one call at about 0.70 delta, next-day (1DTE) expiry |
| Target | Midpoint of put wall and call wall (in the signal object) |
| Stop | Put wall x 0.998 |
| Time exit | Next day end of day |
| Settlement | Not stated beyond next-EOD exit |

## Parameters
GEX scale 0.01 per 1%, regime threshold 0, position-in-range cut 0.15 (was 0.30), call delta 0.70, 1DTE, stop at 0.2% below the put wall.

## What our data can test
- NO historical OI, so neither the regime nor the walls can be rebuilt historically. No.
- The pin test and the regime split can be run forward on live Robinhood chains (see INDEX.md, Gamma).

## Fit to a $60 max loss
- A 0.70-delta SPY call costs hundreds of dollars. Does not fit.
- A $1-wide call debit spread at $0.59 or less fits, but the author found a debit spread ate about 95% of the edge.
- Verdict: the stated structure cannot fit $60.

## Variants worth testing (chosen before any result; forward only)
1. Forward pin check on SPY: at 14:30 ET, log the 0DTE call wall, put wall and spot; at 15:55 compare which was closer. Reason: it is the author's decisive test, cheap to repeat on SPY with our own chain pulls.
2. Forward regime split: log net GEX sign at the morning run and the rest-of-day absolute move. Reason: the only gamma effect that survived here is a small volatility effect, not a direction or pin effect, so volatility is the claim worth checking.

## Red flags
- Author's own verdict: falsified. The 0.15 threshold was chosen after seeing OOS data.
- Volume used as OI for 0DTE contracts is a different quantity.
- Reviews were done by another LLM ("GPT Pro"), not independent people.
