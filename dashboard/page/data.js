// Where the numbers come from. Every Robinhood call in here only reads. None can place, change or cancel an order.

dash.loader('open_trades', {
  description: 'Looks up the one account Claude may trade in, then its open options, their live bid, ask and greeks, the stock prices, and any sell order that is waiting. One row for each contract.',
  fn: async ({answer, call}) => {
    const account = (answer.data.accounts || []).find((a) => a.agentic_allowed);
    if (!account) throw new Error('No account that Claude may trade in');
    const me = {account_number: account.account_number};
    const [held, waiting] = await Promise.all([call('get_option_positions', {...me, nonzero: true}), call('get_option_orders', {...me, state_group: 'open'})]);
    const mine = (held.data.positions || []).filter((p) => Number(p.quantity) !== 0), columns = ['symbol', 'expiry', 'type', 'strike', 'side', 'quantity', 'paid', 'bid', 'ask', 'iv', 'delta', 'gamma', 'theta', 'vega', 'oi', 'volume', 'quoted_at', 'stock', 'stock_at', 'stock_then', 'opened_at', 'order_price', 'order_state', 'order_until'];
    if (!mine.length) return {columns, rows: [], truncated: false};
    const ids = mine.map((p) => p.option_id);
    const [contracts, quotes, stocks] = await Promise.all([call('get_option_instruments', {ids: ids.join(',')}), call('get_option_quotes', {instrument_ids: ids}), call('get_equity_quotes', {symbols: [...new Set(mine.map((p) => p.chain_symbol))]})]);
    const num = (x) => (x === null || x === undefined || x === '' ? null : Number(x));
    const rows = mine.map((p) => {
      const c = contracts.data.instruments.find((x) => x.id === p.option_id), q = (quotes.data.results.find((x) => x.quote && x.quote.instrument_id === p.option_id) || {}).quote || {};
      const s = (stocks.data.results.find((x) => x.quote && x.quote.symbol === p.chain_symbol) || {}).quote;
      if (!c || !s) throw new Error('Robinhood left out a contract or a stock price');
      const late = s.last_non_reg_trade_price && Date.parse(s.venue_last_non_reg_trade_time) > Date.parse(s.venue_last_trade_time);
      const o = (waiting.data.orders || []).find((x) => x.direction === 'credit' && (x.legs || []).some((l) => l.option_id === p.option_id && l.position_effect === 'close'));
      return {symbol: p.chain_symbol, expiry: p.expiration_date, type: c.type, strike: num(c.strike_price), side: p.type, quantity: Math.abs(num(p.quantity)), paid: Math.abs(num(p.average_price)) / 100, bid: num(q.bid_price), ask: num(q.ask_price), iv: num(q.implied_volatility),
        delta: num(q.delta), gamma: num(q.gamma), theta: num(q.theta), vega: num(q.vega), oi: num(q.open_interest), volume: num(q.volume), quoted_at: q.updated_at || null, stock: num(late ? s.last_non_reg_trade_price : s.last_trade_price), stock_at: late ? s.venue_last_non_reg_trade_time : s.venue_last_trade_time,
        stock_then: num(s.last_trade_price), opened_at: p.opened_at, order_price: o ? num(o.price) : null, order_state: o ? o.state : null, order_until: o ? o.time_in_force : null};
    });
    return {columns, rows, truncated: Boolean(held.data.next || waiting.data.next)};
  },
});

