# Do large stocks rise after insiders buy? (2026-12-28)

The user, 2026-12-28: "yes start the insider buying test tonight".

**Answer: no, not in large stocks from 2013 to 2018. All three rules fail, and all three averages are below zero. Insider buying is not used to pick a trade or to argue for one.** [Certain about the test, Likely about the future]

Plan: desk/specs/insider_buys_2026-12-28.md, committed in 3a18558 before any result. Code and data: desk/lab/strategies/insider_buys/. 2,666 buys by officers and directors in 347 stocks. Bought at the open after the filing day, against the average stock in the same days. Unit: normal daily moves of that stock. Needed: 0.25 with t 3.0.

| | Signal | Sessions | Trades | Excess | In % | t | Ahead | Against look-alikes | t | First half | Second half |
|---|---|---|---|---|---|---|---|---|---|---|---|
| I1 | 2 insiders in 7 days, $100,000 | 10 | 173 | -0.315 | -0.04 | -1.27 | 45% | -0.266 | -1.25 | -0.83 | +0.17 |
| I2 | same | 20 | 163 | -0.711 | -0.63 | -2.08 | 37% | -0.631 | -2.08 | -1.48 | +0.05 |
| I4 | chief executive or finance chief, $100,000 | 20 | 160 | -0.481 | -0.49 | -1.32 | 46% | -0.488 | -1.46 | -0.47 | -0.49 |

Look-alikes are the 10 stocks with the closest past month.

- The bad years were 2014 and 2015. In 2017 I2 made +0.32. That is noise, not a reason to buy puts: nobody planned a put rule, and the second half of I2 is flat.
- Without the 3 best and 3 worst trades the averages stay below zero (-0.30, -0.73, -0.52).
- 2018 and later were not opened.

Checks: signals the same with data cut at the end of 2014, 2015 and 2016. A cheating version reached t 7.3. 3,000 random stock days gave +0.055, t 0.6. A second public copy of the filings has 299 clusters for these stocks, all in ours. A second agent built it from the plan alone: same trade counts, averages -0.319, -0.718 and -0.484, same verdicts.

Limits: with about 160 trades only a large effect could pass. The stock list is the index at the end of the period, which helps calls, and it still failed. The skip of trades with a report inside uses the real report dates. Without that skip I2 is -0.698 and I4 -0.399 (second agent). Studies that find an effect find it mostly in small companies, which this did not test and whose options are thin.

Source of the filings: Arkanum Data (arkanumdata.com), CC BY-NC 4.0, and Bosco Labs (CC0) for the check. The SEC's own site refuses this machine without a contact address.
