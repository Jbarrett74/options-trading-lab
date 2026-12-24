# Research batch 2026-12-24 (U1-U9), design period 2005 to 2017

Decision this was for: does any of nine new signals make one cheap SPY call or put near $55 worth buying (resting sale at +50%, one trade at a time)?

Answer: no. All nine failed at the design stage. Validation (2018 to 2022) and holdout (2023 on) were not opened.

Spec: desk/specs/batch_2026-12-24.md, committed alone in 5b75399 before any result was computed. Code: desk/lab/strategies/batch1224/. signals.py still has the SHA-256 written in the spec. Dollars are per trade on a $55 option, modeled prices.

| Idea | Trades | Won | Average | t | At x1.5 costs | Same option, any day that year | Opposite option, same days | First gate failed |
|---|---|---|---|---|---|---|---|---|
| U1 round numbers, follow the break | 188 | 61% | +$1.14 | 0.42 | +$0.43 | -$1.80 | -$9.13 | t under 3 |
| U2 5-minute jumps against the week's drift | 195 | 56% | -$2.85 | -1.09 | -$4.67 | -$0.22 | -$5.72 | average not above zero |
| U3 QQQ and IWM moving together, call | 152 | 64% | -$0.74 | -0.23 | -$2.50 | +$1.18 | -$9.96 | average not above zero |
| U4 distribution days, put | 99 | 52% | -$11.55 | -2.69 | -$11.55 | -$10.48 | -$0.01 | average not above zero |
| U5 QQQ share of dollar volume, fade it | 214 | 56% | -$7.72 | -2.76 | -$8.63 | -$2.71 | -$7.56 | average not above zero |
| U6 thin market call, thick market put | 369 | 62% | -$2.16 | -0.99 | -$2.58 | -$4.32 | -$10.26 | average not above zero |
| U7 out of line with 12 other funds, fade it | 218 | 55% | -$3.51 | -1.41 | -$4.74 | -$4.72 | -$0.90 | average not above zero |
| U8 nervous bonds and sleepy stocks, put | 90 | 46% | -$16.95 | -3.88 | -$17.92 | -$18.23 | +$5.68 | average not above zero |
| U9 look-alike price paths | 631 | 58% | -$1.82 | -1.27 | -$2.22 | -$2.53 | -$5.18 | average not above zero |

Pass bar: average above zero at both cost levels, t of 3.0 or more, and better than both comparison columns by t of 2 or more.

What it shows
- Eight of nine lost money on average. The best, U1, made $1.14 a trade and needed about $8 for a t of 3.
- None picked better days than chance. Against the same option bought on every session of the year, the highest t was 1.1 (U1).
- U1 and U6 beat the opposite option (t 2.4 and 2.2), so they may lean the right way, but not enough to pay for the option. [Uncertain] After about 388 variants in this lab, a few numbers like that are expected by chance.
- The win rate misleads here too. In eight of the nine ideas the middle trade won $27.42 (the +50% sale), and seven of those eight still lost money on average, because a loser can cost the full $55.
- The two put-only ideas did worst. Puts bought on every session lost $10.04 (5-session hold) and $12.88 (12-session hold) in this period. Turning U8 around is not an edge either: calls on its days made $5.68, against $1.49 for calls on every session of the same years (gap t 1.0).
- U9 looked at all 20-session price shapes since 1993 at once and added $0.71 a trade over random days (95% range -$2.0 to +$3.4). That argues against more batches on daily price patterns. [Likely]

Problems found
- The strike search has a limit that matters in crashes. table() in batch1223.py (copied unchanged into batch1224.py) stops at a strike 45% below SPY's price, and strikes() in exit_rule/model.py has the same limit. On 2008-10-10, 2008-10-24, 2008-10-27, 2008-11-20 and on 2020-03-12 and 2020-03-16 to 2020-03-19, even that put costs $58 to $359 in the model, but the code counts it as a $55 option. It affects puts only.
  - Here it touches two U1 trades, puts that cost $84 and $95 in the model, over the $60 cap. Leaving those days out gives U1 +$0.85 (t 0.32), and all nine ideas still fail at the same gate.
  - In batch1223 it touches two Q7 trades, which also failed.
  - Not fixed, because the helper is shared. Fix it before any put idea gets a validation look, since that period includes March 2020.
- Price files, not yet in desk/notes/data_quality.md: 2011-01-03 is missing from spy_daily.csv, qqq_daily.csv and iwm_daily.csv. QQQ volume is broken on 2007-04-20, 2009-08-07, 2009-08-14 and 2012-07-09 (U5 drops those rows). IWM volume is broken from 2010-08-03 to 2010-08-23 (not used here). The S&P 500 closes in the 12/19 pull lack 2007-02-07 and 2015-10-12.
- U2 was first coded on SPY's daily closes and moved to index closes before the spec was written, because of the 4:15pm closes of 2005 to 2008 and ex-dividend drops. No result existed at that point.
- U4 shows the same average at both cost levels, and that is not a typo. At the higher costs one trade (2012-08-01) missed its first-day sale and sold for more later, which offsets the higher costs on the other 98.

Checks
- A cheating signal that knows the next five sessions scored t 34, so the harness can see a real edge. Calls bought every session at the open came within $1.26 of the exit-rule model's calls bought at the close.
- recheck.py was written from the spec with its own signals, trade simulator (prices from quant/formulas.py) and bookkeeping. It gives the same signal days and the same table for all nine ideas.
- Look-ahead: cutting all input data off at 32 sampled dates changed none of the 288 signal values.

Limits
- Option prices are modeled. The price level was corrected with real closes from 2018 to 2026, and earlier years are [Uncertain].
- Both versions of the code come from the same agent, so a misreading of the spec shared by both would not show.
- Small edges are not ruled out. With the spread seen here, a t of 3 needed an average of about $4 (U9) to $13 (U4 and U8).
- U3 starts in 2006, U7 and U8 in 2010, where their data starts. U4 and U8 have under 100 trades.
- 2005 to 2017 was mostly a rising market, which helps calls and hurts puts. The comparison columns are there to take that out.
- No real-price check (gate 9) and no bankroll simulation, because nothing got past design.
