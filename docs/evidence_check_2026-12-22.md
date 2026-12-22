# Evidence check, 2026-12-22

Done by a separate agent that reran the scripts on a private copy of the repo. The main session confirmed the 1-minute file problem and the corrected averages against the rerun output. The rest is the agent's report.

Runs were done on a private copy of commit 76d9845. I changed nothing in the repo. Main has since moved to 64fa90f, with no change to STATUS.md, desk/ or docs/. All dollar figures are per one-lot trade.

## What can be said for sure
1. No strategy in this repo has passed the full test in desk/PREREG.md.
2. The five registries hold 356 rows, 336 different variants. 218 of those were priced as option trades. None passed every gate.
3. The nearest miss was an IWM call spread bought after a down day (F1/F2). About +$20 a trade on modeled prices, +$5.04 on real ones (32 trades, t 0.40). Not proven either way.
4. The 14 scripts behind all 74 rows of desk/registry.csv were re-run and gave identical output files.
5. The daily filter without gamma (trend plus overseas) shows no edge: -$9.82 a trade over 604 trades, -$0.88 before the bid/ask, no better than trading every day (t -0.68). Modeled prices, 2010 to 2017.
6. On modeled prices, near-the-money $1-wide SPY spreads bought every day from 2010 to 2017 and held 5 sessions come out near zero at the mid (+$1.07 calls, -$1.20 puts) and lose $7 to $11 after the bid/ask.
7. The gamma test has 6 SPY mornings out of the 100 sessions it needs, and none is complete. It supports no claim.
8. iwm_daily.csv has nine false price jumps in 2000 and 2005. With them repaired, the v2designs and H3 IWM tests still fail.
9. findings.md sections 7 to 12 read the wrong price bars. The "no edge" verdicts hold after the fix, but the numbers quoted there and in STATUS.md do not.
10. The IWM 278 call numbers reproduce and show no edge: 60 to 69% modeled wins against a 66% break-even. The "5 of 8 real years" figure is not solid (section 2).
11. The call and the put spread together ended ahead in 8 to 17% of past windows. That reproduces too (modeled prices).

## 1. "About 360 strategy variants tested, none passed"
"None passed" is right. "About 360 strategy variants" is a count of registry rows, not strategies.

| Rows | What they are |
|---|---|
| 218 | Different variants priced as option trades (2 are volatility sensitivity runs of one saty variant) |
| 14 | Candidates that never produced a trade |
| 84 | Signal-only rows, no option trade priced |
| 14 | Baselines, references and cost checks |
| 26 | Later-period or extra-gate rows of a variant already counted |
| 356 | Total (desk/registry.csv 74, originals 149, regime 73, saty 39, credit0dte 21) |

- Wording that can be defended: "336 variants logged, 218 priced as option trades, none passed every gate."
- 12 rows contain the word "pass", each for one stage only. F1 and F2 passed validation, holdout and the combined random-direction check on modeled prices, then failed on real prices. A third IWM idea passed validation and failed holdout. Three 0DTE filters passed their own validation rule but failed the main bar.
- F1/F2 detail: the average stayed positive on real prices at the fitted cost, was -$9.45 at the harsh cost, and was -$5.61 on the 12 of 32 trades that fit the $60 limit. The sample stopped at 32 of 60 planned.
- Not in the count: the 12/22 spread and single-option screens, the 22 January-window candidates (logged only on the unmerged audit branch), and the November studies. The true number of looks is higher than 356.

## 2. Research claims in STATUS.md
SOLID = file plus a script that reproduced it here. Most option prices are modeled, so SOLID means "the test says this", not "the market would pay this".

