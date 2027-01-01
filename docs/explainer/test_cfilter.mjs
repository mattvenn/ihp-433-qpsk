// Checks the receiver's complex-filter model exactly as the page runs it: the text between /*CF-BEGIN and /*CF-END*/
// in template.html (written by the AI, 2027-01-01).
//   node docs/explainer/test_cfilter.mjs
// Checks: centred at 0 Hz the wanted signal (+50 kHz) and the image (−50 kHz) are cut equally (about 9.8 dB);
// centred at +50 kHz, ±35 kHz, 3 Butterworth poles: 0 dB at the centre, 3 dB down at the edges, 27.4 dB of image
// rejection; resistors 20 % high / low (centre and bandwidth × 1/1.2, × 1/0.8): 29.8 / 24.6 dB; a 5 % cross-coupling
// mismatch costs about 0.4 dB; the time-domain RK4 run settles to the same gains as the frequency response.
import {readFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import path from 'node:path';

const here = path.dirname(fileURLToPath(import.meta.url));
const src = readFileSync(path.join(here, 'template.html'), 'utf8');
const m = src.match(/\/\*CF-BEGIN[\s\S]*?\/\*CF-END\*\//);
if (!m) { console.log('FAIL: no CF block in template.html'); process.exit(1); }
const {cfResp, cfRead, cfDb, cfStep} = new Function(m[0] + '\nreturn {cfResp, cfRead, cfDb, cfStep};')();

let fails = 0;
const near = (name, got, want, tol) => { const ok = Math.abs(got - want) <= tol; if (!ok) fails++;
  console.log(`${ok ? 'PASS' : 'FAIL'} ${name}: ${got.toFixed(2)} (want ${+want.toFixed(2)} ± ${tol})`); };
const P = (fc, bw, mm = 0) => ({fc, bw, n: 3, mm});

const lp = cfRead(P(0, 35), 50);
near('centre 0: wanted, dB', lp.wanted, -9.8, 0.05);
near('centre 0: wanted minus image, dB', lp.rej, 0, 1e-9);
const cf = cfRead(P(50, 35), 50);
near('centre +50: wanted, dB', cf.wanted, 0, 0.01);
near('centre +50: image rejection, dB', cf.rej, 27.4, 0.05);
near('centre +50: gain at +15 kHz (edge), dB', cfDb(cfResp(15, P(50, 35))[0]), -3.01, 0.02);
near('centre +50: gain at +85 kHz (edge), dB', cfDb(cfResp(85, P(50, 35))[0]), -3.01, 0.02);
near('R 20 % high: image rejection, dB', cfRead(P(50 / 1.2, 35 / 1.2), 50).rej, 29.8, 0.05);
near('R 20 % high: 75 kHz edge, dB', cfDb(cfResp(75, P(50 / 1.2, 35 / 1.2))[0]), -5.1, 0.05);
near('R 20 % low: image rejection, dB', cfRead(P(50 / 0.8, 35 / 0.8), 50).rej, 24.6, 0.05);
near('5 % mismatch: rejection lost, dB', cf.rej - cfRead(P(50, 35, 5), 50).rej, 0.4, 0.05);

// time domain: wanted only and image only, 400 µs, then the output's radius over the last 40 µs
for (const [name, aw, ai, want] of [['wanted', 1, 0, cf.wanted], ['image', 0, 1, cf.image]]) {
  const p = P(50, 35), st = new Float64Array(6); let t = 0, r = 0;
  for (let i = 0; i < 8000; i++) { cfStep(st, t, 0.05, p, 50, aw, ai); t += 0.05; if (i >= 7200) r = Math.max(r, Math.hypot(st[4], st[5])); }
  near(`time domain, ${name} only: output / input, dB (against the response)`, cfDb(r), want, 0.05);
}
console.log(fails ? `${fails} FAILED` : 'all PASS');
process.exit(fails ? 1 : 0);
