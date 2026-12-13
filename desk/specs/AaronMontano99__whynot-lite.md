# AaronMontano99/whynot-lite

## Source
- Repo: https://github.com/AaronMontano99/whynot-lite (commit eb4e817, 2026-11-01)
- Read 2026-12-13 by shallow clone (read only, nothing run): README.md, whynot/regime.py, whynot/switching.py, docs/GUIDELINES.md (settings tables), docs/FINAL_CHECK.md.
- License: none ("No license is attached yet ... Please ask before reusing it"). No code copied.

## Claimed result
- Negative. "No strategy has passed the acceptance gates." The author's gates: Sharpe > 1.5, drawdown < 15%, hit rate > 55%, t > 2.0, and beating buy-and-hold and the best static strategy after costs.
- Development period 2006-2019, signals on the fund shares: SPY mean-reversion agent +54.5% (Sharpe 0.47), QQQ momentum +46.7% (0.41), IWM volatility agent -23.5%.
- "The regime model lowered returns compared with the same rules without it."
- The only year with real option prices (2024): +0.9% on $100,000 over 55 trades, negative if assumed costs double.
- In/out-of-sample: development only; validation never opened for rejected challengers; the locked holdout has been looked at zero times.

## The HMM regime model (our words)
- Input: daily candles of the fund (the code's docstring says SPY; FINAL_CHECK reports refits for QQQ and IWM separately, so it is fitted per fund [Likely]).
- Five features per day, each using that day and earlier only:
  1. log return into the day;
  2. log of the standard deviation of the last 20 daily log returns;
  3. log of high / low (the day's range);
  4. log of volume over its 20-day average;
  5. close divided by its 50-day average, minus 1.
- Features are z-scored with an expanding window (mean and spread up to that day only); the first 60 rows are dropped as burn-in.
- Model: Gaussian HMM with full covariance, 8 restarts from fixed seeds.
- Number of states: 2 to 5, chosen by BIC and by out-of-sample log-likelihood on the last 20% of the fit window; the simpler model wins when both scores are within 1%. FINAL_CHECK says the number of states was fixed from 2005 and never reconsidered; the chosen number is "not found" in the files read.
- State labels are assigned by volatility, calmest first. Label ladders: 2 states CALM_UP, STRESS; 3 states CALM_UP, CHOP, STRESS; 4 states add CRASH; 5 states CALM_UP, CALM, CHOP, STRESS, CRASH.
- Probabilities are forward-filtered only (no smoothing, no Viterbi), so no look-ahead.
- Refit every 30 days on an expanding window, warm-started from the old model; states matched to old ones; entries freeze if a state mean moves over 0.5 standard deviations or a transition probability moves over 0.15.

## Rules (switching and sizing, stated)
| Rule | Value |
|---|---|
| Takeover | A new state needs filtered probability > 0.70 |
| Confirmation | Held for 3 consecutive daily candles |
| Cooldown | 3 candles after any switch |
| Early cut | Half size if next-day probability of STRESS or CRASH > 0.25 |
| Uncertain | Size zero if the top two states are within 0.15 |
| Size by state | CALM_UP, CALM, CHOP 1.0; STRESS 0.5; CRASH 0 |
| Error or stale data | Flat |
| Decision timing | Uses candles dated strictly before the trading day |

There is no option rule in the model itself: it is a size multiplier for the agents' long calls and puts. Ticker / expiry / strikes / exits for the agents are not specified in the files read ("not stated").

## Parameters
features 5 (above), lookback 20, trend 50, burn-in 60, states 2-5, restarts 8, seed 7, refit 30 days, takeover 0.70, confirm 3, cooldown 3, early cut 0.25 to 0.5x, uncertain gap 0.15, drift tolerances 0.5 sd / 0.15.

## What our data can test
- SPY, QQQ, IWM daily: yes, if the daily files carry volume (feature 4). If not, SPY daily volume can be built from the 1-minute file. QQQ/IWM volume: check data/ before running ("not found" in this review).
- As a gate on another strategy (for example prsdro__spy.md S1/S2), fully testable without option data.
- Overall: yes, as a filter.

## Fit to a $60 max loss
- Not applicable: it is a sizing filter, not a structure. With whole contracts and one-lot trades its only real effect is on/off (size 0 vs 1), since 0.5 rounds to a whole contract or to zero.

## Variants worth testing (chosen before any result)
1. As a binary gate (trade only when the active state is not STRESS or CRASH and not "uncertain") on the first strategy that passes design-period screening here: the only use that fits one-lot sizing.
2. Volatility-only version (feature 2 alone, 2 states): the author says the model "reads volatility, not direction"; this checks whether the other four features add anything.

## Red flags
- The author's own result: the regime model lowered returns vs the same rules without it.
- It sees a fast crash from a calm state late (author cites February 2020).
- Model selection, label re-ranking and drift freezes add many hidden choices; small changes can flip a label.