| Claim | Mark | Why |
|---|---|---|
| 11 strategy families tested, 0 passed | WRONG as worded | 11 outside lists were reviewed. The 12/13 result files cover 5 of them plus Claude's own ideas, a sixth was tested in November, and three are marked not testable. "0 passed" is right |
| F1/F2 failed on 32 real trades, +$5.04 against +$20.52 | SHAKY | Matches the saved file, script not re-run, 32 trades |
| Engine underprices IWM volatility | Not checked | File exists. Its 2005 row (184% volatility) is the split error |
| v2designs: both designs failed | SOLID | Identical, and IWM rows rechecked on repaired prices |
| batch1216, 1217, 1218: all fail | SOLID | Identical. Two batch1216 ideas never produced a trade |
| Engine not too harsh overall | SOLID for one setup | Identical. Covers only at-the-money SPY spreads 5 sessions out |
| batch1221 (M1 to M9): all fail | SOLID | Identical |
| M8 beat buying every day, t 3.14 | SHAKY | 138 trades sit on 31 expiries. Allowing for that overlap, t is about 1.5 |
| batch1222: all fail, P1 -$9.82 | SOLID | Identical |
| SPY 733/734 history, 12/21 | SHAKY | +$14.50 reproduces. +$3.56 and -$2.23 need SPY at 731.80, which is not recorded (731.57 gives +$3.20 and -$2.74). 26 windows |
| SPY 733/734 history, 12/22 | SHAKY | -$0.26 and -$10.21 reproduce. The scaled -$6.00 does not: -$7.22 at the quoted 13.1% volatility |
| 227 spreads screened, IWM 276/278 the pick | SHAKY | The exit table reproduces. No script or quote file found for the 227 screen. Best of many, modeled prices |
| Single calls: target hit in 5 of the last 8 years | SHAKY | Reproduces, but 8 trades. Only 1 of the 5 wins reached the target at a daily close. The rest rely on intraday prints accepted by a model check |
| 278 call: 60 to 69% modeled wins, break-even 66% | SHAKY | Reproduces. Modeled, overlapping windows |
| Call and put spread together | SHAKY | Reproduces in full. Modeled, and only 26 same-date years |
| 12/11: at the money -$7.79, 1.4% out -$16.28 | WRONG numbers | Corrected -$7.03 and -$15.19. Closer still loses less |
| 12/10: down open -$15.36 over 512 entries | WRONG numbers | Corrected -$12.89 over 312 entries. Still loses |
| 12/9: bullish mirror has no edge, trend-up is the worst row | Holds | Still the worst row after the fix (-$18.51) |
| 12/8: events raise the hit rate, no cell positive | Holds | 27% against 21%, all negative |
| 12/7: that day's put spread has no edge | Holds | Still negative in every row |
| November: long options, debit spreads, credit spreads, 20-ETF scan, sandbox | Not checked | Files and scripts exist, not re-run |
| Bid/ask costs measured 11/12 | SHAKY | One calm morning |

## 3. Bad data

### IWM daily file (confirmed)
Half-scale rows on 2000-06-07 to 06-13, 2005-02-17, 2005-02-24 and 2005-03-30/31, and an unadjusted split on 2005-06-09. Volume is 0 on 1,115 rows.

| Results using those years | Effect |
|---|---|
| v2designs H1, six IWM variants | Re-run on repaired prices. Averages fall by $0.54 to $2.34, all still fail (best is +$0.97, t 0.17, -$2.40 at higher costs) |
| H3 IWM monthly | -$7.00 becomes -$7.61, still fails |
| Originals, all IWM design rows including F1/F2 | Affected, not re-run on repaired prices. The audit note says dropping three affected entries moves the F1/F2 averages by $0.40 or less |
| IWM against SPY volatility table | 2005 row is wrong |
| alt1222 and singles1222 | Use those years but repair them in memory. The repair matches mine exactly |
| batch1216, H2, batch1221 | Start in 2010, not affected |

### SPY 1-minute file (new finding)
The file is stored newest bar first until October 2025. The scripts behind findings.md sections 7 to 12 take the first row they meet as the "10:07am entry" and the last as the "close". Together with the known clock error, the "entry" was really the last evening bar (about 8pm ET) and the "close" was about 1:30pm or 2:30pm ET. Example: 2015-03-02 used 19:59 as the entry and 14:30 as the close. The warnings in PREREG.md and findings.md describe this the wrong way round. desk/lab/engine.py and the 0DTE and saty loaders sort the file, so they are not affected by the order.

