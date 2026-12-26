// Checks the divider chain's behavioural model exactly as the page runs it: the text between /*MMD-BEGIN and
// /*MMD-END*/ in template.html (written by the AI, 2026-12-23).
//   node docs/explainer/test_divider.mjs              all checks, then a mutation run that must fail
// Checks: for every N of the 6-cell chain (64-127, and 4-7 for the 2-cell one) the output period is exactly N ring
// cycles; each cell swallows exactly p_k times (so at most once) per chain period and sees exactly one mod window;
// each swallow adds 2^k ring cycles; with N changing every period (random, and from each sigma-delta order) every
// output period equals the N loaded for it; the sigma-delta average equals 69.4272 to the 4 decimals shown.
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import path from 'node:path';

const here = path.dirname(fileURLToPath(import.meta.url));
const src = readFileSync(path.join(here, 'template.html'), 'utf8');
const m = src.match(/\/\*MMD-BEGIN[\s\S]*?\/\*MMD-END\*\//);
if (!m) { console.log('FAIL: no MMD block in template.html'); process.exit(1); }
const load = code => new Function(code + '\nreturn {mmdBits, mmdRun, sdMod, sdExact};')();

function check(lib) {
  const {mmdBits, mmdRun, sdMod, sdExact} = lib, errs = [];
  const err = s => { if (errs.length < 8) errs.push(s); };
  // 1. every fixed N
  for (const n of [2, 3, 6]) {
    for (let N = 2 ** n; N < 2 ** (n + 1); N++) {
      const p = mmdBits(N, n), r = mmdRun(n, () => N, 14 * N);
      if (N !== 2 ** n + p.reduce((a, b, k) => a + b * 2 ** k, 0)) err(`n ${n} N ${N}: bits ${p}`);
      const E = r.outEdges.slice(2);   // skip the start-up period
      if (E.length < 8) { err(`n ${n} N ${N}: only ${E.length} output edges`); continue; }
      for (let i = 1; i < E.length; i++) {
        if (E[i] - E[i - 1] !== N) err(`n ${n} N ${N}: period ${E[i] - E[i - 1]}`);
        for (let k = 0; k < n; k++) {
          // decisions inside this chain period [E[i-1], E[i]): the slowest cell decides at its start
          const d = r.dec[k].filter(x => x.t >= E[i - 1] && x.t < E[i]);
          const sw = d.filter(x => x.sw).length, mw = d.filter(x => x.mod).length;
          if (sw !== p[k]) err(`n ${n} N ${N} cell ${k + 1}: ${sw} swallows in a period, p = ${p[k]}`);
          if (mw !== 1) err(`n ${n} N ${N} cell ${k + 1}: ${mw} mod windows in a period`);
          // the swallowed input cycle lasts 2^k ring cycles
          let run = 0, runs = [];
          for (let t = E[i - 1]; t < E[i]; t++) { if (r.swl[k][t]) run++; else if (run) { runs.push(run); run = 0; } }
          if (run) runs.push(run);
          if (runs.length !== p[k] || runs.some(x => x !== 2 ** k)) err(`n ${n} N ${N} cell ${k + 1}: swallow runs ${runs}`);
        }
      }
    }
  }
  // 2. N changing every period: each output period equals the N loaded for it
  const seqCheck = (name, gen, periods) => {
    const seq = [], r = mmdRun(6, () => { const v = gen(); seq.push(v); return v; }, periods * 128);
    const E = r.outEdges;
    // N number j (j >= 1) is loaded during output period j and sets period j + 1 (from edge j + 1 to j + 2):
    // one period of latency. N number 0, loaded at the start, sets the first two.
    let bad = 0;
    for (let i = 2; i < E.length; i++) if (E[i] - E[i - 1] !== seq[i - 2]) { if (!bad) err(`${name}: period ${i} is ${E[i] - E[i - 1]}, N loaded ${seq[i - 2]}`); bad++; }
    const per = E.slice(2).map((e, i) => e - E[i + 1]);   // the periods from the third edge on
    return {per, bad};
  };
  let s = 12345; const rnd = () => (s = (s * 1103515245 + 12345) % 2147483648) / 2147483648;
  seqCheck('random N 64-127', () => 64 + Math.floor(rnd() * 64), 3000);
  // 3. sigma-delta: range, average, and the same through the chain
  const target = 69.4272, frac = 0.4272;
  const info = {};
  for (const order of [1, 2, 3]) {
    const g = sdMod(order, 69, frac); let sum = 0, lo = 1e9, hi = 0; const n = 2 ** 20;
    for (let i = 0; i < n; i++) { const v = g(); sum += v; lo = Math.min(lo, v); hi = Math.max(hi, v); }
    const avg = sum / n;
    if (avg.toFixed(4) !== target.toFixed(4)) err(`order ${order}: average ${avg}`);
    if (Math.abs(69 + sdExact(frac) - target) > 5e-8) err(`accumulator fraction ${sdExact(frac)}`);
    // through the chain: ring cycles counted between output edges, averaged (the first period of the modulator's
    // sequence is the one loaded at the start, so the error is the modulator's own, under 4 / P)
    const {per, bad} = seqCheck(`sigma-delta order ${order} through the chain`, sdMod(order, 69, frac), 4000);
    const P = per.length, avgChain = per.reduce((a, b) => a + b, 0) / P;
    if (Math.abs(avgChain - target) > 4 / P) err(`order ${order}: chain average ${avgChain} over ${P} periods`);
    info[order] = {lo, hi, avg: avg.toFixed(6), chain: `${avgChain.toFixed(4)} over ${P} periods (${bad} mismatched)`};
  }
  return {errs, info};
}

const good = check(load(m[0]));
console.log(good.errs.length ? 'FAIL\n  ' + good.errs.join('\n  ') : 'PASS: model checks (N 4-7, 8-15, 64-127; random N; sigma-delta orders 1-3)');
for (const [o, v] of Object.entries(good.info)) console.log(`  sigma-delta order ${o}: N ${v.lo}-${v.hi}, average over 2^20 cycles ${v.avg}, through the chain ${v.chain}`);

// mutation tests: each breaks the model on purpose, and the checks must catch it
const MUT = [
  ['mod_out not gated by the latched mod_in', 'C.modout = C.mlat && C.c === C.L - 1', 'C.modout = C.c === C.L - 1'],
  ['the program bits reloaded at the output edge instead', 'if (!m0 && cells[0].modout) {', 'if (tick) {'],
];
let mutOk = true;
for (const [what, a, b] of MUT) {
  const mut = m[0].replace(a, b);
  if (mut === m[0]) { console.log(`FAIL: mutation "${what}" did not apply`); mutOk = false; continue; }
  const r = check(load(mut));
  if (r.errs.length) console.log(`PASS: mutated (${what}) fails, e.g. ${r.errs[0]}`);
  else { console.log(`FAIL: mutated (${what}) passed the checks`); mutOk = false; }
}
process.exit(good.errs.length || !mutOk ? 1 : 0);
