# Short-term trades for Mon 12/28, and the Bitcoin bot question (asked Fri 12/25, 11:13pm ET)

The user: "look for short term trades for monday morning", "I need to be making one singular day trades. I mean, you can extend the date to however long you want, but I want you giving me updates every single fucking day for short-term jumps", "look into getting into possibly being a bot for" Kalshi or Polymarket, "the 15-minute Bitcoin prices", "check out GitHub repos". Nothing was ordered and no scheduled task was changed.

## Monday
- **Pass at Thursday's closing prices.** [Likely] 801 cheap calls and puts on 70 stocks averaged -9% for Monday only and -20% to the last sale day (modeled prices). 326 more, with bigger names added, looked the same. (Both used the older, too kind day share described below, so the Monday figure is really a little worse.) The closest ones were then checked at real quotes from Thursday's 1pm close.
- Nothing new can be placed anyway. Open risk is $352.06 and the total limit is $200, so the risk gate fails every new trade until CoreWeave is sold or the user changes that limit.

| Closest ideas | Thursday bid/ask | Chance of +50% | Average result | Why not |
|---|---|---|---|---|
| NVDA 152.5 call, exp 12/31, sold Monday | 0.43/0.45 | 18 to 41% | -$5 to -$1 a contract | below break-even, nothing says up |
| NVDA 132 put, exp 12/31, sold Monday | 0.42/0.43 | 19 to 38% | -$6 to -$2 a contract | below break-even, nothing says down |
| IONQ 30 put, exp 12/31, sold Monday | 0.58/0.65 | 13 to 26% | -$7 to -$6 a contract | gap 11%, $65 is over the limit |
| BMY 57 call, exp 1/8, sell by 1/5 | 0.48/0.61 | 26 to 48% | -$31 to -$14 a contract | dividend, gap 24%, $61 is over the limit |

- **BMY was first on the list until the dividend was counted.** It goes ex-dividend Thu 12/31, $0.635. Without that the option looked like it priced in 16% moves and hit +50% about 60% of the time. With it, 21% and under half. tools/idea_odds.py had the same hole and is fixed.
- The two NVDA lines are the cheapest one-day bets on the list, because the gap is 1 to 2 cents. The odds assume the option still costs what it did on Thursday.
- Each range is what the versions of tools/idea_odds.py say, and a separate model of Claude's falls inside or just next to it. No second agent repeated them, because the answer was a pass.
- **A correction made the same night:** the first run gave the NVDA lines 34 to 40%, because it counted 90% of a normal day's move after 10:10am. The measured share is about 73%: a stock makes 83% of its daily move between the open and the close, and part of that is gone by then. The tool now does this for any trade with "sell_by" set to today.
- Thursday's prices will not hold. At 11:50pm ET Friday in overnight trading NVDA was 139.70 (closed 141.83), CRWV 56.08 (57.05), INTC 56.46 (57.07) and SPY 739.06 (740.23). No news explaining it was found in one search.
- Sessions from 12/24 to 12/31 have moved about 65% as much as normal ones, which is why the holiday week hurts bought options.

## Dated events that can cause a jump (agent, web, with sources)
- China chip export bill: Trump said on 12/24 he will sign, and the deadline is Fri 1/1 (https://www.upi.com/Top_News/US/2026/12/24/trump-will-sign-export-control-bill/7491798143013, https://www.aljazeera.com/news/2026/12/25/trump-set-to-sign-bill-seeking-ai-chip-curbs-on-china-what-we-know). Chips fell when it passed on 12/22. Touches NVDA, INTC, AMD, SMCI, and CoreWeave through NVDA.
- Rocket Lab (RKLB) launch Sun 12/27 7:15am ET, from two launch trackers, not confirmed by the company.
- Rivian (RIVN) deliveries in early January, no date given. 25,193 reaches the low end of its guidance.
- CES 1/6 to 1/9. Intel keynote Tue 1/5 6pm ET.
- Fed minutes Wed 12/30 2pm ET. Jobless claims Thu 12/31 8:30am ET. Jobs report Fri 1/8 8:30am ET.

## For the 10:08am run on Monday
- The last saved scan is not the daily one. Call preview_scan with desk/idea_scan.json first.
- Start from the live scan, not from the table above.
- Check whether the chip bill was signed and how the launch went.
- Give the one-day line now in desk/RULEBOOK.md section 3, step 4.

## Bitcoin
Results: desk/results/kalshi_btc15m.md. One-day stock test: desk/results/one_day_jump.md.

## Same-day trades and more data (both pages read on 12/26)
- FINRA dropped the pattern day trader count and its $25,000 minimum from 6/4/2026, but a broker may phase the change in until 10/20/2027 (https://www.finra.org/rules-guidance/notices/26-10). Whether Robinhood already applies it to this account is not confirmed. Check before the first buy and sale of the same option on one day.
- Real old option prices with bid and ask would help more than extra trades. FirstRate Data sells ten years of them, with updates at about $79 a month after the purchase (https://firstratedata.com/b/49/historical-options-data). Purchase price not found. The weekday task already saves option prices for free.
