# Strategy specs: index (2026-12-13)

One file per repo in this folder, named owner__repo.md. Read-only research: no orders, no logins. Repos were read by shallow clone or from this lab's earlier notes; no code was copied. "DEFAULT (ours)" marks every rule the source does not state.

How "fits $60" was judged (desk/README.md, rules v2): max loss including PREREG fees ($0.04 per contract per leg each way, $0.16 round trip on two legs) must be at most $60. That means a $1-wide credit spread needs a credit of at least $0.41, and a debit spread a debit of at most $0.59. Note: CLAUDE.md still states $45 per trade and $160 total; desk/README.md and the playbook state $60 and $200 (2026-12-13). This index uses $60 as briefed.

| Repo | Structure | Ticker | Holding period | Testable | Fits $60 | Priority | Reason |
|---|---|---|---|---|---|---|---|
| [prsdro/spy](prsdro__spy.md) | Debit spread on ATR-level / Phase Oscillator signals (signals only in source) | SPY | Minutes to hours, same day | yes | yes | 1 | Only family here whose natural structure fits $60; every input is in our 1-minute data; untested by us |
| [kapilcdave/floor-insurance-bot](kapilcdave__floor-insurance-bot.md) | ATM $1 put credit spread, SMA20 trend filter, 1.5x stop | SPY (also QQQ, IWM) | 09:45 to 15:00, same day | partly | yes, if credit >= $0.41 | 1 | Fits on most days at the money; source lost on real 2024-26 prints, so 26 years checks whether that window was unusual |
| [tishan-perera/spy-credit-spread-bot](tishan-perera__spy-credit-spread-bot.md) | Put credit spread about one expected move out, event skips, trend filter | SPY | 10:15 to close, 0DTE | partly | no | 2 | Closest to our setup, but repo now unreachable, credit too small at $1 wide, and a close cousin already failed |
| [harunsaglam85/spy-0dte-trader](harunsaglam85__spy-0dte-trader.md) | $2-wide 0.20-delta put credit spreads (R3D, R10, R8), VIX band, VIX3M/VIX gate | SPY | 10:15-13:30 entry to 15:30-15:45, same day | partly | no | 2 | Contango gate is the claim worth checking, but needs VIX3M history we lack; claims not credible as stated |
| [ksingla-GL/QQQ_Options_Strategy](ksingla-GL__QQQ_Options_Strategy.md) | ~10-delta weekly credit spreads, 15-min TSF + MACD trend, 2x stop, VIX/VIX3M and RV gates | QQQ | Up to 7 days | no | no | 3 | Source already negative on real minute quotes; we lack QQQ intraday and VIX3M |
| [sam-bateman/vrp-harvesting-study](sam-bateman__vrp-harvesting-study.md) | Monthly -0.30/-0.10 delta put spread (Strategy B), VRP gate (C) | SPX (SPY in our test) | About 30 days | yes (done) | no | 3 | Already pre-registered and tested 2026-11-23: no edge at a small cap; only real prices would add information |
| [jay-nilesh-patel/spy-gex-dashboard](jay-nilesh-patel__spy-gex-dashboard.md) | GEX tool, no trading rule | SPY | n/a | no | n/a | 3 | No historical OI; forward comparison of flip definitions only |
| [YichengYang-Ethan/0dte-strategy](YichengYang-Ethan__0dte-strategy.md) | GEX walls / regime; v5 long 0.70-delta 1DTE call | SPX | 1 day (v5); 85 min (pin test) | no | no | 3 | Author falsified it on 952 days of real SPXW data; forward pin check only |
| [AaronMontano99/whynot-lite](AaronMontano99__whynot-lite.md) | HMM regime filter (5 daily features, 2-5 states), sizing only | SPY, QQQ, IWM | n/a (daily filter) | yes | n/a | 3 | Author found it lowered returns; worth using only as an on/off gate on a strategy that passes first |
| [Javier-Garzo/ern-wo-options-backtester](Javier-Garzo__ern-wo-options-backtester.md) | ERN 1DTE put spread, delta <= 0.01 (WO and ERN naked puts not specced) | SPXW (SPY possible) | Overnight to next day | partly | no | 3 | On SPY the defined-risk version pays about nothing; source result 0.17% a year |
| peterchettiar/trading-volatility (no spec) | VIXY/SVXY switching on VIX futures basis | VIXY, SVXY, SPY | Daily | n/a | n/a | n/a | No option or defined-risk SPY rule, so no spec written (per brief) |

Not readable: tishan-perera/spy-credit-spread-bot (404 on raw, clone asks for credentials, access check says not found). Its spec is built only from research/github_spy_index_repos_2026-11-30.md.

## Gamma

What the repos compute (both use calls positive, puts negative):
- Exposure per strike = gamma x open interest x 100 x spot squared x 0.01 (dollars of delta per 1% move). jay-nilesh-patel omits the 0.01.
- Regime = sign of the sum. Call wall = strike at or above spot with the largest positive exposure; put wall = strike at or below spot with the most negative.
- Flip: three definitions are in use. jay-nilesh-patel: where the cumulative sum by strike changes sign. YichengYang: where per-strike exposure changes sign near spot. This lab (paper_trading/gex/): the spot level where total exposure, recomputed at that spot, crosses zero.

Why nothing here can be backtested: we have no historical open interest, so no historical GEX. PREREG.md already makes gamma a forward-only paper gate.

What can be checked forward on live Robinhood chains (prior-day OI, real IV; missing gamma filled with Black-Scholes from a neighbouring strike's IV, as STATUS.md notes):
1. Regime vs realized move (the one gamma effect that survived in YichengYang's work was a small volatility effect). At the morning run, log net SPY GEX sign and size. At the close, log the absolute move from the run time to the close and the intraday high-low range. Pre-registered question: is the median absolute move on negative-GEX days larger than on positive-GEX days? Needs about 100 sessions (about 5 months) before any conclusion, per the playbook.
2. Wall pin (YichengYang's decisive test, on SPY). At 14:30 ET, log spot, the 0DTE call wall and put wall. At 15:55, log spot. Question: is the 15:55 price closer to the nearer wall than to the 14:30 spot? The author found the answer was no on SPX.
3. Gate value for paper trades. For every paper candidate, log whether the gamma check agreed with its direction. After 20+ closed paper trades per strategy (PREREG step 7), compare mean P&L with the gate agreeing vs disagreeing. This is the only test of the gamma check as a trading gate.
4. Flip definition check. Log all three flip levels on each map and how often they disagree on regime. This is bookkeeping, not an edge test.

Limits: OI is from the prior close, so same-day 0DTE opens are invisible; the dealer sign is an assumption; SPY flows are not SPX flows.
