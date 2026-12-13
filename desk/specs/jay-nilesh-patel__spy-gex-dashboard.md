# jay-nilesh-patel/spy-gex-dashboard

## Source
- Repo: https://github.com/jay-nilesh-patel/spy-gex-dashboard (commit 7e28c6f, 2026-02-06)
- Read 2026-12-13 by shallow clone (read only, nothing run): README.md, spy_gex.py (the only code file, 399 lines).
- License: MIT (LICENSE file present).

## Claimed result
- None. It is a visualisation tool with no backtest and no trading rule. "not found".

## How it computes gamma exposure (our words)
- Data: yfinance snapshot. Spot = last close from yfinance. Expiries = today's expiry if one exists, plus the next one after it (0DTE + nearest).
- Per contract: Black-Scholes gamma using the contract's yfinance implied vol (missing IVs filled with the chain median, else 20%), r = 2%, time to expiry in years with a floor of one day.
- Raw exposure per contract = gamma x open interest x 100 x spot squared. Note: no 0.01 factor, so units are "scaled", not dollars per 1% move.
- Sign convention: calls positive, puts negative (assumes dealers are long calls and short puts in hedging terms; the author labels it a "signed proxy" and says yfinance cannot tell who is long or short).
- Net GEX = sum over all contracts. Regime = positive if net > 0, negative if net < 0.
- "Magnet" strikes = the 12 strikes with the largest absolute net exposure.
- Flip: the strike where the cumulative net exposure, summed from the lowest strike up, changes sign ("cum-cross ~ flip area"). This is a different definition from the scenario zero-gamma level this lab uses (spot where total GEX, recomputed at that spot, crosses zero).
- Spot scenario surface: gamma recomputed for spots within +/-3% of current, holding OI and IV fixed.

## Rules
- Trading rule: none. The only interpretation is text: positive net GEX "can dampen volatility and promote mean reversion"; negative "can amplify moves". No entry, exit or threshold is stated.
- DEFAULT (ours), if this were used as a gate: positive net GEX favours selling premium or fading moves; negative favours directional debit spreads in the trend direction. This is a hypothesis, not a source rule.

## Parameters
expiries 0DTE + next, r 0.02, IV fill median or 0.20, T floor 1/365, top-N magnets 12, scenario grid +/-3% with 60 points.

## What our data can test
- NO historical open interest, so no historical GEX. Nothing here can be backtested.
- Forward only: the lab already computes SPY GEX from Robinhood chains (paper_trading/gex/). This repo's method can be run side by side on the same snapshot to compare flip definitions. See INDEX.md, section Gamma.

## Fit to a $60 max loss
- Not applicable: no trade structure.

## Variants worth testing (chosen before any result)
1. Forward log only: record this repo's cumulative-sum flip next to our scenario flip on each daily gamma map, to see how often they disagree on regime or level. Reason: two flip definitions are in use and we have never compared them.

## Red flags
- Sign assumption (calls +, puts -) is a convention, not data; the author says so.
- yfinance OI is the prior day's; same-day 0DTE opens are invisible.
- Missing IVs default to the median, which flattens skew in the tails.
- Exposure units omit the 1% scaling, so values are not comparable to dollar-per-1% figures elsewhere.
