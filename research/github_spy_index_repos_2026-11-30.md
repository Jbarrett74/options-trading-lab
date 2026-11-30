# GitHub repos focused on SPY / QQQ / IWM (2026-11-30)

Search: gh search repos (SPY options strategy, SPY trading algorithm, SPY 0DTE, SPY backtest, QQQ options strategy, IWM options, SPY gamma exposure, SPY mean reversion), sorted by stars. READMEs read via raw.githubusercontent.com. Code not reviewed. Stars and push dates from the search API.

| Repo | What | Evidence quality | License |
|---|---|---|---|
| tishan-perera/spy-credit-spread-bot (0 stars, pushed 2026-11-28) | SPY 0DTE put credit spread at 10:15am, strikes about one expected move out, skips Fed/CPI/jobs days. Computes the break-even credit after costs. 2024: 6.3% losing days daily, 3.2% with trend + skip rules; needs $0.24 / $0.13 per share on $5 wide | Honest. SPY prices real, past option prices modeled; daily real-price logger only started 11/2026 | not found |
| ksingla-GL/QQQ_Options_Strategy (0 stars, 2026-11-07) | QQQ weekly ~10-delta credit spreads, trend + MACD entries, 2x stop, VIX/VIX3M and realized-vol gates | Strong: minute-level real bid/ask 2016-2025, no look-ahead, full costs. Result: no version made money after costs | not found |
| prsdro/spy (2 stars, 2026-07-11) | 25 years of SPY 1-minute data, Saty ATR levels / pivot ribbon / phase oscillator, 26 studies | Price-level hit rates, not option P&L. Author says not independently verified. Some stats condition on the outcome ("clean run 97.1%") | not found |
| harunsaglam85/spy-0dte-trader (5 stars, 2026-09-25) | 21 SPY 0DTE strategies, mostly put spreads and condors, VIX3M/VIX contango filter | Claims Sharpe 14.6 to 41.8 and 98-100% win rates. Not credible for real fills; paper only | MIT badge, no license file found by search |
| jay-nilesh-patel/spy-gex-dashboard (1 star, 2026-02-06) | SPY GEX from OI and IV, magnet strikes, cumulative GEX | Tool, no performance claim | MIT |
| ght33/Overnight-Vs-Intraday-Return-SPY-Backtest (1 star) | Overnight vs intraday SPY/QQQ returns | Negative result: p = 0.75 (SPY), 0.71 (QQQ) | not found |
| YichengYang-Ethan/0dte-strategy (15 stars) | SPX/SPY 0DTE GEX/vanna | Author's own log says falsified (see 11/23 survey) | not found |
| AaronMontano99/whynot-lite (0 stars, 2026-11-02) | QQQ/SPY/IWM paper framework, HMM regime model | README not read | not found |

Takeaways
- The best-evidenced index repo (ksingla, real minute option data, 9 years) found no edge in short-dated credit spreads after costs. This matches our own backtests.
- tishan-perera is the closest match to our setup and the most honest, but its edge is not yet measured with real option prices.
- The highest claimed numbers (harunsaglam85) are the least believable.
- None justifies real money as-is. Copying code requires a license; most have none.

## Follow-up: what we took from the repos (2026-11-30)
1. Event calendar. FOMC, CPI and jobs-report dates for 2022 to 2027, with sources, from tishan-perera. Saved to data/reference/events_calendar.json. Our own event check missed the 12/4 jobs report. This file lists it.
2. 26 years of SPY 1-minute candles (2000-01-03 to 2026-04-09, 6,568 trading days) from prsdro/spy. No license, so not committed. Run backtests/spy_1min/fetch_data.sh to download it locally.
3. First use, backtests/spy_1min/spy_baserate.py. How often did SPY's intraday high reach a given rise above Monday's open by Wednesday 1:15pm ET (our 755C holding window)?
   | Rise | All Mondays (n=1202) | When 20-day realized vol > 25% (n=153) |
   | +2.0% | 17.3% | 47.7% |
   | +3.4% (755 from 730) | 6.1% | 20.3% |
   | +5.0% | 2.4% | 7.8% |
   Limits: touching a high is not the same as selling at it. The high-vol sample is clustered in 2000-02, 2008-09, 2020 and 2022, so the 153 weeks are not independent. Data ends 2026-04-09.
4. tishan-perera found that Robinhood's get_option_historicals returns OHLC bars for expired option contracts (no bid/ask). That makes backtests on real option prices possible, with mid-price uncertainty.
5. tishan-perera, 11/17: a 10-delta 1-wide SPY same-day put spread paid about $0.06 against costs of about $0.16 per round trip. Same finding as our width test: 1-wide credit spreads are too thin.
6. ksingla-GL used paid ThetaData chains whose terms forbid sharing, so no data is in the repo. Its result (no QQQ credit-spread version profitable after costs, 2016-2025) stands as evidence against short-dated credit spreads.
