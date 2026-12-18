# Event-day fade, validation look (pre-registered 2026-12-18, before any run on 2018-2022)

Disclosure: this idea was seen on design data as the baseline of cpi C3 (-$0.18, n 89) and fomc F3 (-$3.87, n 61). It is not a fresh idea. Under desk/PREREG.md gate 3 (mean positive in design) neither variant can pass, because both were negative in design. This run is informative only; gates are not loosened.

- V1 CPI fade: enter at the CPI release day's close; bear put if SPY rose that day, else bull call; 1-wide, H3. Dates: data/reference/cpi_2005_2021.json (2018-2021) plus data/reference/events_calendar.json (2022).
- V2 FOMC fade: same on scheduled FOMC decision days. Dates: data/reference/fomc_2005_2021.json (2018-2021) plus events_calendar.json (2022).
Period: validation 2018-01-01 to 2022-12-30 only, looked at once. Method, strikes, $60 cap, fills as desk/specs/batch_2026-12-17.md. Report n, mean, t, win rate, costs x1.5, and gate 8 vs the follow-through direction on the same days.
