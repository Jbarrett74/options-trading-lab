// Runs the page's arithmetic on the saved mornings and compares it with desk/lab/gamma/log.csv, which gamma_check.py wrote.
//     node dashboard/check_math.js
const fs = require('fs'), path = require('path'), root = path.dirname(__dirname);
require('./page/math.js');
const D = globalThis.desk, read = (f) => JSON.parse(fs.readFileSync(path.join(root, 'dashboard/data', f + '.json'))).rows;
const lines = fs.readFileSync(path.join(root, 'desk/lab/gamma/log.csv'), 'utf8').trim().split('\n'), head = lines[0].split(',');
const log = lines.slice(1).map((l) => Object.fromEntries(l.split(',').map((v, i) => [head[i], v]))).filter((r) => r.ticker === 'SPY' && r.event === 'map_am');
const rows = read('spy_mornings');
let bad = 0;
for (const r of log) {
  const q = rows.filter((x) => x.day === r.date), t0 = Date.now(), m = D.map(q, +r.spot, Date.parse(q[0].asof));
  const got = {net: Math.round(m.net), flip: m.flip === null ? '' : m.flip.toFixed(2), call: m.call_wall, put: m.put_wall, n: m.contracts}, want = {net: +r.net_gex, flip: r.flip_scenario === '' ? '' : (+r.flip_scenario).toFixed(2), call: +r.call_wall, put: +r.put_wall, n: +r.n_contracts};
  const ok = Math.abs(got.net - want.net) <= Math.abs(want.net) * 1e-6 && got.flip === want.flip && got.call === want.call && got.put === want.put && got.n === want.n;
  if (!ok) bad++;
  console.log(r.date, ok ? 'same' : 'DIFFERENT', JSON.stringify(got), ok ? '' : JSON.stringify(want), 'max pain', m.max_pain, `${Date.now() - t0} ms`);
}
console.log(bad ? `${bad} mornings differ` : `${log.length} mornings, all the same as the log`);
process.exitCode = bad ? 1 : 0;
