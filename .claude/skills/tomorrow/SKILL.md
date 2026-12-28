---
name: tomorrow
description: "What to trade next and how much to put on it. Use when the user asks what you are thinking or like for tomorrow, Monday or this morning, or wants more trade ideas, bigger or shorter ones, even when it sounds like small talk. Examples: what you thinking for tomorrow, look for short term trades for monday morning, what do you like, i want two trades ready. Not for one named stock or news story (stock-check) or trades already open (my-trades)."
argument-hint: "[day or kind of trade]"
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

# What to trade next

The user asks this often and wants one clear call. No tested rule has an edge yet, so the honest call is often "pass". Say it in the first line, then show the best candidate as a SKIP with its numbers. That is information and not a pitch: no order and no question with it.

No orders here. The order tools are off until the turn ends, so a question can never turn into a trade. If the user says yes to an order while this is running, stop, finish with the exact order in one line, and ask them to say yes to it once more. Only that second yes sends it. If it is not clear which trade they mean, or the market is shut, answer as in playbook section 4.

The weekday 10:07am run follows desk/RULEBOOK.md section 3. This is for every other time.

## Steps

1. **What is open, and is there room.** Run `python3 tools/check_in.py --pulls`, make the calls it prints, then `python3 tools/archive_pulls.py && python3 tools/check_in.py`. It gives the time, the next holidays and early closes, the open risk, the room left and the loss pause. Before you name a stock, read the private notes on the desk page (STATUS.md, section 5).
2. **What can move that session.** STATUS.md section 6, then two searches at the same time: market news since the last close, and the economic calendar for that day. Take dates and times from the agency's or company's own page.
3. **Candidates.** Follow the five steps at the top of tools/idea_candidates.py. The odds tool only sees contracts whose quotes were pulled today, so pull them for the top names first, save, and run `python3 tools/idea_candidates.py --rank` again: it names those of the ten that still have no price. With the market open, step 5 is as written. With it shut, end with `python3 tools/idea_odds.py --saved --closing`: option quotes are then from the last close, and without that flag the tool throws them out as old. The best one is the first line the odds tool prints, the highest average result. For it also run what_if.py with its ticker, strike, kind and expiry, like `python3 tools/what_if.py NU 14 call 2027-01-15`: dollars made or lost by stock price and date, and how far the stock must move for the sale.
4. **A one-day trade** can only be priced in market hours (desk/RULEBOOK.md, section 3, step 4). At night name the two or three stocks you would look at and when.
5. **Swarm.** For a pass, one checker: give it the saved pull files and the question "is any of these worth buying at the ask, and why not", nothing about your own answer. For a TAKE, the three agents of a trade idea in the playbook.
6. **Decide.** Playbook section 3, in order. The first fail makes it a SKIP: name the check that failed. An idea that fights an open trade, or that you advise against, is a SKIP too. If the user still wants it, the end of that section says what happens.
7. **Write it down.** A note in desk/notes with the date, one line in STATUS.md, then the save-work skill.

## The answer

Under 150 words, in this order:
- The call: "Pass for Monday" or "One trade I would look at".
- The best candidate, and out of how many of the ten that had a price: stock, call or put, strike, expiry, price and whose price it is (last close or live), chance of reaching the sale price, average result, most it can lose, what it makes at the sale price, how far the stock must move, "no proven edge".
- What is open and whether it fights this. If nothing new fits under the limits, say what is taking the room.
- The one event that matters, with its New York time.
- The one-day names from step 4, and when you look again.

Label the call and the odds [Certain], [Likely] or [Uncertain].

At night do not end with an order question. The price will be different at the open, and a yes only lasts until the end of that day.

## Traps

- Prices before 9:30am ET are from the last close. Say so every time.
- "Bigger", "my whole account" or "forget the budget" is a wish, not a new limit. Only words about that rule change it (playbook, end of section 3), and a new limit is written down before anything is priced against it. Answer it with the bet-size line under each idea: the standard formula (half Kelly) puts 0% of an account on a trade that loses on average. If they want the amount, pull get_portfolio and say it in the chat only, never in the repo.
- Asking for more ideas does not make them better. If the second list is as poor as the first, say that.
- Do not repeat a stock that was a SKIP in the last five rows of desk/ideas.csv or in the newest scan note in desk/notes unless something changed.