| Section | Quoted | Corrected |
|---|---|---|
| 7, bear spread with trend filter, lowest volatility setting | -$2.77 | -$3.30 |
| 8, every Monday | -$16.27 | -$15.55 |
| 8, trend down and similar volatility ("closest to break-even") | -$3.39 | -$10.12 |
| 8, after CPI with trend down | +$3.92 (15 trades) | -$5.31 (13 trades) |
| 9, no event / both events in the window | -$15.96 / -$11.40 | -$15.77 / -$10.11 |
| 10, call spread with trend up | -$21.10 | -$18.51 |
| 10, call spread with trend down, 2018 on | +$2.71 (t 0.46) | +$3.29 (t 0.56) |
| 11, down open with trend down | -$15.36 (512) | -$12.89 (312) |
| 12, trend down, at the money / 1.4% out | -$7.79 / -$16.28 | -$7.03 / -$15.19 |

### Other problems
- backtests/spy_1min/fetch_data.sh and desk/AGENT_BRIEF.md call the 1-minute times UTC. They are Eastern.
- The 1-minute file is not in git, so tests using intraday prices cannot be rebuilt from a fresh clone without downloading it.
- 2011-01-03 is missing from the SPY, QQQ and IWM daily files.
- SPY volume is 0 on 7 days.
- The audit branch's list of bad rows and its clean loader are not on main. When checked, that branch existed only in this container.

## 4. What was re-run

| Script | Result |
|---|---|
| both.py, targets278.py, real8.py, same_date.py, compare.py, wide.py | Match singles1222.md |
| exits.py, realpast.py | Match alt1222.md |
| batch1221.py, batch1222.py, p10_friday_late.py | Identical text output |
| h1.py, h2.py, h3.py, batch1216, batch1217, batch1218, k1, fomc, cpi, event_fade, realretest | Identical output files |
| jan_window_pick.py, xmas_peek.py | Identical |
| jan_window_check.py | Partly, see section 2 |
| Originals option stage (54 variants) | Identical summary file |
| Six 1-minute studies (findings.md sections 7 to 12) | Identical as written, then re-run with the bars fixed |

Output files were compared, not every registry row by hand.

## 5. Gamma forward test
- Logged: 8 morning rows. SPY on 6 sessions (12/15, 16, 17, 18, 21, 22), QQQ and IWM on 12/15 only. SPY read negative twice and positive four times.
- Missing: the closing row for every session. The plan says the next morning's run fills it in.
- Missing: the entry and exit rows for the SPY 690/689 paper spread, which the plan requires.

| Test | Usable now | Needed |
|---|---|---|
| 1, regime and size of the day's move | 0 | 100 sessions |
| 2, price pinned to walls | 0 | 100 sessions, and two extra daily runs nobody has scheduled |
| 3, paper trades with and against gamma | 0 | 100 closed paper trades |
| 4, comparing flip definitions | 6 | 100 maps |

"Negative gamma is bearish, positive is bullish" is the idea being tested, not a finding.

## 6. Not checked
- 0DTE credit, regime and saty scripts.
- Originals: signal stage, limit-at-mid stage, validation, holdout, both extra gates and the real-price reprice.
- Engine calibration and the v2 engine check.
- November studies: single options, debit spreads, credit spreads, 20-ETF scan, VRP study, sandbox.
- study_long_otm.py and spy_baserate.py. They read the 1-minute file the same faulty way, so do not quote them until they are re-run.
- alt1222.md: the 23.0% IWM volatility (the script needs later closes that are not recorded; without them it gives 25.0%) and the 0.84 holiday volatility ratio.
- 733/734 "19 of 26 years, t 1.6". The script does not print it.
- Gamma log values against their saved snapshots.
- Paper and real profit totals.
