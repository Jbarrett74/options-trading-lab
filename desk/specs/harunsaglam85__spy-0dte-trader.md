# harunsaglam85/spy-0dte-trader

## Source
- Repo: https://github.com/harunsaglam85/spy-0dte-trader (commit 09ee9a6, 2026-09-25)
- Read 2026-12-13 by shallow clone (read only, nothing run): README.md, docs/backtests.md, hermes_system/execution_engine.py (strategy table, global filters, strike builder, term-structure gate), header of backtest_real_data.py.
- License: the README shows an MIT badge and says "see LICENSE", but there is no LICENSE file in the repo. Treated as no license. No code copied.

## The 3 most clearly specified strategies
Chosen because their full parameter sets are in one place (the engine's strategy table) and match the README's "confirmed" list: R3D (Mon/Wed/Fri put spread), R10 (Tuesday put spread above MA50 and VWAP), R8 (Friday 1pm put spread above VWAP). R3A and R3B are R3D restricted to Monday or Wednesday. R3E (Wednesday iron condor) is also confirmed but its VIX band (13-18) conflicts with the stated global floor, so it is less clearly specified.

## Claimed result
- README, "5-year backtest", 60/40 walk-forward split, blind 2025 holdout, bootstrap:
  - R3D: OOS win rate 79.5%, blind 83.0%, Sharpe 12.4.
  - R10: OOS 84.8%, blind 86.2%, Sharpe 13.1.
  - R8: OOS 80.4%, blind 82.1%, Sharpe 10.8.
  - Combined confirmed portfolio OOS: N=662, win rate 83.5%, +$7,712, Sharpe 14.59. Blind 2025: N=410, 85.9%, +$4,949.
- VIX term structure table over 1,357 days: VIX3M/VIX >= 1.05 win rate 84.2%; < 1.00 win rate 41.6%.
- Paper trading (June 2026): +$1,947 "clean" over 7 days.
- In/out-of-sample: claimed (60/40 split plus blind 2025). Not reproducible here.

## Rules
Shared by all three (engine table plus global settings):
| Item | Rule |
|---|---|
| Ticker | SPY |
| Structure | Put credit spread |
| Expiry | Same day (0DTE) |
| Short strike | Put whose chain delta is nearest 0.20. Fallback when the chain has no Greeks: strike nearest spot x (1 - 0.20 x 0.025), i.e. about 0.5% below spot |
| Width | $2 (long put exactly $2 lower) |
| Credit | Short bid minus long ask; minimum max($0.08, 0.009 x VIX) (a later live fix; README still says $0.20) |
| VIX band | 15-22 for R3D and R8; 13-21 for R10, raised to 15 by the global floor |
| Global VIX floor | Code: 15. README: 18. Comments mention 17. Inconsistent. |
| Term structure gate | Trade only if VIX3M / VIX >= 1.05 (checked hourly, live values); otherwise no trades that day |
| Advisory block | Block a put spread only if daily RSI(14) > 75 AND SPY is more than 1.5% above VWAP |
| Profit target | Close when the debit to close falls to 50% of the credit |
| Stop | Close when the debit to close reaches 2x the credit (R8: 1.8x) |
| Time exit | Force close 15:45 ET (R8: 15:30) |
| Settlement | Not held to settlement |
| Events | FOMC skip removed from R3D (docs/backtests.md, "trade through FOMC") |

Per strategy:
| | R3D | R10 | R8 |
|---|---|---|---|
| Days | Mon, Wed, Fri | Tue | Fri |
| Entry window | 10:15-11:00 ET | 10:30-11:30 ET | 13:00-13:30 ET |
| Extra filter | none | SPY above its 50-day average and above VWAP | SPY above VWAP |
| Stop | 2x | 2x | 1.8x |
| Force exit | 15:45 | 15:45 | 15:30 |

## Parameters
delta_target 0.20, width $2, profit_target 50%, stop 2.0x (R8 1.8x), VIX band 15-22 (R10 13-21), global floor 15 (code), contango threshold 1.05, min credit max(0.08, 0.009 x VIX), RSI 14 / 75, VWAP extension 1.5%, entry windows and days as above.

## What our data can test
- SPY 1-minute: yes for entry windows, VWAP (needs volume; the 1-minute file has a volume column per the prsdro README), the intraday path and the exits.
- MA50 and RSI(14) from daily closes: yes.
- VIX band: yes (daily close; the source uses live VIX, so use the prior close as a DEFAULT (ours) to avoid look-ahead).
- VIX3M / VIX gate: NO. VIX3M is not in our data. Without it the gate cannot be applied. Adding Cboe's public VIX3M daily history would fix this.
- 0.20-delta 0DTE strike and credit: modeled only.
- SPY same-day expiries did not exist on every weekday before late 2022 [Likely, not verified here].
- Overall: partly (everything except the contango gate; option prices modeled).

## Fit to a $60 max loss
- $2 wide: max loss = (2 - credit) x 100 + $0.16. Fits only if the credit is at least $1.41. The repo's own engine comment puts the real credit on this $2 spread at $0.05-$0.13 at VIX about 16.5, and the README says $0.40+ is "unreachable". Does not fit (max loss about $187-$195 at those credits).
- $1 wide: fits only if the credit is at least $0.41. Not plausible at 0.20 delta [Likely].
- Verdict: cannot fit $60 at 0.20 delta. Only a near-the-money short strike can, which changes the strategy.

## Variants worth testing (chosen before any result)
1. R3D as stated except the contango gate (not testable), $2 wide: measures how much of the claimed win rate survives a 26-year sample and modeled bid/ask.
2. R3D with the contango gate once VIX3M history is added: the README's "single most important filter" is the claim most worth checking.
3. R10 as stated (MA50 + VWAP filter, Tuesday): the most filtered of the three; tests whether the filters add anything over R3D on the same days.
4. R8 as stated (Friday 1pm, above VWAP): the only afternoon entry; different theta/gamma profile from the morning ones.
All four are research only: none fits $60.

## Red flags
- Sharpe 10-42 and 98-100% win rates are not credible for real fills.
- backtest_real_data.py says 0DTE intraday prices come from Black-Scholes with an IV calibrated from end-of-day data, because EOD quotes are "not appropriate" intraday. So the "real bid/ask" claim does not hold for the 0DTE entries and exits.
- Config drift: README floor 18, code floor 15, comments 17; README minimum credit $0.20, code max($0.08, 0.009 x VIX). The backtested rule and the live rule differ.
- Many strategies and hypotheses were tried by an AI research loop (21 active, E1-E10, H-series); multiple testing is large and not corrected.
- The blind-2025 test found the VIX-18 floor dropped the win rate (82.4% to 64.5%), yet a floor was kept.
