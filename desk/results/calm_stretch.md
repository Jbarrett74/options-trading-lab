# After a calm stretch: four versions, all lose (2026-12-28)

**Answer: buying a call and a put after 30 calm sessions loses money on 17 names it was never tried on. One version loses clearly less than the same trade on ordinary days, so the old SPY finding has some support on other names, and it is too small to pay for the options.** [Certain about the numbers, Likely about the future]

Plan: desk/specs/calm_stretch_2026-12-28.md, committed in 817a7ce before any result. Code: desk/lab/strategies/calm_stretch/calm_stretch.py. A second agent rebuilt it from the plan alone and got the same four verdicts (-5.45, -3.31, -9.77 and -5.78).

2011 to 2017, dollars per $55 after costs. "Usual" means every move stayed under the stock's usual implied daily move, "expected" under 1.5 times the move its options implied the evening before. "Extra" is the result against ordinary days of the same stock, before costs.

| | Calm | Sold after | Buys | Average | t | Hard costs | Won | Ordinary days | Extra | t | Beats copies moved in time |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Z1 | usual | 21 sessions | 952 | -5.18 | -1.2 | -5.93 | 39% | -8.04 | +6.18 | 1.6 | 89% |
| Z2 | usual | 10 sessions | 949 | -3.31 | -3.3 | -4.79 | 31% | -5.76 | +3.51 | 4.1 | 96% |
| Z3 | expected | 21 sessions | 3,431 | -9.60 | -4.9 | -10.34 | 33% | -8.26 | +0.69 | 0.4 | 66% |
| Z4 | expected | 10 sessions | 3,430 | -5.72 | -6.9 | -7.17 | 23% | -5.97 | +0.94 | 1.1 | 87% |

- Z2 is a hint by the plan's own words. Without QQQ, IWM and DIA its extra is +4.23. SPY itself, 2011 to 2017, shows none (-0.28). The second agent got +3.63, t 4.2, ahead of 99% of the copies.
- Where the extra comes from: +2.64 from bigger moves after the calm, +0.87 from implied volatility, which rose 3.8% in 10 sessions against 1.0% on ordinary days.
- Why it is not followed up: before costs Z2 is about even (-0.41), and buying and selling two options costs about $2.90 of $55. A call and a put at the stock's price also cost more than $60 once the stock is over $13 at a volatility of 20%, or over $28 at the 9% of a bond fund. 2018 and later were not opened.
- Checks: a rule that knows the coming swings gains, a random fifth of the days shows no extra, and an option sold at once returns its price.
- A fault in the source file made Z2 look worse at first (-14.76 a buy). See amendment 1 of the plan and desk/notes/data_quality.md.
