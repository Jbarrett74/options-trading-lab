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
