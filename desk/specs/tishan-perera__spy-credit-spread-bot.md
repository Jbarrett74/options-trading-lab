# tishan-perera/spy-credit-spread-bot

## Source
- Repo: https://github.com/tishan-perera/spy-credit-spread-bot
- Read 2026-12-13: NOT READABLE. raw.githubusercontent.com returns 404 for README.md on main and master, `git clone` asks for credentials, and the session's GitHub access check says the repo is not found or not accessible. The repo was public on 2026-11-30 (pushed 2026-11-28). It has probably been deleted, renamed or made private. Not verified which.
- This spec is built only from what this lab recorded on 2026-11-30, when the README was readable:
  - research/github_spy_index_repos_2026-11-30.md (table row, takeaways, follow-up items 1, 4, 5)
  - data/reference/events_calendar.json (copied from the repo's spybot/reference/events.json)
- Code was never read. Nothing here can be re-checked against the source until the repo is reachable again.
- License: not found (none recorded on 2026-11-30).

## Claimed result
- As recorded 2026-11-30: in 2024, the strike about one expected move below spot was breached on 6.3% of days ("losing days") when trading every day, and on 3.2% with the trend filter plus event skips.
- Break-even credit after costs on a $5-wide spread: $0.24 per share (every day) and $0.13 per share (trend + skip rules).
- These are price-touch rates on real SPY prices. Past option prices were modeled, not real. A daily real-price logger only started in 11/2026.
- 11/17/2026 live observation from the repo: a 10-delta, $1-wide SPY same-day put spread paid about $0.06 against about $0.16 of round-trip costs.
- In-sample / out-of-sample status: not found. One year (2024) is named; no split was recorded.

## Rules
| Item | Rule | Source status |
|---|---|---|
| Ticker | SPY | stated |
| Structure | Put credit spread | stated |
| Entry day | Every trading day, except event days | stated |
| Entry time | About 10:15am ET | stated |
| Expiry | Same day (0DTE) | stated |
| Short strike | About one expected move below spot | stated; how the expected move is computed is not stated in our notes. DEFAULT (ours): expected move = SPY at 10:15 x VIX/100 x sqrt(remaining session minutes / (390 x 252)); short strike = first $1 strike at or below spot minus that move. |
| Width | $5 (the break-even credits were quoted on $5 wide) | stated in our notes; whether $5 is the bot's live width is not stated |
| Event skips | Skip FOMC decision days, CPI release days, jobs report days | stated; dates in data/reference/events_calendar.json |
| Trend filter | A trend filter exists | stated; its definition is not stated. DEFAULT (ours): trade only when the prior SPY close is above its 20-day simple average. |
| Minimum credit | Not stated. DEFAULT (ours): skip if the conservative credit is below the break-even credit for the filter in use ($0.13 per share per $5 of width with filters). |
| Profit target | Not stated. DEFAULT (ours): none, hold. |
| Stop | Not stated. DEFAULT (ours): none. |
| Time exit | Not stated. DEFAULT (ours): close at 15:45 ET to avoid pin and assignment on physically settled SPY. |
| Settlement | Not stated. SPY options are American-style and physically settled, so a spread left in the money at the close can be assigned. |

## Parameters
- entry_time 10:15 ET; expiry 0DTE; short strike distance 1.0 expected move; width $5; event list FOMC/CPI/jobs; trend filter (definition not stated); minimum credit (not stated); exits (not stated).

## What our data can test
- SPY 1-minute 2000-2026: yes, for the 10:15 entry price, the intraday path and the 15:45 exit.
- Expected move: VIX daily is available as the IV input (DEFAULT above). Real 0DTE implied vol is not, so the strike distance is a model.
- Events: yes from 2022 onward only. Before 2022 the event skip cannot be applied.
- Option prices: modeled by desk/lab/engine.py. No historical quotes.
- SPY same-day expiries did not exist on every weekday before late 2022 [Likely, not verified here]. A test before then is a synthetic 0DTE.
- Overall: partly. The price-touch rate is fully testable; the credit is modeled.

## Fit to a $60 max loss
- Max loss = (width - credit) x 100 + fees. Costs per PREREG.md: $0.04 per contract per leg each way, $0.16 round trip on two legs.
- $5 wide: max loss about $476-$487 at the quoted break-even credits. Does not fit.
- $1 wide: fits only if the credit is at least $0.41. The repo's own 11/17 observation was about $0.06 for a 10-delta $1-wide spread, so max loss about $94. Does not fit.
- Verdict: cannot fit $60 at one expected move out. Only a near-the-money short strike pays $0.41 on $1 wide, and that is a different strategy (see kapilcdave__floor-insurance-bot.md).

## Variants worth testing (chosen before any result)
1. As stated with the DEFAULT gaps filled, $5 wide, every day: the baseline the repo's 6.3% figure describes.
2. Same, with event skips and the SMA20 trend DEFAULT: the repo's 3.2% configuration.
3. $1 wide at one expected move, filtered: the only width a small account could hold, to measure how often it pays $0.41 (expected: almost never).
4. Price-touch only (no option pricing), 2000-2026: checks whether 2024's 6.3% / 3.2% breach rates hold over 26 years, which needs no option model.

## Red flags
- Source unreachable now. Every rule here is second-hand from one table row we wrote; nothing can be re-verified.
- One year (2024) is a calm, rising year. Breach rates from it are likely optimistic.
- Breach rate is not P&L. A 3.2% breach rate needs a credit near the loss ratio to pay, and the repo's own live check found $0.06 credit against $0.16 costs at $1 wide.
- kapilcdave/floor-insurance-bot tested a close cousin (put spread one ATM-straddle move below SPY, $1 wide, 10:00 entry) on real option trade bars and rejected it: only 15 of 461 training sessions paid $0.15 (see that spec).
