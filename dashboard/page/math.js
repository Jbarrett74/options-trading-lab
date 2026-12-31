// The page's arithmetic. No page code in here, so dashboard/check_math.js can run it against the desk's own logs.
(function (home) {
  const YEAR = 365 * 86400e3, HOUR = 3600e3;
  const HALF = new Set(['2026-11-27', '2026-12-24', '2027-11-26']);
  const SHUT = new Set(['2026-11-26', '2026-12-25', '2027-01-01', '2027-01-18', '2027-02-15', '2027-03-26', '2027-05-31', '2027-06-18', '2027-07-05', '2027-09-06', '2027-11-25', '2027-12-24']);
  const n = (x) => (x === null || x === undefined || x === '' || !Number.isFinite(+x) ? null : +x);

  // ---- time, always New York
  const parts = new Intl.DateTimeFormat('en-US', {timeZone: 'America/New_York', hourCycle: 'h23', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', weekday: 'short'});
  function ny(ms) {
    const p = {};
    for (const x of parts.formatToParts(new Date(ms))) p[x.type] = x.value;
    return {day: `${p.year}-${p.month}-${p.day}`, hm: `${p.hour}:${p.minute}`, minutes: +p.hour * 60 + +p.minute, wd: p.weekday};
  }
  function at(day, h, m) { // a New York clock time as ms
    const guess = Date.parse(`${day}T${String(h).padStart(2, '0')}:${String(m || 0).padStart(2, '0')}:00Z`);
    for (const off of [5, 4]) {
      const t = guess + off * HOUR, back = ny(t);
      if (back.day === day && back.minutes === h * 60 + (m || 0)) return t;
    }
    return guess + 5 * HOUR;
  }
  const closeOf = (day) => at(day, HALF.has(day) ? 13 : 16, 0);
  const next = (day, k) => new Date(Date.parse(day + 'T12:00:00Z') + k * 86400e3).toISOString().slice(0, 10);
  const isOpenDay = (day) => { const w = new Date(day + 'T12:00:00Z').getUTCDay(); return w > 0 && w < 6 && !SHUT.has(day); };
  function lastSale(expiry) { // three market days before the option ends
    let d = expiry;
    for (let k = 0; k < 3;) { d = next(d, -1); if (isOpenDay(d)) k++; }
    return d;
  }
  function marketOpen(ms) { const t = ny(ms); return isOpenDay(t.day) && t.minutes >= 570 && ms < closeOf(t.day); }
  function nextOpen(ms) { // the next moment options trade: now, or the next 9:30am
    if (marketOpen(ms)) return ms;
    let d = ny(ms).day;
    for (let k = 0; k < 12; k++, d = next(d, 1)) if (isOpenDay(d) && at(d, 9, 30) > ms) return at(d, 9, 30);
    return ms;
  }
  const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const dayName = (day) => `${['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'][new Date(day + 'T12:00:00Z').getUTCDay()]} ${MON[+day.slice(5, 7) - 1]} ${+day.slice(8)}`;
  const dayShort = (day) => `${MON[+day.slice(5, 7) - 1]} ${+day.slice(8)}`;
  function clock(ms) { const t = ny(ms), h = Math.floor(t.minutes / 60); return `${h % 12 || 12}:${String(t.minutes % 60).padStart(2, '0')}${h < 12 ? 'am' : 'pm'}`; }
  const stamp = (ms) => `${dayName(ny(ms).day)}, ${clock(ms)} ET`;

  // ---- one option
  const pdf = (x) => Math.exp(-x * x / 2) / Math.sqrt(2 * Math.PI);
  function cdf(x) { // to about 1e-15 (West 2005)
    const z = Math.abs(x);
    let c = 0;
    if (z <= 37) {
      const e = Math.exp(-z * z / 2);
      if (z < 7.07106781186547) {
        const a = ((((((3.52624965998911e-2 * z + 0.700383064443688) * z + 6.37396220353165) * z + 33.912866078383) * z + 112.079291497871) * z + 221.213596169931) * z + 220.206867912376);
        const b = (((((((8.83883476483184e-2 * z + 1.75566716318264) * z + 16.064177579207) * z + 86.7807322029461) * z + 296.564248779674) * z + 637.333633378831) * z + 793.826512519948) * z + 440.413735824752);
        c = e * a / b;
      } else c = e / (z + 1 / (z + 2 / (z + 3 / (z + 4 / (z + 0.65))))) / 2.506628274631;
    }
    return x > 0 ? 1 - c : c;
  }
  function greeks(type, S, K, T, vol, r) { // per share. theta is per calendar day, vega per point of volatility
    const call = type === 'call', worth = Math.max(call ? S - K : K - S, 0);
    if (!(T > 0) || !(vol > 0) || !(S > 0)) return {price: worth, delta: call ? +(S > K) : -(S < K), gamma: 0, theta: 0, vega: 0};
    const q = vol * Math.sqrt(T), d1 = (Math.log(S / K) + (r + vol * vol / 2) * T) / q, d2 = d1 - q, df = Math.exp(-r * T), g = pdf(d1);
    return {
      price: call ? S * cdf(d1) - K * df * cdf(d2) : K * df * cdf(-d2) - S * cdf(-d1),
      delta: call ? cdf(d1) : cdf(d1) - 1, gamma: g / (S * q), vega: S * g * Math.sqrt(T) / 100,
      theta: (-S * g * vol / (2 * Math.sqrt(T)) - (call ? 1 : -1) * r * K * df * cdf(call ? d2 : -d2)) / 365,
    };
  }

  // ---- the SPY map. The same steps as desk/lab/gamma/gamma_check.py
  const RATE = 0.04;
  const yearsLeft = (expiry, ms) => Math.max((closeOf(expiry) - ms) / YEAR, 1 / (365 * 24));
  function filled(rows, S, ms) { // blank greeks come from the volatility of the nearest strike
    let count = 0, dropped = 0;
    const out = [];
    for (const r of rows) {
      const x = {expiry: r.expiry, type: r.type, strike: +r.strike, oi: n(r.oi) || 0, volume: n(r.volume) || 0, iv: n(r.iv), gamma: n(r.gamma), delta: n(r.delta), theta: n(r.theta)};
      if (x.iv === null) {
        for (const same of [true, false]) {
          let best = null;
          for (const y of rows) if (y.expiry === x.expiry && n(y.iv) && (y.type === x.type) === same && (best === null || Math.abs(y.strike - x.strike) < Math.abs(best.strike - x.strike))) best = y;
          if (best) { x.iv = n(best.iv); break; }
        }
      }
      if (x.iv === null && x.gamma === null) { dropped++; continue; }
      if (x.gamma === null || x.delta === null || x.theta === null) {
        const g = greeks(x.type, S, x.strike, yearsLeft(x.expiry, ms), x.iv, RATE);
        if (x.gamma === null) { x.gamma = g.gamma; count++; }
        if (x.delta === null) x.delta = g.delta;
        if (x.theta === null) x.theta = g.theta;
      }
      out.push(x);
    }
    return {rows: out, count, dropped};
  }
  function map(rows, spot, ms) {
    const f = filled(rows, spot, ms), by = new Map();
    const e = (g, oi, s) => g * oi * 100 * s * s * 0.01; // dollars of SPY to trade for a 1% move
    let net = 0;
    for (const x of f.rows) {
      const k = by.get(x.strike) || by.set(x.strike, {strike: x.strike, call_gamma: 0, put_gamma: 0, call_delta: 0, put_delta: 0, call_theta: 0, put_theta: 0, call_oi: 0, put_oi: 0}).get(x.strike), c = x.type === 'call' ? 'call' : 'put', side = c === 'call' ? 1 : -1;
      k[c + '_gamma'] += side * e(x.gamma, x.oi, spot);
      k[c + '_delta'] += x.delta * x.oi * 100 * spot; // dollars of SPY these options act like
      k[c + '_theta'] += x.theta * x.oi * 100; // dollars that go away in one day
      k[c + '_oi'] += x.oi;
      net += side * e(x.gamma, x.oi, spot);
    }
    const strikes = [...by.values()].sort((a, b) => a.strike - b.strike);
    for (const k of strikes) k.net_gamma = k.call_gamma + k.put_gamma;
    // the whole book again at 201 other prices, 5% down to 5% up
    const curve = [], T = new Map();
    for (const x of f.rows) if (!T.has(x.expiry)) T.set(x.expiry, yearsLeft(x.expiry, ms));
    for (let i = -100; i <= 100; i++) {
      const s = spot * (1 + 0.0005 * i);
      let t = 0;
      for (const x of f.rows) {
        const y = T.get(x.expiry), q = x.iv * Math.sqrt(y), d1 = (Math.log(s / x.strike) + (RATE + x.iv * x.iv / 2) * y) / q;
        t += (x.type === 'call' ? 1 : -1) * (pdf(d1) / (s * q)) * x.oi * s * s;
      }
      curve.push({price: s, gamma: t});
    }
    let flip = null;
    for (let i = 1; i < curve.length; i++) {
      const a = curve[i - 1], b = curve[i];
      if ((a.gamma < 0) !== (b.gamma < 0) && b.gamma !== 0) {
        const x = a.price + (b.price - a.price) * -a.gamma / (b.gamma - a.gamma);
        if (flip === null || Math.abs(x - spot) < Math.abs(flip - spot)) flip = x;
      }
    }
    let callWall = null, putWall = null;
    for (const k of strikes) {
      if (k.strike >= spot && k.net_gamma > 0 && (!callWall || k.net_gamma > callWall.net_gamma)) callWall = k;
      if (k.strike <= spot && k.net_gamma < 0 && (!putWall || k.net_gamma < putWall.net_gamma)) putWall = k;
    }
    // max pain of the nearest expiry: the price at which these options pay their owners the least
    const first = [...new Set(f.rows.map((x) => x.expiry))].sort()[0], near = f.rows.filter((x) => x.expiry === first);
    let pain = null, least = Infinity;
    for (const k of [...new Set(near.map((x) => x.strike))].sort((a, b) => a - b)) {
      let pay = 0;
      for (const x of near) pay += x.oi * Math.max(x.type === 'call' ? k - x.strike : x.strike - k, 0);
      if (pay < least) { least = pay; pain = k; }
    }
    const close = flip !== null && Math.abs(spot - flip) / spot <= 0.005;
    return {spot, net, flip, call_wall: callWall && callWall.strike, put_wall: putWall && putWall.strike, max_pain: pain, mood: close ? 'near' : net > 0 ? 'calm' : net < 0 ? 'wild' : 'near',
      strikes, curve, contracts: f.rows.length, filled: f.count, dropped: f.dropped, expiries: [...new Set(f.rows.map((x) => x.expiry))].sort(),
      delta: strikes.reduce((s, k) => s + k.call_delta + k.put_delta, 0), theta: strikes.reduce((s, k) => s + k.call_theta + k.put_theta, 0)};
  }

  const kept = new WeakMap();
  function view(rows, day, exp) { // one saved or live pull as a map, for the nearest end date or all five. Kept until the rows change
    const store = kept.get(rows) || kept.set(rows, {}).get(rows), id = `${day}|${exp}`;
    if (id in store) return store[id];
    let q = rows.filter((r) => r.day === day);
    if (!q.length) return (store[id] = null);
    const ends = [...new Set(q.map((r) => r.expiry))].sort();
    if (+exp === 1) q = q.filter((r) => r.expiry === ends[0]);
    const m = map(q, +q[0].spot, Date.parse(q[0].asof));
    m.asof = Date.parse(q[0].asof); m.day = day; m.last = n(q[0].last);
    return (store[id] = m);
  }

  // ---- morning balance prices from 5-minute bars
  function session(bars, day) {
    const pre = [], reg = [];
    let before = null;
    for (const b of bars) {
      if (b.day === day) (b.session === 'pre' ? pre : reg).push(b);
      else if (b.day < day && b.session === 'reg' && (before === null || b.day > before)) before = b.day;
    }
    return {pre, reg, before, prior: bars.filter((b) => b.day === before && b.session === 'reg')};
  }
  const high = (b) => Math.max(...b.map((x) => +x.high)), low = (b) => Math.min(...b.map((x) => +x.low));
  function vwap(bars) { // average price paid so far, each bar at its middle price
    let v = 0, p = 0;
    return bars.map((b) => { const q = +b.volume; v += q; p += q * (+b.high + +b.low + +b.close) / 3; return v ? p / v : +b.close; });
  }
  function levels(bars, day, ms, m, today) { // what each level was at that time, how far away, and whether the price went there afterwards
    // on a saved morning "afterwards" is after the map was made. Today it is any time after the first five minutes
    const s = session(bars, day), seen = s.reg.filter((b) => Date.parse(b.t) + 300e3 <= ms), later = today ? s.reg.slice(1) : s.reg.filter((b) => Date.parse(b.t) >= ms), out = [];
    const last = seen.length ? +seen[seen.length - 1].close : s.pre.length ? +s.pre[s.pre.length - 1].close : null;
    const from = m && Number.isFinite(m.spot) ? m.spot : last;
    const add = (key, name, price, kind) => {
      if (price === null || price === undefined || !Number.isFinite(price) || from === null) return;
      const hit = later.find((b) => +b.low <= price && +b.high >= price), open = today && !['close', 'ymid', 'pmid', 'open'].includes(key);
      out.push({key, level: name, price, away: price - from, away_pct: 100 * (price / from - 1), kind, touched: open || !later.length ? null : hit ? 1 : 0, touched_at: hit && !open ? hit.t : null});
    };
    if (s.prior.length) {
      add('close', "Yesterday's close", +s.prior[s.prior.length - 1].close, 'price');
      add('ymid', "Middle of yesterday's range", (high(s.prior) + low(s.prior)) / 2, 'price');
    }
    if (s.pre.length) add('pmid', 'Middle of the pre-market range', (high(s.pre) + low(s.pre)) / 2, 'price');
    if (s.reg.length) add('open', "Today's open", +s.reg[0].open, 'price');
    if (seen.length) {
      add('vwap', 'Average price paid today', vwap(seen)[seen.length - 1], 'price');
      add('tmid', "Middle of today's range so far", (high(seen) + low(seen)) / 2, 'price');
    }
    if (m) {
      add('flip', 'Gamma flip', m.flip, 'options');
      add('callwall', 'Call wall', m.call_wall, 'options');
      add('putwall', 'Put wall', m.put_wall, 'options');
      add('pain', 'Max pain', m.max_pain, 'options');
    }
    return {from, rows: out.sort((a, b) => b.price - a.price), reg: s.reg, pre: s.pre, seen, later, before: s.before};
  }

  // ---- the open trades
  const FEE = 0.02, RISKFREE = 0.037; // the fee and rate of tools/what_if.py
  function fit(type, S, K, T, mid, bid, ask) { // the volatility that gives today's middle price
    let lo = 0.01, hi = 8;
    const p = (v) => Math.max(greeks(type, S, K, T, v, RISKFREE).price, type === 'call' ? S - K : K - S, 0);
    if (mid <= p(lo)) return bid > 0 && p(lo) <= ask ? lo : null;
    if (mid >= p(hi)) return null;
    for (let i = 0; i < 60; i++) { const v = (lo + hi) / 2; if (p(v) < mid) lo = v; else hi = v; }
    return (lo + hi) / 2;
  }
  const FIRMS = {CRWV: 'CoreWeave', NVDA: 'Nvidia', NU: 'Nu Holdings', RGTI: 'Rigetti', GOOGL: 'Alphabet', VRT: 'Vertiv', VST: 'Vistra', AAPL: 'Apple', TSLA: 'Tesla', AMZN: 'Amazon', PFE: 'Pfizer', F: 'Ford', RIVN: 'Rivian'};
  // Time as the odds tool counts it: a market day is 1, a day without a session 0.2, a year 252 of one and 113 of the other (desk/results/odds_clock.md)
  const OFF = 0.2, YEAR_DAYS = 252 + 113 * OFF, spans = new Map();
  function marketYears(day, ms) { // from a moment to the close of that day
    if (ms >= closeOf(day)) return 0;
    const key = day + ms;
    if (!spans.has(key)) {
      const today = ny(ms).day, weight = (d) => (isOpenDay(d) ? 1 : OFF);
      let sum = Math.max(at(today, 16, 0) - ms, 0) / 86400e3 * weight(today);
      for (let d = today; d < day;) { d = next(d, 1); sum += weight(d); }
      spans.set(key, sum / YEAR_DAYS);
    }
    return spans.get(key);
  }
  function trades(legs, plans) { // contracts with the same stock and end date belong together. plans can name another last day to sell
    const by = new Map();
    for (const l of legs) { const k = `${l.symbol}-${l.expiry}`; (by.get(k) || by.set(k, []).get(k)).push(l); }
    const out = [];
    for (const [key, ls] of by) {
      ls.sort((a, b) => (a.side === b.side ? a.strike - b.strike : a.side === 'long' ? -1 : 1));
      const q = Math.min(...ls.map((l) => Math.abs(l.quantity))), one = ls[0], sum = (f) => ls.reduce((s, l) => s + (l.side === 'long' ? 1 : -1) * f(l), 0);
      const known = ls.every((l) => n(l.bid) !== null && n(l.ask) !== null);
      const paid = sum((l) => l.paid), sells = known ? Math.max(sum((l) => (l.side === 'long' ? +l.bid : +l.ask)), 0) : null;
      const quoted = Math.max(...ls.map((l) => Date.parse(l.quoted_at))), firm = FIRMS[one.symbol] || one.symbol;
      const what = ls.length > 1 ? `${ls.map((l) => +l.strike).join('/')} ${one.type} spread` : `${+one.strike} ${one.type}`;
      const vols = known ? ls.map((l) => fit(l.type, +l.stock_then, +l.strike, marketYears(l.expiry, quoted), (+l.bid + +l.ask) / 2, +l.bid, +l.ask)) : [];
      const t = {key, name: `${firm} ${what}`, symbol: one.symbol, firm, what, expiry: one.expiry, legs: ls, contracts: q, paid: paid * q * 100, sells: sells === null ? null : sells * q * 100,
        up_down: sells === null ? null : (sells - paid) * q * 100 - (sells ? 2 : 1) * FEE * ls.length * q, half: known ? ls.reduce((s, l) => s + (+l.ask - +l.bid), 0) / 2 : null, vols, priced: known && vols.every((v) => v !== null),
        iv: n(one.iv), delta: sum((l) => n(l.delta) || 0) * 100 * q, gamma: sum((l) => n(l.gamma) || 0) * 100 * q, theta: sum((l) => n(l.theta) || 0) * 100 * q, vega: sum((l) => n(l.vega) || 0) * 100 * q,
        stock: +one.stock, stock_then: +one.stock_then, stock_at: Date.parse(one.stock_at), quoted_at: quoted, order: n(one.order_price), order_id: one.order_id, order_state: one.order_state, last_sale: ((plans || []).find((p) => p.trade === key && p.until) || {}).until || lastSale(one.expiry),
        risk: paid * q * 100 + FEE * ls.length * q, order_until: one.order_until || null, end_even: null, end_side: null, end_chance: null, most_worth: null, spread: null};
      if (one.side === 'long' && paid > 0 && (ls.length === 1 || (ls.length === 2 && ls[1].side === 'short' && ls[1].type === one.type))) { // held to the end: where it breaks even, and the most a spread can be worth
        const up = one.type === 'call', far = ls[1] ? Math.abs(ls[1].strike - one.strike) : null;
        Object.assign(t, {end_even: +one.strike + (up ? 1 : -1) * (paid + FEE * ls.length / 100), end_side: up ? 'above' : 'below', most_worth: far === null ? null : far * 100 * q, spread: far === null ? null : `You own the ${+one.strike} ${one.type} and sold the ${+ls[1].strike} ${one.type}`});
      }
      t.order_gain = t.order === null ? null : (t.order - paid) * q * 100 - 2 * FEE * ls.length * q;
      t.lean = t.delta > 0 ? 1 : -1;
      t.from = nextOpen(Math.max(quoted, t.stock_at)); // the next moment it can be sold
      t.shut = t.from > t.stock_at + 60e3;
      if (t.priced) {
        const v = valueAt(t, t.stock, t.from, 0), normal = Math.max(...vols) * Math.sqrt(marketYears(t.last_sale, t.from));
        if (t.end_even !== null) t.end_chance = 100 * beyond(t.stock, t.end_even, marketYears(t.expiry, t.from), vols[0], t.end_side);
        Object.assign(t, {est_sells: v.sells, est_up_down: v.up_down, normal, reach: [0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8].reduce((a, b) => (Math.abs(b - 2 * normal) < Math.abs(a - 2 * normal) ? b : a))});
      }
      out.push(t);
    }
    return out.sort((a, b) => b.paid - a.paid);
  }
  function beyond(S, K, T, vol, side) { // the chance the option prices give the stock to end above or below that price
    if (!(T > 0)) return side === 'above' ? +(S > K) : +(S < K);
    const d2 = (Math.log(S / K) + (RISKFREE - vol * vol / 2) * T) / (vol * Math.sqrt(T));
    return cdf(side === 'above' ? d2 : -d2);
  }
  function valueAt(t, stock, ms, swing) { // the whole position at another price, time and volatility
    const r = {price: 0, delta: 0, gamma: 0, theta: 0, vega: 0};
    t.legs.forEach((l, i) => {
      const g = greeks(l.type, stock, +l.strike, marketYears(l.expiry, ms), t.vols[i] * (1 + (swing || 0)), RISKFREE), s = l.side === 'long' ? 1 : -1;
      r.price += s * Math.max(g.price, l.type === 'call' ? stock - l.strike : l.strike - stock, 0);
      for (const k of ['delta', 'gamma', 'theta', 'vega']) r[k] += s * g[k] * (k === 'theta' ? 365 / YEAR_DAYS : 1); // theta for one market day
    });
    const bid = Math.max(r.price - t.half, 0), m = 100 * t.contracts;
    return {sells: bid * m, up_down: (bid - t.paid / m) * m - (bid ? 2 : 1) * FEE * t.legs.length * t.contracts, delta: r.delta * m, gamma: r.gamma * m, theta: r.theta * m, vega: r.vega * m};
  }

  function days(t) { // the moments the date slider stops at: the next moment it can be sold, then each close up to the last sale day
    const out = [t.from];
    for (let d = ny(t.from).day; d <= t.last_sale; d = next(d, 1)) if (isOpenDay(d) && closeOf(d) > t.from) out.push(closeOf(d));
    return out;
  }
  function scene(t, p) { // what the three sliders stand for. Each runs from -100 to 100 or from 0 to 100
    const all = days(t), k = Math.round((all.length - 1) * Math.min(Math.max(+p.when || 0, 0), 100) / 100);
    const move = t.reach * Math.min(Math.max(+p.move || 0, -100), 100) / 100, swing = Math.min(Math.max(+p.swing || 0, -50), 50) / 100;
    return {ms: all[k], first: k === 0, move, stock: t.stock * (1 + move), swing};
  }
  function atScene(t, stock, ms, swing) { // the result there, with the waiting sell order filled on the way when it is worth that much
    const v = valueAt(t, stock, ms, swing), full = t.order === null ? null : t.order * 100 * t.contracts, sold = full !== null && v.sells >= full;
    return {sells: sold ? full : v.sells, up_down: sold ? t.order_gain : v.up_down, sold: sold ? 1 : 0, delta: v.delta, gamma: v.gamma, theta: v.theta, vega: v.vega};
  }
  function curve(t, sc, n) { // the same over the whole range of stock prices, now and on the chosen day
    const out = [], N = n || 80;
    for (let i = 0; i <= N; i++) {
      const stock = t.stock * (1 + t.reach * (2 * i / N - 1)), a = atScene(t, stock, t.from, 0), b = atScene(t, stock, sc.ms, sc.swing);
      out.push({stock, now: a.up_down, then: b.up_down, delta: b.delta, gamma: b.gamma, theta: b.theta});
    }
    return out;
  }
  function needs(t, dollars, ms, swing) { // the stock price at which the result reaches that many dollars, or null
    const up = t.lean > 0 ? 1 : -1;
    if (valueAt(t, t.stock, ms, swing).up_down >= dollars) return t.stock;
    for (let k = 1; k <= (up > 0 ? 1200 : 380); k++) {
      const x = t.stock * (1 + up * k / 400);
      if (valueAt(t, x, ms, swing).up_down >= dollars) return x;
    }
    return null;
  }

  home.desk = {n, ny, at, closeOf, lastSale, marketOpen, dayName, dayShort, clock, stamp, cdf, greeks, map, session, vwap, levels, trades, valueAt, fit, view, next, isOpenDay, yearsLeft, nextOpen, days, scene, atScene, curve, needs, beyond, marketYears, FEE, YEAR};
})(typeof window === 'undefined' ? globalThis : window);
