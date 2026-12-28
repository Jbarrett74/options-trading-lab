# Does a stock keep going after a strong report? (2026-12-27)

The user, 2026-12-27: "Use the skills from the git hub repo that I sent you originally too". Its skill earnings-trade-analyzer grades a stock after a report from A to D and says A grades "historically show the strongest post-earnings drift", without numbers.

**Answer: no. All seven rules fail. The grade does not tell good reports from bad ones, so it is not used to pick a trade or to argue for one.** [Certain about the test, Likely about the future]

Plan: desk/specs/after_report_2026-12-27.md, committed in 49e7832 before any result. Code: desk/lab/strategies/after_report/after_report.py, with the skill's own scoring code. 7,646 reports, 6,516 of them with a grade, 414 stocks, May 2013 to February 2018. Bought at the open after the report day, sold at the close 10 or 15 sessions after it, against the average stock in the same days. Unit: normal daily moves of that stock. Needed: 0.25 with t 3.0 and at least 100 reports.

| | Which reports | Side | Sessions | Reports | Excess | t | Without the late-looking ones |
|---|---|---|---|---|---|---|---|
| A1 | grade C or better, gap up | call | 10 | 721 | +0.035 | 0.3 | +0.013 |
| A2 | grade B or better, gap up | call | 10 | 114 | +0.340 | 1.3 | +0.287 |
| A3 | grade B or better, gap up | call | 15 | 110 | +0.535 | 1.7 | +0.541 |
| A4 | jumped 2 normal days or more | call | 10 | 1,866 | +0.201 | 2.5 | +0.182 |
| A5 | jumped 2 normal days or more | call | 15 | 1,853 | +0.253 | 2.6 | +0.227 |
| A6 | dropped 2 normal days or more | put | 10 | 1,721 | -0.036 | -0.4 | -0.049 |
| A7 | dropped 2 normal days or more | put | 15 | 1,709 | -0.037 | -0.4 | -0.053 |

- Score and result among gaps up: rank correlation 0.00 at 10 sessions, 0.02 at 15. By grade at 10 sessions: B +0.28 (112), C -0.02 (607), D +0.10 (2,551). Only two reports in five years got an A.
- A4 and A5 point the way the textbooks say, and came closest. It is +0.3% on the stock, ahead 54% of the time, about $4 to $5 on a $55 option, which is about what the bid and ask cost. The file holds companies that were in the index at the end, which helps calls.
- Drops did not keep dropping. No put after a bad report.

Checks: grades, moves and late marks were the same when the data was cut at the end of 2014, 2015 and 2016. A cheating version reached +2.2, t 30. A second agent rebuilt it from the plan alone: same reports, same verdicts, every average within 0.002 (it counts one more report in A1, a gap that rounds to zero here).

Next: A5 as it is on the reports of January and February 2027, together with queue line 2. The years 2018 to 2026 were not opened and stay closed for these rules.
