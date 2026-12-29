# F5 at real option prices, 2018 to 2026: closed (2026-12-29)

**Answer: no edge. Real prices give +$6.65 on a $55 option with a t of 0.45, and the bar was 3.0. That small gain is one broken price. Without it the average is -$6.63.** [Certain about the numbers]

Plan: desk/specs/f5_real_2026-12-29.md, pushed in 76df498 before any option price was pulled. Code: desk/lab/strategies/f5_real/.

Buy a SPY call at the close after the signal, sell at +50% checked at each close, else after five sessions.

| | Trades | Won | Average | t |
|---|---|---|---|---|
| F5 | 44 | 41% | +6.65 | 0.45 |
| Ordinary days, same code | 93 | 40% | -0.10 | -0.02 |
| F5, 2018 to 2021 | 12 | 42% | +41.68 | 0.82 |
| F5, 2022 to 2026 | 32 | 41% | -6.48 | -0.83 |
| F5, costs x1.5 | 44 | 41% | +5.20 | 0.36 |
| F5, resting sell order with checked highs | 44 | 57% | -2.49 | -0.46 |

Against ordinary days the t is 0.42 and the bar was 2.0. Three gates fail: the t, ordinary days, and the later half.

## The broken price
The trade of 2018-02-02 shows +$578. On 2018-02-05 SPY fell from 275.45 to 263.93, and Robinhood's daily close of the 287 call went from 0.20 up to 2.42, then to 0.52 the next day. A call that far above the price does not gain twelvefold in a 4% fall, so this is a bad quote. Looked at after the result, so it changes nothing in the verdict: without it 43 trades, -6.63, t -0.95, and the first half -7.07.

## Controls
- Signals are the same with the data cut in June 2019, June 2022 and December 2024.
- Knowing that SPY ends higher wins 68% and +22.46, t 2.41, so the code can find an edge.
- With SPY's own moves taken out F5 looks better, t 1.93, and 2.21 without the broken trade. That was not the test, and nobody can trade it with one call.

## Weak points
- 17 of 61 trades fell out: 12 because the option cost under 0.4 or over 2.5 times the target, and 5 because the strike was not trading yet on the buy day. My price model chose those strikes badly, mostly in late 2021 and in 2022.
- So this is a small sample. It is enough to say that the 79% winners of the model years did not come back, and not enough to rule out a small effect.
- No blind re-run, because nothing passed. One helper only fetched prices.

## What changes
- F5 is closed. Do not rerun it.
- Two notes on real prices in desk/notes/data_quality.md.
