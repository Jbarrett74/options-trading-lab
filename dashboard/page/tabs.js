// Tabs, controls, cards and lists.
(function () {
  const D = window.desk, {F, say, need, make, tone, put, fill, copy, states, switches, first, live, LIMIT, EACH, BAR} = window.ui;
  const all = (q, f) => document.querySelectorAll(q).forEach(f), P = () => dash.params(), W = (o) => Object.entries(o).map(([k, v]) => `${k}=${encodeURIComponent(v)}`).join('&');
  const SWATCH = {calls: dash.colors[0], puts: dash.colors[1], third: dash.colors[2]};
  all('.td', (el) => { for (const k in SWATCH) el.style.setProperty(`--td-${k}`, SWATCH[k]); });
  all('.td [data-draw]', (el) => { if (!['TBODY', 'SELECT'].includes(el.tagName) && el.dataset.draw !== 'const') el.classList.add('dash-skeleton'); });

  const aria = (el, name, on) => { if (el.getAttribute(name) !== String(on)) el.setAttribute(name, String(on)); };

  // ---------------------------------------------------------------- tabs
  const tabs = [...document.querySelectorAll('.td-page')].map((s) => s.id);
  function open(id, link) {
    const to = tabs.includes(id) ? id : tabs[0];
    all('.td-page', (s) => { if (s.hidden !== (s.id !== to)) s.hidden = s.id !== to; });
    all('.td-tab', (b) => aria(b, 'aria-selected', b.dataset.tab === to));
    switches(); controls();
    if (link) dash.setLink(to);
  }
  all('.td [data-tab], .td [data-go]', (b) => b.addEventListener('click', () => { open(b.dataset.tab || b.dataset.go, true); if (b.dataset.go) all('.td-tabs', (n) => n.scrollIntoView({block: 'nearest'})); }));
  window.addEventListener('hashchange', () => { const id = location.hash.slice(1); if (tabs.includes(id)) open(id); });
  let was = null;
  window.addEventListener('beforeprint', () => { was = was || tabs.find((id) => !document.getElementById(id)?.hidden); all('.td-page', (s) => { s.hidden = false; }); switches(); });
  window.addEventListener('afterprint', () => { if (was) open(was); was = null; });

  // ---------------------------------------------------------------- controls
  function controls() {
    const p = P();
    all('.td [data-set]', (b) => aria(b, 'aria-pressed', String(p[b.dataset.set]) === b.dataset.value));
    all('.td input[data-param]', (i) => { const v = String(p[i.dataset.param] || 0); if (document.activeElement !== i && i.value !== v) i.value = v; });
  }
  all('.td [data-set]', (b) => b.addEventListener('click', () => dash.setParams({[b.dataset.set]: Number(b.dataset.value)})));
  all('.td [data-reset]', (b) => b.addEventListener('click', () => { all('.td input[data-param]', (i) => { i.value = 0; i.blur(); }); dash.setParams({move: 0, when: 0, swing: 0}); }));
  all('.td [data-refresh]', (b) => b.addEventListener('click', () => b.dataset.refresh.split(' ').forEach((id) => dash.refresh(id))));
  let wanted = null; // the slider moves many times a second, the page follows at most fifteen times
  all('.td input[data-param]', (i) => i.addEventListener('input', () => {
    if (!wanted) setTimeout(() => { const w = wanted; wanted = null; dash.setParams(w); }, 66);
    wanted = {...wanted, [i.dataset.param]: Number(i.value)};
  }));

  // ---------------------------------------------------------------- which sentence is true
  const map = () => first(live('day') ? 'map_live' : 'map_saved'), where = (param) => (live(param) ? 'live' : P()[param] === 'now' ? 'instead' : 'saved');
  Object.assign(states, {
    trades: () => { const s = first('open_sum'); return s && (s.trades > 1 ? 'some' : s.trades ? 'one' : 'none'); },
    link: () => { const s = dash.data('open_trades').status; return s === 'ok' || s === 'loading' ? s : s === 'error' ? 'error' : 'wait'; },
    market: () => { const s = first('open_sum'); return s && s.trades ? (s.shut ? 'shut' : 'open') : null; },
    limit: () => { const s = first('open_sum'); return s && (s.at_risk > LIMIT ? 'over' : 'under'); },
    passed: () => { const s = first('tests_sum'); return s && (s.passed ? 'some' : 'none'); },
    running: () => { const s = first('log_total'); return s && (s.running ? 'yes' : 'no'); },
    order: () => { const w = first('whatif'); return w && (w.order_price === null ? 'none' : w.sold ? 'filled' : w.order_at === null ? 'never' : 'price'); },
    even: () => { const w = first('whatif'); return w && (w.even_at === null ? 'never' : 'price'); },
    mood: () => { const m = map(); return m && m.mood; },
    flip: () => { const m = map(); return !m ? 'near' : m.flip === null ? 'none' : m.flip < m.low_strike || m.flip > m.high_strike ? 'far' : 'near'; },
    day: () => where('day'),
    filled: () => { const m = map(); return m && (m.filled ? 'some' : 'none'); },
    mday: () => where('mday'),
    score: () => { const s = first('tests_sum'); return s && (s.no_score ? 'some' : 'none'); },
  });
  dash.onData(() => { switches(); controls(); });
  dash.draw('const', (el) => { el.textContent = say(window.ui[el.dataset.name], el.dataset.fmt); });

  // ---------------------------------------------------------------- now
  dash.draw('risk_meter', (el) => {
    const d = need(el, ['open_sum']);
    if (!d && dash.data('open_sum').status !== 'loading') el.replaceChildren(); // the number above it already says why
    if (!d || !d[0].length) return;
    const risk = d[0][0].at_risk, top = Math.max(risk, LIMIT) * 1.02, track = make('div', 'td-track'), part = (from, to, cls) => { const i = make('i', cls); i.style.left = `${100 * from / top}%`; i.style.width = `${100 * Math.max(to - from, 0) / top}%`; track.append(i); };
    part(0, Math.min(risk, LIMIT), 'td-fill'); part(LIMIT, Math.max(risk, LIMIT), 'td-fill td-fill-over'); part(LIMIT, LIMIT * 1.008, 'td-tick-mark');
    el.replaceChildren(track);
  });
  const verdict = (r) => { const node = fill(copy('verdict'), r, 'verdicts', W({id: r.id})); node.querySelectorAll('[data-sure]').forEach((e) => { e.textContent = r.sure; e.className = `td-pill td-sure-${String(r.sure).toLowerCase()}`; }); return node; };
  dash.draw('verdicts', (el) => { const d = need(el, ['verdicts']); if (d) el.replaceChildren(...[...d[0]].sort((a, b) => a.place - b.place).map(verdict)); });
  dash.draw('verdict', (el) => { const d = need(el, ['verdicts']), r = d && d[0].find((v) => v.id === el.dataset.part); if (d) el.replaceChildren(...(r ? [verdict(r)] : [])); });

  // ---------------------------------------------------------------- my trades
  dash.draw('trade_cards', (el) => {
    const d = need(el, ['positions', 'verdicts']);
    if (!d) return;
    el.replaceChildren(...d[0].map((r) => {
      const where = W({key: r.key}), node = fill(copy('trade'), r, 'positions', where), v = d[1].find((x) => x.trade === r.key);
      node.querySelectorAll('[data-slot="verdict"]').forEach((s) => s.replaceChildren(...(v ? [verdict(v)] : [])));
      return node;
    }));
  });
  dash.draw('whatif_pick', (el) => {
    const d = need(el, ['positions', 'whatif']);
    if (!d) return;
    const on = d[1].length ? d[1][0].key : null;
    el.replaceChildren(...d[0].map((r) => { const b = make('button', 'td-chip', r.name); b.type = 'button'; b.setAttribute('aria-pressed', String(r.key === on)); b.onclick = () => dash.setParams({trade: r.key, move: 0, when: 0, swing: 0}); return b; }));
  });

  // ---------------------------------------------------------------- pickers whose choices come from data
  const choose = (name, source, param, options) => dash.draw(name, (el) => {
    const d = dash.data(source), list = options(d.status === 'ok' ? d.data : []);
    el.replaceChildren(...list.map(([value, text]) => new Option(text, value)));
    el.value = String(P()[param]);
    el.onchange = () => dash.setParams({[param]: el.value});
  });
  choose('day_pick', 'map_days', 'day', (r) => [['now', 'Now, live from Robinhood'], ...r.map((m) => [m.day, `Morning of ${D.dayName(m.day)}`])]);
  choose('mday_pick', 'map_days', 'mday', (r) => [['now', 'Newest session, live'], ...r.map((m) => [m.day, `Morning of ${D.dayName(m.day)}`])]);
  choose('kind_pick', 'test_kinds', 'kind', (r) => r.map((k) => [k.kind, `${k.name} (${k.versions})`]));

  // ---------------------------------------------------------------- SPY strikes and morning levels
  dash.draw('strike_table', (el) => {
    const s = live('day') ? 'map_live_strikes' : 'map_saved_strikes', d = need(el, [s]);
    if (!d) return;
    const t = copy('strikes'), heads = [...t.querySelectorAll('th[data-field]')], body = t.querySelector('tbody');
    t.querySelectorAll('table').forEach((x) => { x.dataset.source = s; });
    for (const r of [...d[0]].reverse()) { const tr = make('tr'); tr.dataset.key = r.strike; for (const h of heads) tr.append(make('td', '', say(r[h.dataset.field], h.dataset.fmt))); body.append(tr); }
    el.replaceChildren(t);
  });
  dash.draw('levels_table', (el) => {
    const now = live('mday'), d = need(el, now ? ['levels_live'] : ['levels_saved']);
    if (!d) return;
    const o = now ? dash.data('levels_live_options') : {status: 'ok', data: []}, rows = [...d[0].map((r) => [r, now ? 'levels_live' : 'levels_saved']), ...(o.status === 'ok' ? o.data : []).map((r) => [r, 'levels_live_options'])].sort((a, b) => b[0].price - a[0].price);
    const t = copy('levels'), body = t.querySelector('tbody'), cell = (tr, text, r, s, field) => { const td = make('td', '', text); if (field) { td.dataset.source = s; td.dataset.field = field; td.dataset.where = W({key: r.key}); } tr.append(td); };
    const path = now ? dash.data('path_live') : null, end = path && path.status === 'ok' && path.data.length ? Date.parse(path.data[path.data.length - 1].t) + 300e3 : null;
    let spot = false;
    const here = () => { spot = true; const at = d[0].length ? d[0][0].price - d[0][0].away : null, tr = make('tr', 'td-here'); cell(tr, now && end ? `SPY, ${D.dayShort(D.ny(end).day)} at ${D.clock(end)}` : 'SPY when the levels were taken'); cell(tr, say(at, 'price')); cell(tr, ''); cell(tr, ''); body.append(tr); };
    for (const [r, s] of rows) {
      if (!spot && r.away < 0) here();
      const tr = make('tr');
      cell(tr, r.level, r, s, 'level'); cell(tr, F.price(r.price), r, s, 'price'); cell(tr, F.away(r.away), r, s, 'away');
      cell(tr, r.touched === null || r.touched === undefined ? '' : r.touched ? `yes, ${D.clock(Date.parse(r.touched_at))}` : 'no');
      body.append(tr);
    }
    if (!spot && rows.length) here();
    if (now && o.status !== 'ok') { const td = make('td', 'td-note', o.status === 'loading' ? 'The four option levels are still loading' : 'The four option levels did not load'); td.colSpan = 4; const tr = make('tr'); tr.append(td); body.append(tr); }
    el.replaceChildren(t);
  });
  dash.draw('mornings_table', (el) => { // levels down the side, mornings across, a full dot where SPY went back to the level
    const d = need(el, ['mornings_grid', 'grid_sum']);
    if (!d) return;
    const days = [...new Set(d[0].map((g) => g.day))].sort(), t = make('table', 'td-table td-grid-table'), head = t.createTHead().insertRow(), body = t.createTBody();
    head.append(make('th', '', 'Level'), make('th', 'td-n', 'Reached'), ...days.map((x) => make('th', 'td-n', D.dayShort(x))));
    for (const s of [...d[1]].sort((a, b) => b.reached / b.mornings - a.reached / a.mornings)) {
      const tr = body.insertRow();
      tr.append(make('td', 'td-nowrap', window.deskShort[s.key]), make('td', 'td-n', `${s.reached} of ${s.mornings}`));
      for (const day of days) {
        const g = d[0].find((x) => x.day === day && x.key === s.key), td = make('td', 'td-n');
        if (g) { const i = make('i', g.touched ? 'td-hit' : 'td-miss'); i.setAttribute('role', 'img'); i.setAttribute('aria-label', g.touched ? 'reached' : 'not reached'); td.append(i); }
        tr.append(td);
      }
    }
    el.replaceChildren(t);
  });

  // ---------------------------------------------------------------- tests
  dash.draw('kind', (el) => {
    const d = need(el, ['test_kinds']), k = P().kind;
    if (d) put(el, d[0].find((r) => r.kind === k), el.dataset.field, el.dataset.fmt, 'test_kinds', W({kind: k}));
  });

  // ---------------------------------------------------------------- what Claude did
  const ENDS = {mistake: 'Caught a mistake of mine', no_edge: 'Tested, no edge', data: 'Data and tools', research: 'Research', confirmed: 'Checked, it was right', stopped: 'Stopped or failed', built: 'Built'};
  const entry = (r) => {
    const node = fill(copy('entry'), {...r, found: r.found || (r.status === 'running' ? 'Working on it' : 'Nothing written down')}, 'log', W({id: r.id}));
    node.classList.toggle('td-running', r.status === 'running');
    node.querySelectorAll('[data-steps]').forEach((e) => { e.textContent = r.steps === 1 ? ', 1 step' : `, ${F.int(r.steps || 0)} steps`; e.hidden = !r.steps; });
    node.querySelectorAll('[data-end]').forEach((e) => { e.textContent = r.status === 'running' ? 'Running now' : ENDS[r.outcome] || r.outcome; e.className = `td-pill td-end-${r.status === 'running' ? 'running' : r.outcome}`; });
    return node;
  };
  const ordered = (rows) => [...rows].sort((a, b) => (b.status === 'running') - (a.status === 'running') || (a.at < b.at ? 1 : -1));
  dash.draw('feed', (el) => { const d = need(el, ['log']); if (d) el.replaceChildren(...ordered(d[0]).slice(0, 4).map(entry)); });
  let shown = 15;
  dash.draw('agent_list', (el) => {
    const d = need(el, ['log']);
    if (!d) return;
    const o = P().outcome, rows = ordered(d[0]).filter((r) => !o || r.outcome === o), more = make('button', 'td-chip', `Show ${Math.min(rows.length - shown, 25)} more`);
    more.type = 'button'; more.onclick = () => { shown += 25; dash.draw('agent_list'); };
    el.replaceChildren(...rows.slice(0, shown).map(entry), ...(rows.length > shown ? [more] : []));
  });
  dash.draw('outcomes', (el) => {
    const d = need(el, ['log_sum']);
    if (!d) return;
    const on = P().outcome, top = Math.max(...d[0].map((r) => r.runs), 1);
    el.replaceChildren(...d[0].filter((r) => r.runs).map((r) => {
      const b = make('button', 'td-bar'), fillBar = make('i', `td-bar-fill td-end-${r.outcome}`), n = make('b', '', String(r.runs));
      b.type = 'button'; b.setAttribute('aria-pressed', String(on === r.outcome)); fillBar.style.width = `${100 * r.runs / top}%`;
      n.dataset.source = 'log_sum'; n.dataset.field = 'runs'; n.dataset.where = W({outcome: r.outcome});
      b.append(make('span', '', ENDS[r.outcome]), n, fillBar);
      b.onclick = () => { shown = 15; dash.setParams({outcome: on === r.outcome ? null : r.outcome}); };
      return b;
    }));
  });

  open(location.hash.slice(1));
})();
