// Small helpers every tab uses: how numbers are written, waiting and failed states, values, tables and switches.
(function () {
  const D = window.desk, fixed = (x, d) => Math.abs(x).toLocaleString('en-US', {minimumFractionDigits: d, maximumFractionDigits: d});
  const minus = (x, d) => (Number(Math.abs(x).toFixed(d)) === 0 ? '' : x < 0 ? '-' : ''), plus = (x, d) => (Number(Math.abs(x).toFixed(d)) === 0 ? '' : x < 0 ? '-' : '+');
  const short = (x) => { const a = Math.abs(x); for (const [k, s] of [[1e12, 'T'], [1e9, 'B'], [1e6, 'M'], [1e3, 'K']]) if (a >= k * 0.9995) return (a / k).toFixed(a / k >= 99.95 ? 0 : 1) + s; return a.toFixed(0); };
  const nyDay = (x) => (String(x).includes('T') ? D.ny(Date.parse(x)).day : String(x).slice(0, 10)); // a time belongs to the day in New York
  const F = {
    usd: (x) => minus(x, 2) + '$' + fixed(x, 2), usd0: (x) => minus(x, 0) + '$' + fixed(x, 0), signed: (x) => plus(x, 2) + '$' + fixed(x, 2), signed0: (x) => plus(x, 0) + '$' + fixed(x, 0),
    big: (x) => (x < 0 ? '-$' : '$') + short(x), int: (x) => minus(x, 0) + fixed(x, 0), price: (x) => fixed(x, 2), num: (x) => minus(x, 2) + fixed(x, 2),
    pct: (x) => minus(x, 0) + fixed(x, 0) + '%', pct1: (x) => minus(x, 1) + fixed(x, 1) + '%', change: (x) => plus(x, 1) + fixed(x, 1) + '%', change2: (x) => plus(x, 2) + fixed(x, 2) + '%', away: (x) => plus(x, 2) + fixed(x, 2),
    day: (x) => D.dayName(nyDay(x)), date: (x) => D.dayShort(nyDay(x)), stamp: (x) => D.stamp(Date.parse(x)), clock: (x) => D.clock(Date.parse(x)) + ' ET', text: (x) => String(x),
  };
  const say = (x, f) => (x === null || x === undefined || x === '' ? 'none' : (F[f] || F.text)(x));

  function need(el, ids) { // the rows of each source, or null while one is missing. Then the element says so itself
    const got = ids.map((i) => dash.data(i)), bad = got.find((g) => g.status !== 'ok');
    el.classList.toggle('dash-skeleton', Boolean(bad) && bad.status === 'loading' && !['TBODY', 'SELECT'].includes(el.tagName));
    if (!bad) return got.map((g) => g.data);
    el.replaceChildren();
    if (bad.status !== 'loading') {
      const failed = bad.status === 'error', text = el.matches('b, span') ? '...' : el.matches('.td-big, .td-mid') ? (failed ? 'No answer' : 'Waiting') : failed ? 'Did not load' : 'Waiting for Robinhood';
      if (el.tagName === 'TBODY') el.insertRow().insertCell().textContent = text; else if (el.tagName !== 'SELECT') el.textContent = text;
    }
    return null;
  }
  const make = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
  const pick = (rows, where) => rows.find((r) => where.split('&').every((w) => { const [k, v] = w.split('=').map(decodeURIComponent); return String(r[k]) === v; }));
  const tone = (el, x) => { el.classList.toggle('td-good', x > 0); el.classList.toggle('td-bad', x < 0); };

  function put(el, row, field, f, source, where) { // one value with its mark
    el.textContent = say(row ? row[field] : null, f);
    if ('tone' in el.dataset) tone(el, row ? row[field] : 0);
    if (source) { el.dataset.source = source; el.dataset.field = field; if (where) el.dataset.where = where; else el.dataset.row = '0'; }
  }
  // any single value on the page: <b data-draw="v" data-source data-field data-row or data-where data-fmt>
  dash.draw('v', (el) => {
    const d = need(el, [el.dataset.source]);
    if (d) put(el, el.dataset.where ? pick(d[0], el.dataset.where) : d[0][+el.dataset.row || 0], el.dataset.field, el.dataset.fmt);
  });
  // one that comes from the live pull or from a saved morning, whichever is picked
  dash.draw('m', (el) => {
    const s = live('day') ? 'map_live' : 'map_saved', d = need(el, [s]);
    if (d) put(el, d[0][0], el.dataset.field, el.dataset.fmt, s);
  });
  function fill(node, row, source, where) { // a copy of a template with every value and its mark
    for (const el of node.querySelectorAll('[data-f]')) { const [field, f] = el.dataset.f.split(':'); put(el, row, field, f, source, where); }
    for (const el of node.querySelectorAll('[data-if]')) el.hidden = !row[el.dataset.if];
    return node;
  }
  const copy = (name) => document.querySelector(`template[data-name="${name}"]`)?.content.firstElementChild.cloneNode(true) || make('div');

  dash.draw('rows', (el) => { // the body of any table. Its columns are the data-field of the headings
    const table = el.closest('table'), d = need(el, [table.dataset.source]);
    if (!d) return;
    const key = table.dataset.rowKey, heads = [...table.querySelectorAll('th[data-field]')];
    el.replaceChildren(...d[0].map((r) => {
      const tr = make('tr');
      tr.dataset.key = r[key];
      for (const h of heads) {
        const td = make('td', h.className, say(r[h.dataset.field], h.dataset.fmt));
        td.dataset.label = h.textContent; // on a phone the row is stacked and the heading stands beside its value
        if ('tone' in h.dataset) tone(td, r[h.dataset.field]);
        if (r[h.dataset.field] === null || r[h.dataset.field] === undefined) td.textContent = h.dataset.none || '';
        tr.append(td);
      }
      return tr;
    }));
    if (!d[0].length) { const c = el.insertRow().insertCell(); c.colSpan = heads.length; c.textContent = table.dataset.empty || 'Nothing here yet'; }
  });

  // sentences the data picks between. All of them are in the HTML, hidden, with data-on (which question) and data-is (which answers)
  const states = {};
  function switches() {
    const seen = {};
    for (const el of document.querySelectorAll('.td [data-on]')) {
      if (el.closest('section[hidden]')) continue;
      const q = el.dataset.on;
      if (!(q in seen)) seen[q] = states[q] ? states[q]() : null;
      const hide = !el.dataset.is.split(' ').includes(String(seen[q]));
      if (el.hidden !== hide) el.hidden = hide; // writing the same value again would wake the page for nothing
    }
  }
  const live = (param) => dash.params()[param] === 'now' && ['ok', 'loading'].includes(dash.data(param === 'day' ? 'spy_now' : 'spy_today').status); // else the page shows a saved morning
  const first = (id) => { const d = dash.data(id); return d.status === 'ok' && d.data.length ? d.data[0] : null; };

  function tip(box) { // one small box that follows the finger or the mouse, kept inside the chart
    const t = d3.select(box).append('div').attr('class', 'td-tip').style('opacity', 0);
    return {
      hide: () => t.style('opacity', 0),
      show(x, y, head, rows) {
        t.selectAll('*').remove();
        t.append('b').text(head);
        for (const [color, label, value] of rows) { const r = t.append('span').attr('class', 'td-tip-row'); if (color) r.append('i').attr('class', 'td-sw').style('background', color); r.append('span').text(label); if (value !== undefined) r.append('strong').text(value); }
        const w = t.node().offsetWidth, h = t.node().offsetHeight, W = box.clientWidth;
        t.style('left', `${Math.min(Math.max(x + (x > W / 2 ? -w - 12 : 12), 0), Math.max(W - w, 0))}px`).style('top', `${Math.max(y - h - 8, 0)}px`).style('opacity', 1);
      },
    };
  }
  window.ui = {F, say, need, make, pick, tone, put, fill, copy, states, switches, first, live, tip, LIMIT: 200, EACH: 60, BAR: 3};
})();
