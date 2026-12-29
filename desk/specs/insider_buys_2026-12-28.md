# Plan: do large stocks rise after insiders buy? (family insider_buys, written 2026-12-28 before any result)

The user, 2026-12-28: "yes start the insider buying test tonight".

**Decision.** If a rule passes design and later years, it is repriced on real option closes and then used to pick the stock of the daily idea. If all fail, insider buying is not an argument for a trade here.

**Data.** Insider buys: officers and directors, code P, original Form 4. The SEC refuses this machine's downloads, so they come from Arkanum Data's public copy (arkanumdata.com, CC BY-NC 4.0). A second public copy (Bosco Labs) has 299 buying clusters for the same stocks and days, and all 299 are in ours. Prices: 5-year S&P 500 file, February 2013 to February 2018, 2,666 buys in 347 stocks. The prices were used for stock_pick, report_runup and after_report, never with insider buys. The file holds companies in the index at the end, which helps calls. Stocks without a company number in filings.csv.gz are left out.
Already known: academic work finds an effect mostly in small companies. The maker of the data says copying buys did not beat the index in 2023 to 2025.

**When it is known.** A filing of day d counts from the next session. Buy the stock at that open, sell at the close 10 or 20 sessions after the last session on or before d. Buys under $10,000 do not count. After a signal the same rule rests for that stock until the hold is over. No trade if a results filing of the company lands inside the hold. Spin-offs the file does not adjust for are left out.

**Rules, call side only.**
- I1: 2 or more insiders filed buys within 7 days, $100,000 together, 10 sessions (173 usable)
- I2: the same, 20 sessions (163)
- I4: a chief executive or finance chief files buys of $100,000 in one day, 20 sessions (160)
I3 (3 insiders in 30 days, 91) and I5 (I2 after a 10% fall, 51) were dropped on their counts, before any result. They are not to be run on these years later.

**Measure.** Stock minus the average stock in the same days, in normal daily moves of that stock. t by month of signal. This tests stock moves, not options.

**Pass, all needed.** At least 100 signals, 0.25 normal days or more, t 3.0, better than the 10 stocks with the closest 20-session return at t 2.0, both halves above zero. t 3.0 and not 2.0 because of the 568 versions before this one.
**What it cannot see.** With about 160 signals only a large effect, around 1 normal day in 20 sessions, can reach t 3.0. A fail does not prove the effect is zero.

**Next stage.** 2018 to 2022 is opened only for a rule that passes, once. A second agent rebuilds it from this page without the numbers.

Checks before any result: signals the same with data cut at the end of 2014, 2015 and 2016. Cheating version t above 7. 3,000 random stock days +0.055, t 0.6. Code: insider_buys.py, SHA-256 starts 793cddab23566ed6.
