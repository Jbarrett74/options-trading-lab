# Gamma forward tests (fixed 2026-12-13, before any forward data)

Gamma cannot be backtested here: there is no historical open interest (PREREG.md, specs/INDEX.md "Gamma"). These four tests run forward on live Robinhood chains. The sample sizes and decision rules below are fixed now. Changes go under "Amendments" with a reason and date, never after looking at the log.

The user's setting stands: gamma checks stay in every live decision. A failed test changes what the check is allowed to do (vote, target, block). It does not stop it being computed and logged. Any change to the paper or real rules is a recommendation to the user, who decides.

## The log: desk/lab/gamma/log.csv

One file, appended only, one row per event. Blank where a field does not apply. Header (also in the file and in `gamma_check.LOG_HEADER`):

```
date,time_et,ticker,event,spot,ref_spot,net_gex,net_gex_short_all,regime,gate_vote,flip_cumsum,flip_per_strike,flip_scenario,regime_cumsum,regime_per_strike,regime_scenario,call_wall,put_wall,expiries,n_contracts,move_abs_pct,range_pct,pin_wall,err_wall,err_flat,wall_closer,candidate_id,strategy,candidate_dir,gamma_agrees,pnl,snapshot,notes
```

| event | Written by | When | Fields |
|---|---|---|---|
| map_am | `gamma_check.py --log ... --event map_am` | daily research run (about 10:07 ET), SPY, QQQ, IWM | spot, GEX, regime, gate_vote, three flips, three regimes, walls, expiries, n_contracts, snapshot |
| close_am | the run, by hand | after 16:00 ET, or backfilled by the next morning's run | ref_spot = that day's map_am spot; spot = official close; move_abs_pct = 100 x abs(close - ref_spot) / ref_spot; range_pct = 100 x (high - low from the map_am time to 16:00) / ref_spot, from Robinhood 5-minute bars |
| pin_1430 | `gamma_check.py --log ... --event pin_1430` | 14:30 ET, SPY, 0DTE expiry only, strikes spot +/-1% | spot, call_wall, put_wall, snapshot |
| pin_1555 | the run, by hand | 15:55 ET, SPY | spot = 15:55 price; ref_spot = 14:30 spot; pin_wall = the 14:30 wall nearer to ref_spot (the only one if one is missing; row marked "no wall" and excluded if both are missing); err_wall = abs(spot - pin_wall); err_flat = abs(spot - ref_spot); wall_closer = 1 if err_wall < err_flat else 0 |
| candidate | the run, at each paper entry | when a paper trade opens | candidate_id (date + structure, the same text as in paper_trading/log.csv), strategy, candidate_dir (bull/bear), gate_vote from that day's SPY map_am, gamma_agrees = 1 if gate_vote matches the direction, 0 if opposite, "abstain" if the vote is abstain |
| candidate_closed | the run | when that paper trade closes | candidate_id, strategy, pnl per trade at conservative fills with fees (copied from paper_trading/log.csv) |

Only rows from real runs count. The 2026-12-13 dry run on the 12/11 close is not logged (a weekend reading of Friday's close, not a morning map).

gate_vote mapping (fixed; this is the mapping the lab already used on 12/10): regime negative = bearish, positive = bullish, near_flip = abstain. It is a hypothesis under test, not a known edge.

## Test 1: regime and realized move (SPY)

- Question: is the median absolute move from the morning run to the close larger on negative-GEX days than on positive-GEX days? This is the one gamma effect that survived in YichengYang's work: a small volatility effect, not direction.
- Data: map_am and close_am rows for SPY, primary `regime`. near_flip days are counted but left out of the comparison.
- Sample: 100 sessions with both rows, with at least 30 positive and 30 negative. If either group has fewer than 30 at 100 sessions, continue to 150 sessions, then decide with what exists and label the result underpowered. No interim decisions.
- Decision rule:
  - Effect confirmed if a one-sided Mann-Whitney test gives p < 0.05 and median move (negative) / median move (positive) >= 1.25. Same test reported on range_pct as a secondary result. The regime may then be used as a volatility label in new strategy rules, each pre-registered on its own.
  - Otherwise there is no effect. Recommend to the user that the regime stop counting as a vote in the paper check (a) ("two of gamma, trend and overseas agree"). It stays computed and logged.
- QQQ and IWM rows are logged and reported, but the decision uses SPY only.

## Test 2: wall pin (SPY, 0DTE)

- Question: is the 15:55 price closer to the nearer 14:30 0DTE wall than to the 14:30 spot? This is YichengYang's decisive test. On SPX the walls were 15% to 44% worse than "no change", over 952 days.
- Data: pin_1430 and pin_1555 rows.
- Needs two extra runs per day (14:30 and 15:55 ET). No scheduled task does this today. Adding one is a change to scheduled tasks and needs the user's yes. Until then the test collects only on days when a session happens to be running at those times.
- Sample: 100 sessions with both rows and a wall.
- Decision rule: walls count as pin levels only if mean(err_wall) < mean(err_flat), with a one-sided paired Wilcoxon p < 0.05, and wall_closer = 1 on at least 55% of sessions. Otherwise walls are for display only: never a target, stop or entry level in any rule.

## Test 3: paper results split by gamma agreement

- Question: do paper trades where the gamma vote agreed with the trade direction do better than trades where it disagreed? This is the only test of the gamma check as a trading gate.
- Data: candidate and candidate_closed rows joined on candidate_id. pnl is at conservative fills with fees.
- First look: at 20 closed paper trades per strategy (PREREG step 7). Descriptive only, no decision.
- Sample for the decision: 100 closed paper trades pooled across strategies, with at least 30 agree and 30 disagree (playbook 4.6). Trades opened on the same day in the same direction count as one bet: their pnl is averaged into one observation. Abstain trades are reported separately and not used.
- Decision rule: the gate has value only if mean pnl (agree) minus mean pnl (disagree) > 0 with a one-sided Welch t >= 2.0. Then recommend keeping agreement as a required check. Otherwise the gate has no measured value. It stays logged in every decision (the user's setting), but it does not approve or block trades on its own.

## Test 4: flip definition comparison (bookkeeping)

- Question: how often do the three flip definitions (cumsum from jay-nilesh-patel, per_strike from YichengYang, scenario from this lab) disagree on the regime, and by how much do the levels differ?
- Data: map_am rows (all three are logged on every map).
- Sample: 100 SPY maps.
- Report: share of maps where the three regime labels are not all equal; median pairwise abs(flip_a - flip_b) where both exist; share of maps with no flip under each definition.
- Decision rule: scenario stays the primary definition. It is replaced only if, at the Test 1 decision, another definition's regime split gives a median-move ratio at least 0.10 higher than scenario's, with its own Mann-Whitney p < 0.05/3 (Bonferroni over three definitions). The switch is then recorded as an amendment and applies from that date on.
- Known issue from the dry run: per_strike called 706.82 (0.2% above spot, "near_flip") on a book where 29 of 35 strikes were net negative and the scenario total had no zero within +/-5%. On a near one-sided book, that definition picks up noise between neighbouring strikes. It needs a uniform strike grid, which the daily scope in PULL.md gives.

## Amendments

(none)

## Amendments
- 2026-12-15, scope cut at the user's request (usage): from 2026-12-16 the daily run maps SPY only. QQQ and IWM map_am rows stop. No decision rule changes: Tests 1, 2 and 4 already decide on SPY only, and Test 3 uses the SPY gate_vote.
