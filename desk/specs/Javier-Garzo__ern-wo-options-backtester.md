# Javier-Garzo/ern-wo-options-backtester

## Source
- Repo: https://github.com/Javier-Garzo/ern-wo-options-backtester (commit a5d5b80, 2026-08-16)
- Read 2026-12-13 by shallow clone (read only, nothing run): docs/research/README.md (results table, by search), docs/research/strategies-theory/ern-put-spread.md, docs/research/strategies-theory/ern-puts-only.md, docs/research/examples/ern/spreads-spxw-50k.json, docs/technical/reference/api.md (ERN stop fields). The WealthyOption rules were summarised in research/github_quant_bots_2026-11-23.md and not re-read.
- License: Apache-2.0 (LICENSE file present).

## Scope
The repo has three strategy families. Only one is defined risk: the ERN put-spread adaptation. WealthyOption and ERN puts-only sell uncovered puts and are not allowed for this account, so they are not specced here.

## Claimed result
- ERN defined-risk put spread on SPXW, 2017-01 to 2026-08, ThetaData 5-minute NBBO: 0.17% a year, max drawdown 1.70%, 188 trades, 98.40% win rate (docs/research/README.md). The author says the 188-trade sample "must not" be over-read and that this is an adaptation, not ERN's strategy.
- The $50,000 and $1,000,000 runs open 1 vs 20 spreads at the same times, so they are one result, not two.
- In/out-of-sample: no split. Parameters are request choices.

## Rules (ERN put spread, as documented)
| Item | Rule |
|---|---|
| Ticker | Any underlying with quotes and the exact width; published runs use SPXW |
| Entry time | 15:30-16:00 ET, at most one entry per day |
| Expiry | Nearest expiry strictly after the trade date (1DTE overnight) |
| Short strike | OTM put with absolute delta at most the maximum (published: 0.01), ranked by closeness to a target premium (0.15 SPX points), target delta (0.0032) and target IV/VIX ratio (2.0); minimum short credit 0.10 and minimum IV/VIX 1.0 apply only when the safety flag is on (off in the published run) |
| Long strike | Same expiry, exactly short strike minus the width (published: 50 SPX points; service default 25) |
| Credit | Short bid minus long ask; minimum net credit 0.10 always enforced |
| Stop | Armed when the short put's closing ask reaches 15x its entry premium; stop-limit 3 ticks above (tick 0.05); both legs close together |
| Profit target | None |
| Time exit | None |
| Settlement | Held to settlement if the stop never fires |
| Costs (published run) | $1.00 commission per contract per leg, no slippage |

## Parameters
target premium 0.15, target delta 0.0032, max delta 0.01, target IV/VIX 2.0, width 50 points, min net credit 0.10, stop multiple 15x, stop offset 3 ticks, entry 15:30-16:00, 1DTE.

## What our data can test
- SPY 1-minute: yes for the 15:30 entry price and the overnight / next-day path.
- VIX daily: yes for the IV/VIX ranking input (prior close).
- Option prices: modeled. A 0.003-0.01 delta SPY put is worth about a cent or less [Likely]; our model's accuracy that far out is unmeasured.
- Overall: partly.

## Fit to a $60 max loss
- Translated to SPY (divide SPX by 10): width 5 points becomes $5, target premium $0.015, minimum net credit $0.01. Max loss about $499. Does not fit.
- $0.50 or $1 wide would fit the cap structurally, but at delta 0.01 or less both legs are near zero, so the net credit rounds to $0.00-$0.01, below the $0.08 of entry fees.
- Verdict: fits the cap only in a form that pays nothing. Not viable for this account.

## Variants worth testing (chosen before any result)
1. None proposed for backtesting. Reason: the only defined-risk rule needs credits that do not exist on SPY at $1 width, and the source's own SPXW result is 0.17% a year.

## Red flags
- 98.4% win rate with 0.17% a year: the losses nearly cancel the wins; the tail is the strategy.
- Paid data (ThetaData); not reproducible here.
- A 15x stop on a near-zero premium is a loose stop; with a $5 SPY width the stop rarely binds before the long leg does.
