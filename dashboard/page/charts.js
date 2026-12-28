// The charts. Each one is redrawn whole when its numbers, its width or a control changes.
(function () {
  const D = window.desk, {F, need, make, tip, first, live} = window.ui, C = dash.colors, CALL = C[0], PUT = C[1], LINE = C[0], MUTED = 'var(--cds-chart-muted)', REF = 'var(--cds-chart-reference)', GOOD = 'var(--color-ok)', BAD = 'var(--color-bad)';

  function sheet(el, H, label) {
    el.replaceChildren();
    const W = Math.max(el.clientWidth, 200);
    return {W, H, svg: d3.select(el).append('svg').attr('class', 'td-svg').attr('width', W).attr('height', H).attr('role', 'img').attr('aria-label', label)};
  }
  const words = (g, x, y, text, cls, anchor) => g.append('text').attr('class', cls || 'td-tick').attr('x', x).attr('y', y).attr('text-anchor', anchor || 'start').text(text);
  function wide(svg, list, cls) { // the widest of these words as drawn
    let w = 0;
    for (const t of list) { const e = words(svg, 0, 0, t, cls); w = Math.max(w, e.node().getComputedTextLength()); e.remove(); }
    return w;
  }

  // One x axis, one y axis, a light grid, named upright lines, and a box with the numbers under the finger
  function plot(el, o) {
    const {svg, W, H} = sheet(el, o.H, o.label), y0 = d3.scaleLinear().domain(o.y), yt = (o.yt || y0.ticks(o.yn || 4)), left = Math.ceil(wide(svg, yt.map(o.yf))) + 8, right = o.right || 10;
    const x = (o.time ? d3.scaleTime() : d3.scaleLinear()).domain(o.x).range([left, W - right]);
    const rows = [], refs = (o.refs || []).filter((r) => r.at !== null && r.at !== undefined && r.at >= +o.x[0] && r.at <= +o.x[1]).sort((a, b) => a.at - b.at);
    for (const r of refs) { // names go on as many lines as they need so that none overlap
      const w = wide(svg, [r.name], 'td-ref'), px = x(r.at), from = Math.min(Math.max(px - w / 2, left), W - w - 2);
      let k = rows.findIndex((end) => end < from - 8);
      if (k < 0) k = rows.push(0) - 1;
      rows[k] = from + w; Object.assign(r, {k, from, w, px});
    }
    const top = 8 + rows.length * 15, base = H - 22, y = y0.range([base, top]);
    const grid = svg.append('g');
    for (const t of yt) { grid.append('line').attr('class', t === 0 ? 'td-zero' : 'td-grid').attr('x1', left).attr('x2', W - right).attr('y1', y(t)).attr('y2', y(t)); words(grid, left - 6, y(t) + 4, o.yf(t), 'td-tick', 'end'); }
    const xw = wide(svg, x.ticks(4).map(o.xf)) + 18, xt = o.xt || x.ticks(Math.max(2, Math.floor((W - left - right) / xw)));
    let last = -99;
    for (const t of xt) { const s = o.xf(t), w = wide(svg, [s]), px = Math.min(Math.max(x(t), left + w / 2 - 4), W - w / 2 - 1); if (px - w / 2 < last + 8) continue; words(grid, px, H - 5, s, 'td-tick', 'middle'); last = px + w / 2; }
    const g = svg.append('g');
    o.draw({g, svg, x, y, W, H, left, right, top, base});
    for (const r of refs) svg.append('line').attr('class', 'td-refline').attr('x1', r.px).attr('x2', r.px).attr('y1', 13 + r.k * 15).attr('y2', base).style('stroke', r.color || null);
    for (const r of refs) words(svg, r.from, 10 + r.k * 15, r.name, 'td-ref td-halo');
    if (!o.over) return;
    const cross = svg.append('line').attr('class', 'td-cross').attr('y1', top).attr('y2', base).style('opacity', 0), dots = svg.append('g'), t = tip(el);
    const hide = () => { cross.style('opacity', 0); dots.selectAll('*').remove(); t.hide(); };
    const move = (e) => {
      const [px, py] = d3.pointer(e, svg.node()), hit = o.over(x.invert(Math.min(Math.max(px, left), W - right)));
      if (!hit) return hide();
      const cx = x(hit.at);
      cross.attr('x1', cx).attr('x2', cx).style('opacity', 1);
      dots.selectAll('circle').data(hit.dots || []).join('circle').attr('class', 'td-dot').attr('r', 4.5).attr('cx', cx).attr('cy', (d) => y(d[0])).style('fill', (d) => d[1]);
      t.show(cx, Math.min(py, base), hit.head, hit.rows);
    };
    svg.append('rect').attr('x', left).attr('y', 0).attr('width', Math.max(W - left - right, 0)).attr('height', base).attr('class', 'td-touch').on('pointermove pointerdown', move).on('pointerleave', (e) => { if (e.pointerType === 'mouse') hide(); });
  }
  const nearest = (rows, f, v) => rows.reduce((a, b) => (Math.abs(f(b) - v) < Math.abs(f(a) - v) ? b : a));
  const pad = ([a, b], k, zero) => { if (zero) { a = Math.min(a, 0); b = Math.max(b, 0); } const p = (b - a || Math.abs(b) || 1) * k; return [a - p, b + p]; };
  const line = (g, rows, x, y, fx, fy, color, cls) => g.append('path').attr('class', cls || 'td-line').attr('d', d3.line().defined((r) => fy(r) !== null).x((r) => x(fx(r))).y((r) => y(fy(r)))(rows)).style('stroke', color);

  // ---------------------------------------------------------------- one trade, at other prices and days
  dash.draw('whatif_chart', (el) => {
    const d = need(el, ['whatif_curve', 'whatif']);
    if (!d || !d[1].length) return;
    const [rows, [w]] = d, all = rows.flatMap((r) => [r.now, r.then]);
    plot(el, {H: 300, label: `Profit or loss of the ${w.name} at each stock price`, x: d3.extent(rows, (r) => r.stock), xf: (v) => '$' + v, y: pad(d3.extent(all), 0.08, true), yf: F.signed0, yn: 5,
      refs: [{at: w.stock_now, name: `stock now ${F.price(w.stock_now)}`}, ...(Math.abs(w.stock / w.stock_now - 1) > 0.004 ? [{at: w.stock, name: `your pick ${F.price(w.stock)}`}] : [])],
      draw({g, x, y}) {
        const zone = (f, color) => g.append('path').attr('d', d3.area().x((r) => x(r.stock)).y0(y(0)).y1((r) => y(f(r.then)))(rows)).style('fill', color).style('opacity', 0.14);
        zone((v) => Math.max(v, 0), GOOD); zone((v) => Math.min(v, 0), BAD);
        line(g, rows, x, y, (r) => r.stock, (r) => r.now, MUTED); line(g, rows, x, y, (r) => r.stock, (r) => r.then, LINE);
        g.append('circle').attr('class', 'td-dot').attr('r', 5.5).attr('cx', x(w.stock)).attr('cy', y(w.up_down)).style('fill', LINE);
      },
      over: (v) => { const r = nearest(rows, (q) => q.stock, v); return {at: r.stock, head: `Stock at ${F.usd(r.stock)}`, dots: [[r.now, MUTED], [r.then, LINE]], rows: [[LINE, 'on your day', F.signed(r.then)], [MUTED, 'first chance to sell', F.signed(r.now)]]}; }});
  });
  const greek = (name, field, f, label) => dash.draw(name, (el) => {
    const d = need(el, ['whatif_curve', 'whatif']);
    if (!d || !d[1].length) return;
    const [rows, [w]] = d;
    plot(el, {H: 170, label: `${label} of the ${w.name} at each stock price`, x: d3.extent(rows, (r) => r.stock), xf: (v) => '$' + v, y: pad(d3.extent(rows, (r) => r[field]), 0.1, true), yf: f, yn: 3,
      draw({g, x, y}) { line(g, rows, x, y, (r) => r.stock, (r) => r[field], LINE); g.append('circle').attr('class', 'td-dot').attr('r', 5).attr('cx', x(w.stock)).attr('cy', y(w[field])).style('fill', LINE); },
      over: (v) => { const r = nearest(rows, (q) => q.stock, v); return {at: r.stock, head: `Stock at ${F.usd(r.stock)}`, dots: [[r[field], LINE]], rows: [[LINE, label, F.signed(r[field])]]}; }});
  });
  const cents = (v) => (Math.abs(v) >= 10 || v === 0 ? F.signed0(v) : F.signed(v));
  greek('whatif_delta', 'delta', cents, 'Delta'); greek('whatif_gamma', 'gamma', cents, 'Gamma'); greek('whatif_theta', 'theta', cents, 'Theta');
  dash.draw('whatif_days', (el) => {
    const d = need(el, ['whatif_days', 'whatif']);
    if (!d || !d[1].length) return;
    const [w] = d[1], rows = d[0].map((r) => ({...r, t: Date.parse(r.at)})), now = Date.parse(w.at);
    plot(el, {H: 200, label: `Profit or loss of the ${w.name} day by day if the stock stays put`, time: true, x: d3.extent(rows, (r) => r.t), xf: (t) => D.dayShort(D.ny(+t).day), y: pad(d3.extent(rows, (r) => r.up_down), 0.1, true), yf: F.signed0,
      draw({g, x, y}) { line(g, rows, x, y, (r) => r.t, (r) => r.up_down, LINE); g.append('circle').attr('class', 'td-dot').attr('r', 5).attr('cx', x(now)).attr('cy', y(w.up_down)).style('fill', LINE); },
      over: (v) => { const r = nearest(rows, (q) => q.t, +v); return {at: r.t, head: D.stamp(r.t), dots: [[r.up_down, LINE]], rows: [[LINE, 'the trade', F.signed(r.up_down)], [null, 'theta that day', F.signed(r.theta)]]}; }});
  });

  const results = (name, source, shape) => dash.draw(name, (el) => {
    const only = source === 'results' && !['ok', 'loading'].includes(dash.data(source).status), from = only ? 'trades' : source, d = need(el, [from]); // without Robinhood the closed trades still show
    el.dataset.source = from;
    if (!d) return;
    if (only) { let sum = 0; d[0] = d[0].map((r) => ({...r, name: `${r.name} ${r.what}`, when: r.closed, running: (sum += r.result)})); }
    const rows = d[0].map(shape), tall = el.clientWidth < 60 + rows.length * 48 ? 14 : 0, {svg, W, H} = sheet(el, 230 + tall, 'Result of each trade in dollars, and the running total'), y = d3.scaleLinear().domain(pad(d3.extent(rows.flatMap((r) => [r.result, r.running])), 0.12, true)).range([H - 24 - tall, 14]);
    const left = Math.ceil(wide(svg, y.ticks(4).map(F.signed0))) + 8, x = d3.scaleBand().domain(rows.map((r) => r.id)).range([left, W - 4]).padding(0.3), bw = Math.min(x.bandwidth(), 24), mid = (r) => x(r.id) + x.bandwidth() / 2, t = tip(el);
    for (const v of y.ticks(4)) { svg.append('line').attr('class', v === 0 ? 'td-zero' : 'td-grid').attr('x1', left).attr('x2', W - 4).attr('y1', y(v)).attr('y2', y(v)); words(svg, left - 6, y(v) + 4, F.signed0(v), 'td-tick', 'end'); }
    for (const r of rows) {
      const b = svg.append('path').attr('d', bar(mid(r) - bw / 2, y(0), bw, y(r.result) - y(0), 4)), color = r.result > 0 ? GOOD : BAD;
      if (r.open) b.attr('class', 'td-open').style('stroke', color); else b.style('fill', color).style('opacity', 0.55);
      words(svg, mid(r), H - 7 - (rows.indexOf(r) % 2 ? 0 : tall), r.ticker, 'td-tick', 'middle');
    }
    line(svg, rows, (v) => v, y, mid, (r) => r.running, LINE);
    svg.selectAll('circle').data(rows).join('circle').attr('class', 'td-dot').attr('r', 4.5).attr('cx', mid).attr('cy', (r) => y(r.running)).style('fill', LINE);
    svg.append('rect').attr('class', 'td-touch').attr('x', left).attr('width', W - left).attr('height', H).on('pointermove pointerdown', (e) => { const r = nearest(rows, mid, d3.pointer(e, svg.node())[0]); t.show(mid(r), y(Math.max(r.result, r.running)), r.name, [[r.result > 0 ? GOOD : BAD, r.open ? 'still open, if sold' : `sold ${D.dayShort(r.when)}`, F.signed(r.result)], ...(r.next === null || r.next === undefined ? [] : [[null, 'my estimate at the open', F.signed(r.next)]]), [LINE, 'running total', F.signed(r.running)]]); }).on('pointerleave', (e) => { if (e.pointerType === 'mouse') t.hide(); });
  });
  results('results_chart', 'results', (r) => r);
  results('closed_chart', 'trades', (r) => ({...r, name: `${r.name} ${r.what}`, when: r.closed}));
  function bar(x, y, w, h, r) { // square at the zero line, rounded at the far end
    const q = Math.min(r, w / 2, Math.abs(h)), s = Math.sign(h);
    return h === 0 ? '' : `M${x},${y}V${y + h - s * q}Q${x},${y + h} ${x + q},${y + h}H${x + w - q}Q${x + w},${y + h} ${x + w},${y + h - s * q}V${y}Z`;
  }

  // ---------------------------------------------------------------- SPY gamma, delta and theta
  const source = () => (live('day') ? 'map_live' : 'map_saved');
  const marks = (m) => [{at: m.spot, name: `SPY ${F.price(m.spot)}`}, {at: m.flip, name: `flip ${m.flip === null ? '' : F.price(m.flip)}`}, {at: m.call_wall, name: `call wall ${m.call_wall}`, color: CALL}, {at: m.put_wall, name: `put wall ${m.put_wall}`, color: PUT}];
  dash.draw('gamma_curve', (el) => {
    const s = source(), d = need(el, [s, s + '_curve']);
    el.dataset.source = `${s} ${s}_curve`;
    if (!d || !d[0].length) return;
    const [[m], rows] = d;
    plot(el, {H: 280, label: 'Total gamma of all SPY options at each SPY price', x: d3.extent(rows, (r) => r.price), xf: (v) => String(v), y: pad(d3.extent(rows, (r) => r.gamma), 0.06, true), yf: F.big, refs: marks(m),
      draw({g, x, y}) {
        const zone = (f, color) => g.append('path').attr('d', d3.area().x((r) => x(r.price)).y0(y(0)).y1((r) => y(f(r.gamma)))(rows)).style('fill', color).style('opacity', 0.16);
        zone((v) => Math.max(v, 0), CALL); zone((v) => Math.min(v, 0), PUT); line(g, rows, x, y, (r) => r.price, (r) => r.gamma, LINE);
      },
      over: (v) => { const r = nearest(rows, (q) => q.price, v); return {at: r.price, head: `SPY at ${F.price(r.price)}`, dots: [[r.gamma, LINE]], rows: [[LINE, 'total gamma', F.big(r.gamma)], [null, r.gamma >= 0 ? 'smaller swings likely' : 'bigger swings likely']]}; }});
  });
  const strikes = (name, label, up, down, tall) => dash.draw(name, (el) => { // two bars at every strike
    const s = source(), d = need(el, [s, s + '_strikes']);
    el.dataset.source = `${s} ${s}_strikes`;
    if (!d || !d[0].length) return;
    const [[m], rows] = d, stacked = name === 'theta_strikes', ks = rows.map((r) => r.strike), top = rows.map((r) => (stacked ? up(r) + down(r) : up(r))), low = rows.map((r) => (stacked ? 0 : down(r)));
    plot(el, {H: tall || 240, label: `${label} of SPY calls and puts at each strike`, x: [ks[0] - 0.8, ks[ks.length - 1] + 0.8], xf: (v) => String(v), y: pad([Math.min(...low, 0), Math.max(...top)], 0.05, true).map((v, i) => (stacked && i === 0 ? 0 : v)), yf: F.big,
      refs: name === 'gamma_strikes' ? marks(m) : [{at: m.spot, name: `SPY ${F.price(m.spot)}`}],
      draw({g, x, y}) {
        const w = Math.min(Math.max(x(1) - x(0) - 2, 2), 24);
        for (const r of rows) {
          const a = up(r), b = down(r), at = x(r.strike) - w / 2;
          g.append('path').attr('d', bar(at, y(0), w, y(a) - y(0), stacked && b ? 0 : 3)).style('fill', CALL);
          if (stacked) { if (y(a) - y(a + b) > 2) g.append('path').attr('d', bar(at, y(a) - 1, w, y(a + b) - y(a) + 1, 3)).style('fill', PUT); } else g.append('path').attr('d', bar(at, y(0), w, y(b) - y(0), 3)).style('fill', PUT);
        }
        if (name === 'gamma_strikes') { // the walls are read from calls and puts together
          line(g, rows, x, y, (r) => r.strike, (r) => up(r) + down(r), 'var(--color-fg)', 'td-line td-thin');
          for (const k of [m.call_wall, m.put_wall]) { const r = rows.find((q) => q.strike === k); if (r) g.append('circle').attr('class', 'td-dot').attr('r', 5).attr('cx', x(k)).attr('cy', y(up(r) + down(r))).style('fill', 'var(--color-fg)'); }
        }
      },
      over: (v) => { const r = nearest(rows, (q) => q.strike, v), a = up(r), b = down(r); return {at: r.strike, head: `Strike ${r.strike}`, rows: [[CALL, 'calls', F.big(a)], [PUT, 'puts', F.big(b)], [null, 'together', F.big(a + b)]]}; }});
  });
  strikes('gamma_strikes', 'Gamma', (r) => r.call_gamma, (r) => r.put_gamma, 280);
  strikes('delta_strikes', 'Delta', (r) => r.call_delta, (r) => r.put_delta);
  strikes('theta_strikes', 'Theta', (r) => Math.abs(r.call_theta), (r) => Math.abs(r.put_theta));

  // ---------------------------------------------------------------- morning balance prices
  const SHORT = {close: 'yest. close', ymid: 'yest. middle', pmid: 'pre-mkt middle', open: 'open', vwap: 'average paid', tmid: 'today middle', flip: 'gamma flip', callwall: 'call wall', putwall: 'put wall', pain: 'max pain'};
  window.deskShort = SHORT;
  dash.draw('morning_path', (el) => {
    const now = live('mday'), ids = now ? ['path_live', 'levels_live'] : ['path_saved', 'levels_saved'], d = need(el, ids);
    el.dataset.source = ids.join(' ') + (now ? ' levels_live_options' : '');
    if (!d || !d[0].length) return;
    const more = now && dash.data('levels_live_options').status === 'ok' ? dash.data('levels_live_options').data : [], day = d[0][0].day, asof = now ? null : (dash.data('map_days').data || []).find((m) => m.day === day);
    const rows = d[0].map((r) => ({...r, x: Date.parse(r.t) + 300e3})), prices = d3.extent(rows.flatMap((r) => [r.low, r.high])), span = Math.max(prices[1] - prices[0], prices[0] * 0.004), lv = [...d[1], ...more], near = lv.filter((l) => l.price > prices[0] - span * 0.8 && l.price < prices[1] + span * 0.8);
    const y = pad(d3.extent([...prices, ...near.map((l) => l.price)]), 0.05), probe = sheet(el, 10, ''), slim = probe.W < 520, tag = (l) => (slim ? SHORT[l.key] : `${SHORT[l.key]} ${F.price(l.price)}`), names = near.map(tag), right = Math.ceil(wide(probe.svg, names, 'td-ref')) + 22;
    plot(el, {H: 340, right, time: true, label: `SPY every 5 minutes on ${D.dayName(day)} with the balance prices`, x: [D.at(day, slim ? 7 : 4, 0), Math.max(rows[rows.length - 1].x, D.at(day, 10, 30))], xf: (t) => D.clock(+t).replace(':00', ''), y, yf: (v) => v.toFixed(y[1] - y[0] < 4 ? 1 : 0), yn: 5,
      refs: [{at: D.at(day, 9, 30), name: 'market opens'}, ...(asof ? [{at: Date.parse(asof.asof), name: 'levels taken'}] : [])],
      draw({g, x, y: py, W, base, top}) {
        const sorted = near.map((l) => ({...l, py: py(l.price)})).sort((a, b) => a.py - b.py), gap = 13;
        sorted.forEach((l, i) => { l.ly = i ? Math.max(l.py, sorted[i - 1].ly + gap) : Math.max(l.py, top); });
        for (let i = sorted.length - 1, floor = base; i >= 0; i--) { sorted[i].ly = Math.min(sorted[i].ly, floor); floor = sorted[i].ly - gap; }
        for (const l of sorted) {
          g.append('line').attr('class', l.kind === 'options' ? 'td-level td-level-o' : 'td-level').attr('x1', x.range()[0]).attr('x2', x.range()[1]).attr('y1', l.py).attr('y2', l.py);
          g.append('path').attr('class', 'td-lead-line').attr('d', `M${x.range()[1]},${l.py}L${x.range()[1] + 14},${l.ly}`);
          words(g, x.range()[1] + 17, l.ly + 4, tag(l), 'td-ref');
        }
        const pre = rows.filter((r) => r.session === 'pre' && r.x >= +x.domain()[0]), reg = rows.filter((r) => r.session === 'reg');
        line(g, pre.concat(reg.slice(0, 1)), x, py, (r) => r.x, (r) => r.price, MUTED); line(g, reg, x, py, (r) => r.x, (r) => r.average_paid, C[2], 'td-line td-thin'); line(g, reg, x, py, (r) => r.x, (r) => r.price, LINE);
      },
      over: (v) => { const r = nearest(rows, (q) => q.x, +v), l = lv.length ? nearest(lv, (q) => q.price, r.price) : null; return {at: r.x, head: `${D.clock(r.x)} ET`, dots: [[r.price, r.session === 'pre' ? MUTED : LINE]], rows: [[r.session === 'pre' ? MUTED : LINE, 'SPY', F.price(r.price)], ...(r.average_paid ? [[C[2], 'average paid', F.price(r.average_paid)]] : []), ...(l ? [[null, `nearest: ${SHORT[l.key]}`, F.price(l.price)]] : [])]}; }});
  });
  dash.draw('balance_chart', (el) => { // two dots a row: came back, and went the same distance the other way
    const d = need(el, ['balance']);
    if (!d) return;
    const rows = d[0], groups = d3.groups(rows, (r) => r.name), rowH = 20, {svg, W, H} = sheet(el, groups.length * (22 + 3 * rowH + 10) + 22, 'How often SPY came back to each level, against how often it went as far the other way'), left = Math.ceil(wide(svg, rows.map((r) => r.period))) + 14, x = d3.scaleLinear().domain([35, 82]).range([left, W - 58]), t = tip(el);
    for (const v of [40, 50, 60, 70, 80]) { svg.append('line').attr('class', 'td-grid').attr('x1', x(v)).attr('x2', x(v)).attr('y1', 16).attr('y2', H - 20); words(svg, x(v), H - 5, v + '%', 'td-tick', 'middle'); }
    let y = 0;
    for (const [name, list] of groups) {
      words(svg, 0, y + 14, name, 'td-row'); y += 22;
      for (const r of list) {
        const cy = y + rowH / 2;
        words(svg, 4, cy + 4, r.period, 'td-tick');
        svg.append('line').attr('class', 'td-link').attr('x1', x(r.other_way)).attr('x2', x(r.came_back)).attr('y1', cy).attr('y2', cy);
        svg.append('circle').attr('class', 'td-dot').attr('r', 5).attr('cx', x(r.other_way)).attr('cy', cy).style('fill', MUTED);
        svg.append('circle').attr('class', 'td-dot').attr('r', 5).attr('cx', x(r.came_back)).attr('cy', cy).style('fill', LINE);
        words(svg, W - 2, cy + 4, `${r.difference > 0 ? '+' : '-'}${Math.abs(r.difference).toFixed(2)}`, 'td-ref', 'end');
        svg.append('rect').attr('class', 'td-touch').attr('x', 0).attr('width', W).attr('y', y).attr('height', rowH).on('pointermove pointerdown', () => t.show(x(Math.max(r.came_back, r.other_way)), cy, `${r.name}, ${r.period}`, [[LINE, 'came back', r.came_back.toFixed(1) + '%'], [MUTED, 'went as far away', r.other_way.toFixed(1) + '%'], [null, 'days', F.int(r.days)], [null, 'score, 3.0 needed', r.score.toFixed(1)], [null, 'average move', F.change2(r.average_move)]])).on('pointerleave', (e) => { if (e.pointerType === 'mouse') t.hide(); });
        y += rowH;
      }
      y += 10;
    }
  });

  // ---------------------------------------------------------------- every tested version as one dot
  dash.draw('tests_chart', (el) => {
    const d = need(el, ['tests', 'test_kinds']);
    if (!d) return;
    const BAR = window.ui.BAR, picked = dash.params().kind, kinds = [...d[1]].sort((a, b) => b.versions - a.versions), rowH = 40, {svg, W, H} = sheet(el, kinds.length * rowH + 40, 'Every tested version by its score. The bar to clear is 3.0'), x = d3.scaleLinear().domain([-8, 8]).range([10, W - 10]).clamp(true), dots = [], t = tip(el);
    for (const v of [-8, -4, 0, 4, 8]) { svg.append('line').attr('class', v ? 'td-grid' : 'td-zero').attr('x1', x(v)).attr('x2', x(v)).attr('y1', 18).attr('y2', H - 20); words(svg, x(v), H - 5, v === 8 ? '8+' : v === -8 ? '-8 or less' : String(v), 'td-tick', v === -8 ? 'start' : v === 8 ? 'end' : 'middle'); }
    svg.append('line').attr('class', 'td-refline').attr('x1', x(BAR)).attr('x2', x(BAR)).attr('y1', 14).attr('y2', H - 20); words(svg, x(BAR), 10, `has to clear ${BAR.toFixed(1)}`, 'td-ref', 'middle');
    kinds.forEach((k, i) => {
      const y = 18 + i * rowH, on = k.kind === picked;
      svg.append('rect').attr('class', on ? 'td-band td-band-on' : 'td-band').attr('x', 0).attr('width', W).attr('y', y + 1).attr('height', rowH - 2).attr('rx', 6);
      words(svg, 8, y + 13, k.name, on ? 'td-row td-row-on' : 'td-row'); words(svg, W - 8, y + 13, `${k.versions} tested`, 'td-tick', 'end');
      d[0].filter((r) => r.kind === k.kind && r.score !== null).forEach((r, j) => dots.push({r, k, cx: x(r.score), cy: y + 27 + ((j * 7) % 11) - 5, over: r.score >= BAR}));
    });
    svg.append('g').selectAll('circle').data(dots).join('circle').attr('r', (p) => (p.over ? 4.5 : 3)).attr('cx', (p) => p.cx).attr('cy', (p) => p.cy).attr('class', (p) => (p.over ? 'td-dot' : 'td-speck')).style('fill', (p) => (p.over ? C[1] : LINE));
    const ring = svg.append('circle').attr('class', 'td-ring').attr('r', 7).style('opacity', 0);
    const find = (e) => { const [px, py] = d3.pointer(e, svg.node()), best = nearest(dots, (p) => Math.hypot(p.cx - px, p.cy - py), 0); return Math.hypot(best.cx - px, best.cy - py) < 26 ? best : null; };
    svg.append('rect').attr('class', 'td-touch').attr('width', W).attr('height', H).on('pointermove pointerdown', (e) => {
      const p = find(e);
      if (!p) { ring.style('opacity', 0); return t.hide(); }
      ring.attr('cx', p.cx).attr('cy', p.cy).style('opacity', 1);
      t.show(p.cx, p.cy, p.r.rule, [[null, 'score', p.r.score.toFixed(1)], ...(p.r.tried ? [[null, 'tried', p.r.tried]] : []), ...(p.r.average ? [[null, p.r.average]] : []), ...(p.r.why ? [[null, p.r.why]] : [])]);
    }).on('pointerleave', (e) => { if (e.pointerType === 'mouse') { ring.style('opacity', 0); t.hide(); } }).on('click', (e) => { const i = Math.floor((d3.pointer(e, svg.node())[1] - 18) / rowH); if (kinds[i]) dash.setParams({kind: kinds[i].kind}); });
  });
})();
