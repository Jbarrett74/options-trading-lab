# Research batch 2026-12-22 (P1-P10), design period 2010-06 to 2017

Spec: desk/specs/batch_2026-12-22.md (P1-P9 committed in 888f540 before any run, P10 added in bf57f9d after its number was seen in a baseline). Scripts and output: desk/lab/strategies/batch1222/.

All ten ideas fail at the design stage, so validation and holdout were not looked at. [Certain]

These are the first tests here that use other markets: credit (HYG), Treasuries (TLT), utilities (XLU), the dollar (UUP), oil (USO), emerging markets (EEM) and six overseas funds. The most useful result is P1. It is the desk's own daily filter with the gamma part left out: SPY above both averages with at least 4 of 6 overseas funds up means a call spread, and the reverse means a put spread. Over 604 trades it lost $9.82 each (441 call spreads -$9.01, 163 put spreads -$12.00), against -$8.34 for the same spreads on every day (t -0.68). At the model's mid price it lost $0.88, so it had no edge even before the bid/ask. Agreement between trend and overseas is not a reason to trade. [Likely] The gamma part has no history and is still only a forward test.

| Idea | n | Mean | t (overlap-adjusted) | x1.5 costs | At mid | Same trade every day | Opposite trade |
|---|---|---|---|---|---|---|---|
| P1 desk filter without gamma, H5 | 604 | -$9.82 | -3.58 | -$13.85 | -$0.88 | -$8.34 | -$11.16 |
| P2 credit warning, bear put H10 | 112 | -$12.19 | -1.88 | -$17.09 | -$1.43 | -$14.03 | -$15.28 |
| P3 rate shock, bear put H10 | 178 | -$16.76 | -3.17 | -$22.39 | -$4.58 | -$14.03 | -$10.54 |
| P4 utilities leading, bear put H10 | 238 | -$26.68 | -5.31 | -$33.97 | -$11.09 | -$14.03 | +$5.08 |
| P5 dollar surge, bear put H10 | 176 | -$14.57 | -2.67 | -$20.95 | -$0.85 | -$14.03 | -$9.17 |
| P6 oil spike, bear put H10 | 139 | -$14.09 | -2.22 | -$20.08 | -$1.23 | -$14.03 | -$5.67 |
| P7 emerging markets leading, bull call H10 | 321 | +$1.93 | 0.40 | -$2.66 | +$11.89 | -$6.89 | -$21.71 |
| P8 stocks and bonds down together, bear put H5 | 70 | -$4.33 | -0.68 | -$8.91 | +$5.56 | -$11.18 | -$11.71 |
| P9 Friday half-hour momentum, 15:30 to close | 209 | +$1.80 | 0.62 | +$1.15 | +$4.08 | -$1.10 | -$4.92 |
| P10 Friday late buying, 15:30 to close | 384 | +$5.57 | 2.58 | +$4.93 | +$7.91 | -$1.10 | -$7.77 |

- P7 is the only idea that beat both comparisons by the required margin (t 2.98 and 4.85 as pre-registered). Those two t-stats ignore overlap, though. Adjusted for 3.15 trades per expiry they are 1.68 and 2.73. The bid/ask takes the whole gain, and it loses at x1.5 costs.
- P10 came out of P9's baseline. SPY itself rose only 0.016% on average from 15:30 to the close on those Fridays (t 1.6), or 0.011% on the 1-minute prices (t 1.06). A move that small does not explain +$5.57, so most of it probably comes from how the engine prices the last half hour. [Likely] It misses the t 3.0 bar anyway.
- P4 went the wrong way: SPY tended to rise after utilities led. The opposite trade made +$5.08 (n 211) with an overlap-adjusted t of 0.86, which is not worth a validation look.

Caveats: option prices are modeled, and the last half hour before expiry (P9, P10) was never calibrated. The fund prices leave out dividends, so HYG and TLT signals fire slightly too easily. Bearish ideas had to fight a strong market in 2010-2017. The real-price check of 12/18 found the engine about $4 too harsh on call spreads and $3.6 too kind on put spreads. Adding $4 would put P7 near +$6 at normal costs and +$1 at x1.5, still far under the t bar, and would leave P1 negative. About 360 variants have been tried in this lab, so a t of 2 to 3 is expected by chance.

Data note: the vendor's "all" adjustment subtracts dividends as fixed dollars and cannot be used for returns, and its split-adjusted EWJ and EWU still contain the 2016 reverse splits. Both problems were found and handled before the spec was written (desk/lab/data/cross_asset/README.md).
