# Does a stock keep going after a strong report? 2026-12-27, written before any result

The user, 2026-12-27: "Use the skills from the git hub repo that I sent you originally too". One of its seven skills, earnings-trade-analyzer (https://github.com/tradermonty/claude-trading-skills), grades a stock after its report from A to D. Its page says A grades "historically show the strongest post-earnings drift" and gives no numbers. This is also line 2 of the queue in desk/notes/idea_backlog.md.

Decision: reports start in mid January. If a rule below passes every stage, the daily idea picks stocks with it. If the grade fails, it is not used to pick a trade or to argue for one. If all fail, line 2 of the queue is closed for these years and only new reports count.

## What had been seen when this was written
- Counts only: 7,646 reports, 6,516 with a grade. A 2, B 151, C 958, D 5,405. An A cannot be tested, so the grade is tested as "B or better" and "C or better".
- The same price file was used on 12/27 for stock_pick (12 rules) and report_runup (6 rules). Close relatives there: S6, a gap up of 4% that held for any reason, call, t -0.7, and S7, the same down, put, t 2.3. New here: only jumps on report days, and the outside grade.
- The later prices were used on 12/25 for one_day_jump.

## Data
- Prices: public daily file of 505 members of the S&P 500 as of early 2018, 2013-02-08 to 2018-02-07. Emptied as wrong: LNT close 2016-05-19, CHD open 2014-05-19, all of NWL and MRO on 2017-09-14. Sessions are the dates in the file.
- Reports: desk/lab/strategies/report_runup/filings.csv.gz, the time each results filing (8-K, item 2.02) was accepted, in UTC.
- T0 is the first session that closes after that time: in New York time the same day if it is a session and the time is before 16:00, else the next session. A filing whose T0 is less than 15 sessions after the last kept T0 of the same stock is dropped.
- r is close over previous close minus 1. v is the standard deviation of the last 60 values of r, that session included, and needs all 60.
- Move = (r on T0 minus the average r of all stocks that day) divided by v of the session before T0. Needs at least 61 sessions before T0.
- Grade: the skill's own code (version 9d63d60 of 2026-12-27, copied to skills/earnings-trade-analyzer), fed with the 250 daily bars up to and including T0, with T0 entered as a report before the open. So the gap is the open of T0 over the close before it. No grade without 250 sessions in the file, or with a missing close in the last 200, a missing volume in the last 60 or no open on T0.
- Late-looking: on the session before T0 the volume was at least twice the median of the 20 sessions before it, and r at least 2 v (of the session before that) in either direction. The news was then probably out a day earlier.

These are the companies that were in the index at the end, so winners are over-represented. That favors the call rules, and a fail is a clear fail.

## Measure
Buy at the open of the session after T0 (the 10:07am run cannot buy earlier), sell at the close h sessions after T0. The stock's return minus the average return of all other stocks with both prices (at least 50), divided by v of the session before T0. For puts the sign is turned. Each report counts once, t is clustered by the calendar month of T0. The hurdle of 0.25 is the one of report_runup, worth about $4 to $5 on a $55 option.

| | Which reports | Side | h |
|---|---|---|---|
| A1 | grade C or better (score 55 and up), gap up | call | 10 |
| A2 | grade B or better (70 and up), gap up | call | 10 |
| A3 | grade B or better, gap up | call | 15 |
| A4 | move of +2 or more | call | 10 |
| A5 | move of +2 or more | call | 15 |
| A6 | move of -2 or less | put | 10 |
| A7 | move of -2 or less | put | 15 |

Reason: prices react too slowly to a surprise and keep drifting the same way (Bernard and Thomas, from memory, not looked up).

Power: one result varies by about 3. With 125 reports A2 and A3 can only confirm an effect of about 0.9 or more. A4 to A7 with about 1,800 can confirm 0.2.

## Order and pass bar
1. Design, 2013 to 2018: at least 100 reports, average at least 0.25, t at least 3.0, above zero in both halves (split at the median report), and t at least 2.0 without the late-looking ones.
2. Only for a rule that passes: the 127 busy stocks with report times, 2018-03 to 2026-12. Average at least 0.25, t at least 2.0, above zero in 2018 to 2022 and in 2023 to 2026.
3. Then real option prices, and 20 paper trades.
Every rule is also rebuilt from this text by a second agent who does not see the numbers.

## Checks
- Cut: grades, moves and late marks computed from a file that ends on 2014-12-31, 2015-12-31 or 2016-12-30 must equal those from the full file for every report up to that day.
- A cheating version that picks the reports with the best following result must be far above the bar.
- For information, no effect on the verdict: the same windows 30 sessions later, buying at the close of T0, the average by grade, and the rank correlation of the score with the result among gaps up.

## Considered and not run
- Grade A alone: two cases.
- A put after a low grade: the skill calls D "avoid" and not "sell".
- Different weights or cut-offs for the score. That is fitting, and it would need new years.