dash.loader('spy_now', {
  description: 'SPY calls and puts with strikes within 2% of the price, for the next five end dates, with Robinhood\'s own delta, gamma and theta. The same choice as the saved mornings.',
  fn: async ({answer, call}) => {
    const s = answer.data.results[0].quote, spot = Number(s.last_trade_price), low = Math.floor(spot * 0.98), high = Math.ceil(spot * 1.02);
    const late = s.last_non_reg_trade_price && Date.parse(s.venue_last_non_reg_trade_time) > Date.parse(s.venue_last_trade_time), last = Number(late ? s.last_non_reg_trade_price : s.last_trade_price);
    const clock = new Intl.DateTimeFormat('en-CA', {timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit'}).formatToParts(new Date()).reduce((o, p) => ({...o, [p.type]: p.value}), {});
    const today = `${clock.year}-${clock.month}-${clock.day}`, chain = await call('get_option_chains', {underlying_symbol: 'SPY'});
    const ends = chain.data.chains[0].expiration_dates.filter((d) => d > today || (d === today && Number(clock.hour) < 16)).sort().slice(0, 5);
    // a page holds 100 contracts by strike, and this mark starts it just under the lowest strike wanted
    const cursor = btoa(`p=${(low - 1).toFixed(4)}`);
    const pages = await Promise.all(ends.map((d) => call('get_option_instruments', {chain_symbol: 'SPY', expiration_dates: d, cursor})));
    const wanted = pages.flatMap((p) => p.data.instruments).filter((c) => c.state === 'active' && Number(c.strike_price) >= low && Number(c.strike_price) <= high);
    const blocks = [];
    for (let i = 0; i < wanted.length; i += 100) blocks.push(wanted.slice(i, i + 100).map((c) => c.id));
    const answers = await Promise.all(blocks.map((instrument_ids) => call('get_option_quotes', {instrument_ids})));
    const quotes = new Map(answers.flatMap((a) => a.data.results).filter((r) => r.quote).map((r) => [r.quote.instrument_id, r.quote]));
    const num = (x) => (x === null || x === undefined || x === '' ? null : Number(x)), times = [...quotes.values()].map((q) => Date.parse(q.updated_at)).filter(Number.isFinite);
    if (!times.length) throw new Error('Robinhood sent no SPY option prices');
    const asof = new Date(times.reduce((a, b) => Math.max(a, b))).toISOString();
    const rows = wanted.filter((c) => quotes.has(c.id)).map((c) => {
      const q = quotes.get(c.id);
      return {day: 'now', asof, spot, last, expiry: c.expiration_date, type: c.type, strike: Number(c.strike_price), bid: num(q.bid_price), ask: num(q.ask_price), iv: num(q.implied_volatility), delta: num(q.delta), gamma: num(q.gamma), theta: num(q.theta), vega: num(q.vega), oi: num(q.open_interest) || 0, volume: num(q.volume) || 0};
    });
    return {rows, truncated: pages.some((p) => p.data.instruments.length === 100 && Number(p.data.instruments[99].strike_price) < high), meta: [{label: 'SPY price used', value: `${spot} at ${s.venue_last_trade_time}`}]};
  },
});

dash.loader('spy_today', {
  description: 'SPY prices in 5-minute steps for the last few sessions, from 4am ET to the close. Steps that Robinhood filled in itself are left out.',
  fn: async ({call}) => {
    const start_time = new Date(Date.now() - 5 * 86400e3).toISOString().slice(0, 10);
    const a = await call('get_equity_historicals', {symbols: ['SPY'], interval: '5minute', bounds: 'extended', start_time});
    const r = (a.data.results || [])[0];
    if (!r || !r.bars) throw new Error('Robinhood sent no SPY prices');
    const day = new Intl.DateTimeFormat('en-CA', {timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit'});
    return r.bars.filter((b) => !b.interpolated && (b.session === 'pre' || b.session === 'reg')).map((b) => ({day: day.format(new Date(b.begins_at)), t: b.begins_at, session: b.session, open: Number(b.open_price), high: Number(b.high_price), low: Number(b.low_price), close: Number(b.close_price), volume: Number(b.volume)}));
  },
});

// ------------------------------------------------------------------ open and closed trades
dash.calc('positions', {
  title: 'Open trades, worked out', inputs: ['open_trades', 'verdicts'],
  description: 'One row for each trade, in dollars after fees. It sells for the bid on what you own less the ask on what you sold. When the market is shut, "next" is an estimate at the newest stock price, with the option\'s volatility held still.',
  fn: (legs, verdicts) => desk.trades(legs, verdicts).map((t) => ({key: t.key, name: t.name, symbol: t.symbol, end_date: t.expiry, contracts: t.contracts, paid: t.paid, sells_for: t.sells, up_down: t.up_down, up_down_pct: t.up_down === null ? null : 100 * t.up_down / t.paid,
    next_sells_for: t.priced ? t.est_sells : null, next_up_down: t.priced ? t.est_up_down : null, next_at: new Date(t.from).toISOString(), stock: t.stock, stock_then: t.stock_then, stock_move_pct: 100 * (t.stock / t.stock_then - 1), order_price: t.order, order_makes: t.order_gain, order_stays: t.order === null ? null : t.order_until === 'gtc' ? 1 : 0, last_sale: t.last_sale, end_even: t.end_even, end_side: t.end_side, end_chance: t.end_chance, most_worth: t.most_worth, spread: t.spread,
    delta: t.delta, gamma: t.gamma, theta: t.theta, vega: t.vega, most_to_lose: t.risk, quoted_at: new Date(t.quoted_at).toISOString(), stock_at: new Date(t.stock_at).toISOString(), shut: t.shut})),
});
dash.calc('open_sum', {
  title: 'Open trades, added up', inputs: ['positions'], description: 'The open trades together, in dollars after fees.',
  fn: (positions) => {
    const add = (f) => positions.reduce((s, p) => s + (p[f] || 0), 0);
    return [{trades: positions.length, paid: add('paid'), sells_for: add('sells_for'), up_down: add('up_down'), next_up_down: add('next_up_down'), at_risk: add('most_to_lose'), delta: add('delta'), theta: add('theta'), shut: positions.some((p) => p.shut), quoted_at: positions.map((p) => p.quoted_at).sort().pop() || null, stock_at: positions.map((p) => p.stock_at).sort().pop() || null}];
  },
});
dash.calc('closed_sum', {
  title: 'Closed trades, added up', inputs: ['trades'], description: 'The closed real trades together.',
  fn: (trades) => [{trades: trades.length, result: trades.reduce((s, t) => s + t.result, 0), won: trades.filter((t) => t.result > 0).length, lost: trades.filter((t) => t.result < 0).length, last: trades.map((t) => t.closed).sort().pop() || null}],
});
dash.calc('all_time', {
  title: 'All trades, open and closed', inputs: ['trades', 'positions'], description: 'Closed results plus what the open trades would make if sold.',
  fn: (trades, positions) => {
    const closed = trades.reduce((s, t) => s + t.result, 0);
    return [{now: closed + positions.reduce((s, p) => s + (p.up_down || 0), 0), next: closed + positions.reduce((s, p) => s + (p.next_up_down || 0), 0)}];
  },
});
dash.calc('results', {
  title: 'Every trade so far', inputs: ['trades', 'positions'], description: 'The closed trades in the order they were sold, then the open ones at what they would bring now, with the running total.',
  fn: (trades, positions) => {
    let running = 0;
    return [...trades.map((t) => ({id: t.id, ticker: t.ticker, name: `${t.name} ${t.what}`, when: t.closed, result: t.result, open: 0})), ...positions.filter((p) => p.up_down !== null).map((p) => ({id: p.key, ticker: p.symbol, name: p.name, when: null, result: p.up_down, next: p.shut ? p.next_up_down : null, open: 1}))].map((r) => ({...r, running: (running += r.result)}));
  },
});
const picked = (legs, verdicts, p) => { const all = window.desk.trades(legs, verdicts).filter((t) => t.priced); return all.find((t) => t.key === p.trade) || all[0] || null; };
window.deskPicked = picked;
dash.calc('whatif', {
  title: 'What if, at the sliders', inputs: ['open_trades', 'verdicts'], description: 'The picked trade at the stock price, day and expected swings of the three sliders. Black-Scholes, with the volatility that gives today\'s middle price, sold at half the bid/ask gap under the middle. A waiting sell order fills on the way.',
  fn: (legs, verdicts) => {
    const p = dash.params(), t = window.deskPicked(legs, verdicts, p);
    if (!t) return [];
    const s = desk.scene(t, p), v = desk.atScene(t, s.stock, s.ms, s.swing), iv = Math.max(...t.vols), need = desk.needs(t, 0, s.ms, s.swing), sell = t.order === null ? null : desk.needs(t, t.order_gain, s.ms, s.swing);
    return [{key: t.key, name: t.name, stock_now: t.stock, stock: s.stock, move_pct: 100 * s.move, at: new Date(s.ms).toISOString(), first: s.first, swing_now: 100 * iv, swing: 100 * iv * (1 + s.swing), paid: t.paid, sells_for: v.sells, up_down: v.up_down, sold: v.sold, delta: v.delta, gamma: v.gamma, theta: v.theta, vega: v.vega, even_at: need, order_at: sell, order_makes: t.order_gain, order_price: t.order}];
  },
});
dash.calc('whatif_curve', {
  title: 'What if, over all stock prices', inputs: ['open_trades', 'verdicts'], description: 'The same arithmetic over the whole range of stock prices, at the next moment it can be sold and on the day of the slider.',
  fn: (legs, verdicts) => { const p = dash.params(), t = window.deskPicked(legs, verdicts, p); return t ? desk.curve(t, desk.scene(t, p)) : []; },
});

dash.calc('whatif_days', {
  title: 'What if the stock just sits there', inputs: ['open_trades', 'verdicts'], description: 'The picked trade at the slider\'s stock price, one row for each market day up to the day to decide.',
  fn: (legs, verdicts) => {
    const p = dash.params(), t = window.deskPicked(legs, verdicts, p);
    if (!t) return [];
    const s = desk.scene(t, p);
    return desk.days(t).map((ms) => { const v = desk.atScene(t, s.stock, ms, s.swing); return {at: new Date(ms).toISOString(), up_down: v.up_down, theta: v.theta, sold: v.sold}; });
  },
});

// ------------------------------------------------------------------ SPY option maps
window.deskDay = (rows, day) => (day === 'now' ? rows.reduce((a, r) => (r.day > a ? r.day : a), '') : day); // the newest saved morning stands in while the live numbers are not here
const words = (m) => (m ? [{day: m.day, asof: new Date(m.asof).toISOString(), spot: m.spot, last: m.last, net: m.net, flip: m.flip, call_wall: m.call_wall, put_wall: m.put_wall, max_pain: m.max_pain, mood: m.mood, delta: m.delta, theta: m.theta, contracts: m.contracts, filled: m.filled, first_end: m.expiries[0], ends: m.expiries.length, low_strike: m.strikes[0].strike, high_strike: m.strikes[m.strikes.length - 1].strike}] : []);
window.deskWords = words;
const MAP = 'Gamma times open contracts times 100 times the price squared times 1%, calls plus and puts minus, as if dealers bought every call and sold every put. That last part is a guess every gamma map makes. A blank greek is filled from the nearest strike.';
dash.calc('map_live', {title: 'SPY gamma map now', inputs: ['spy_now'], description: MAP, fn: (options) => window.deskWords(desk.view(options, 'now', dash.params().exp))});
dash.calc('map_live_strikes', {title: 'SPY by strike now', inputs: ['spy_now'], description: 'Gamma, delta and theta of all open contracts at each strike, in dollars.', fn: (options) => (desk.view(options, 'now', dash.params().exp) || {strikes: []}).strikes});
dash.calc('map_live_curve', {title: 'SPY gamma at other prices now', inputs: ['spy_now'], description: 'The whole map worked out again at 201 prices, 5% down to 5% up.', fn: (options) => (desk.view(options, 'now', dash.params().exp) || {curve: []}).curve});
dash.calc('map_saved', {title: 'SPY gamma map, saved morning', inputs: ['spy_mornings'], description: MAP, fn: (options) => window.deskWords(desk.view(options, deskDay(options, dash.params().day), dash.params().exp))});
dash.calc('map_saved_strikes', {title: 'SPY by strike, saved morning', inputs: ['spy_mornings'], description: 'Gamma, delta and theta of all open contracts at each strike, in dollars.', fn: (options) => (desk.view(options, deskDay(options, dash.params().day), dash.params().exp) || {strikes: []}).strikes});
dash.calc('map_saved_curve', {title: 'SPY gamma at other prices, saved morning', inputs: ['spy_mornings'], description: 'The whole map worked out again at 201 prices, 5% down to 5% up.', fn: (options) => (desk.view(options, deskDay(options, dash.params().day), dash.params().exp) || {curve: []}).curve});
dash.calc('map_days', {title: 'Saved SPY mornings', inputs: ['spy_mornings'], description: 'One row for each morning saved so far, all five end dates together.', fn: (options) => [...new Set(options.map((o) => o.day))].sort().reverse().map((d) => window.deskWords(desk.view(options, d, 5))[0])});

// ------------------------------------------------------------------ morning balance prices
const LEVEL = 'The open, yesterday\'s close, the middle of three ranges, the average price paid, and the levels of the gamma map, each as it stood at the time of the map.';
dash.calc('levels_saved', {
  title: 'Balance prices, saved morning', inputs: ['spy_bars', 'spy_mornings'], description: LEVEL,
  fn: (bars, options) => { const d = deskDay(options, dash.params().mday); if (!options.some((o) => o.day === d)) return []; const m = desk.view(options, d, 5); return desk.levels(bars, d, m ? m.asof : desk.at(d, 10, 11), m).rows; },
});
dash.calc('levels_live', {
  title: 'Balance prices, newest session', inputs: ['spy_today'], description: 'The price levels of the newest session, as they stand now.',
  fn: (bars) => { const d = bars.reduce((a, b) => (b.day > a ? b.day : a), ''); return d ? desk.levels(bars, d, Date.parse(bars[bars.length - 1].t) + 300e3, null, true).rows : []; },
});
dash.calc('levels_live_options', {
  title: 'Gamma levels, newest pull', inputs: ['spy_today', 'spy_now'], description: 'The levels of the live gamma map, next to the newest price.',
  fn: (bars, options) => {
    const d = bars.reduce((a, b) => (b.day > a ? b.day : a), ''), m = desk.view(options, 'now', 5), end = bars[bars.length - 1];
    return d && m ? desk.levels(bars, d, Date.parse(end.t) + 300e3, {...m, spot: end.close}, true).rows.filter((r) => r.kind === 'options') : [];
  },
});
const path = (bars, d) => { const q = bars.filter((b) => b.day === d), reg = q.filter((b) => b.session === 'reg'), v = window.desk.vwap(reg); return q.map((b) => ({day: d, t: b.t, session: b.session, price: b.close, high: b.high, low: b.low, average_paid: b.session === 'reg' ? v[reg.indexOf(b)] : null})); };
window.deskPath = path;
dash.calc('path_saved', {title: 'SPY that day', inputs: ['spy_bars', 'spy_mornings'], description: 'SPY in 5-minute steps with the average price paid since the open.', fn: (bars, options) => window.deskPath(bars, deskDay(options, dash.params().mday))});
dash.calc('path_live', {title: 'SPY, newest session', inputs: ['spy_today'], description: 'SPY in 5-minute steps with the average price paid since the open.', fn: (bars) => window.deskPath(bars, bars.reduce((a, b) => (b.day > a ? b.day : a), ''))});
dash.calc('mornings_grid', {
  title: 'Did SPY go back to each level', inputs: ['spy_bars', 'spy_mornings'], description: 'Each saved morning and each level: how far away it was at the time of the map, and whether SPY traded there later that day.',
  fn: (bars, options) => [...new Set(options.map((o) => o.day))].sort().flatMap((d) => { const m = desk.view(options, d, 5); return desk.levels(bars, d, m.asof, m).rows.map((r) => ({id: `${d} ${r.key}`, day: d, ...r})); }),
});
dash.calc('grid_sum', {
  title: 'Levels reached, saved mornings', inputs: ['mornings_grid'], description: 'How many saved mornings each level was reached later that day.',
  fn: (grid) => [...new Set(grid.map((g) => g.key))].map((k) => { const q = grid.filter((g) => g.key === k); return {key: k, level: q[0].level, mornings: q.length, reached: q.filter((g) => g.touched).length}; }),
});

// ------------------------------------------------------------------ tests, agents, sources
dash.calc('tests_sum', {
  title: 'Tests, counted', inputs: ['tests'], description: 'Versions of a rule tested so far, how many scored 3.0 or more on the first years, and how many passed every step.',
  fn: (tests) => [{versions: tests.length, kinds: new Set(tests.map((t) => t.kind)).size, no_score: tests.filter((t) => t.score === null).length, over_bar: tests.filter((t) => t.score !== null && t.score >= 3).length, passed: tests.filter((t) => t.passed).length, first: tests.map((t) => t.tested_on).sort()[0], last: tests.map((t) => t.tested_on).sort().pop()}],
});
dash.calc('tests_closest', {
  title: 'Tests that cleared the first bar', inputs: ['tests'], description: 'Every version that scored 3.0 or more on the first years, best first, with what broke it afterwards.',
  fn: (tests) => tests.filter((t) => t.score !== null && t.score >= 3).sort((a, b) => b.score - a.score),
});
dash.calc('tests_picked', {
  title: 'Tests of the picked kind', inputs: ['tests'], description: 'The versions of one kind of rule, best score first.',
  fn: (tests) => { const k = dash.params().kind || 'stocks'; return tests.filter((t) => t.kind === k).sort((a, b) => (b.score === null ? -99 : b.score) - (a.score === null ? -99 : a.score)); },
});
dash.calc('log', {
  title: 'Everything Claude did, newest first', inputs: ['agents', 'work'], description: 'The agent runs up to 12/27 from a file, and everything since then as it is written down.',
  fn: (agents, work) => [...agents.map((a) => ({...a, status: 'done'})), ...work.map((w) => ({id: w.id, at: w.at, who: w.who, outcome: w.outcome, asked: w.asked, found: w.found || null, steps: w.steps || null, status: w.status || 'done'}))].sort((a, b) => (a.at < b.at ? 1 : -1)),
});
dash.calc('log_sum', {
  title: 'Agent work, counted', inputs: ['log'], description: 'Runs by how they ended.',
  fn: (log) => ['mistake', 'no_edge', 'data', 'research', 'confirmed', 'stopped', 'built'].map((o) => ({outcome: o, runs: log.filter((l) => l.outcome === o).length})),
});
dash.calc('log_total', {
  title: 'Agent work, in total', inputs: ['log'], description: 'All runs together.',
  fn: (log) => [{runs: log.length, steps: log.reduce((s, l) => s + (l.steps || 0), 0), first: log.length ? log[log.length - 1].at : null, last: log.length ? log[0].at : null, mistakes: log.filter((l) => l.outcome === 'mistake').length, running: log.filter((l) => l.status === 'running').length}],
});
dash.calc('files_sum', {
  title: 'Saved files, counted', inputs: ['spy_mornings', 'spy_bars', 'tests', 'trades', 'balance', 'agents'], description: 'Rows and dates of each saved file behind this page.',
  fn: (mornings, bars, tests, trades, balance, agents) => {
    const row = (id, rows, f) => { const d = rows.map((r) => String(r[f] || '')).filter(Boolean).map((x) => (x.includes('T') ? desk.ny(Date.parse(x)).day : x.slice(0, 10))).sort(); return {id, rows: rows.length, from: d[0] || null, to: d[d.length - 1] || null}; };
    return [row('spy_mornings', mornings, 'day'), row('spy_bars', bars, 'day'), row('tests', tests, 'tested_on'), row('trades', trades, 'closed'), {id: 'balance', rows: balance.length, from: balance.length ? balance[0].period.split(' to ')[0] : null, to: balance.length ? balance[balance.length - 1].period.split(' to ')[1] : null}, row('agents', agents, 'at')];
  },
});
