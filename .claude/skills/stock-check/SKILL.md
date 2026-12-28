---
name: stock-check
description: "One stock, fund or news story: what happened, which way it leans, what it means for the open trades. Use when the user names a ticker or company, pastes a headline or a screenshot, or asks where something is going or whether to buy calls or puts on it. Examples: what will nvda be doing tomorrow, what do you think about buying vrt calls, fresh news. Not for a general request for ideas (tomorrow) or a trade already open (my-trades)."
argument-hint: "[ticker or news]"
disallowed-tools:
  - mcp__Robinhood_Trading__place_option_order
  - mcp__Robinhood_Trading__place_equity_order
  - mcp__Robinhood_Trading__place_advanced_order
  - mcp__Robinhood_Trading__place_crypto_order
  - mcp__Robinhood_Trading__replace_option_order
  - mcp__Robinhood_Trading__cancel_option_order
  - mcp__Robinhood_Trading__cancel_equity_order
  - mcp__Robinhood_Trading__cancel_advanced_order
  - mcp__Robinhood_Trading__cancel_crypto_order
  - mcp__Robinhood_Trading__exercise_option
  - mcp__Robinhood_Trading__cancel_option_exercise
  - mcp__Robinhood_Trading__decline_trade_approval
---

# One stock or one story

The user wants a direction and gets one, with how sure you are. Most of the time the honest size of the lean is small: news is in the price within minutes, and a stock that opens up a little goes on up about half the time.

No orders here. The order tools are off until the turn ends, so a question can never turn into a trade. If the user says yes to an order while this is running, stop, finish with the exact order in one line, and ask them to say yes to it once more. Only that second yes sends it. If it is not clear which trade they mean, or the market is shut, answer as in playbook section 4.

## Steps

1. **Does it touch an open trade, or a private note?** STATUS.md section 2, and the notes on the desk page (section 5 says where). If it touches a trade, that is the first line of the answer.
2. **Read the source.** A screenshot or a headline is a claim. Find the story, then the original: the company's release, the SEC filing, the agency's page. Note when it came out in New York time, and check the key fact in two places. If a site refuses, use another source.
3. **Pull**, in one turn: get_equity_quotes (the stock, QQQ, one rival), get_equity_historicals (interval day, start 2019-01-01), the same with interval 5minute and bounds all_day_trading from the last close, get_equity_fundamentals and get_earnings_results. Before an open add interval hour with bounds all_day_trading for six months.
4. **Measure.** `python3 tools/archive_pulls.py`, then `python3 tools/move_check.py NVDA --since "2026-12-27 16:25" --with QQQ,AMD`. It compares the move with a normal day, says how much of the first move is left, and counts what similar opens did next.
5. **Swarm.** One checker who gets the question and the saved pull file, not your lean, and answers alone. If it disagrees, say so in the answer.
6. **If they want an option on it:** playbook section 3 from the top. Quotes as in tools/idea_candidates.py steps 3 and 4, odds with `python3 tools/idea_odds.py --saved`, and `--closing` when the market is shut. Then what_if.py with its ticker, strike, kind and expiry, like `python3 tools/what_if.py VRT 330 call 2027-01-15`, for what the stock has to do, in dollars by price and date.
7. **Write it down.** A note in desk/notes. If you gave a direction, write it down before you send it: `python3 tools/score_calls.py --add NVDA up 142.65 141.83 "last close" 2026-12-28 open "chip bill news"` (price now, the price it is judged against, the day and time). "No lean" is not written down. Then the save-work skill.

## What else can hit the price before the option is sold

Check each one before saying yes to a call or put: the next report date from two places, a dividend, a share sale or the end of a lock-up, leaving or joining an index, a buyout offer. On 12/24 a check of the day's news missed that CoreWeave had left the Nasdaq-100 three days earlier.

## The answer

Under 120 words. The direction and how sure, the price with its time, what the counts say, what it means for the open trades, when you look again. "No lean" is an answer. If the user pushes for one side, give the thinner lean and mark it [Uncertain].

## Traps

- The same story read twice is one source.
- A price from an hour ago is not the price. On 12/27 a lead of 0.6% was gone in 75 minutes.
- Do not move your view because the user has one. New facts move it.
- Hours, holidays and sessions: read trading://market-hours, not memory.
