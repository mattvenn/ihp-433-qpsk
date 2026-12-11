#!/usr/bin/env python3
"""What a non-constant Kvco does to the loop: design the filter for a nominal Kvco, then evaluate the loop with the
real Kvco at the ends of the control-voltage range (fixed filter and charge pump).

    python3 model/kvco_spread.py [--kvco-design 45e6] [--kvcos 11e6 45e6 79e6]
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pll_model as pm

a = argparse.ArgumentParser()
a.add_argument("--kvco-design", type=float, default=45e6)
a.add_argument("--kvcos", type=float, nargs="+", default=[11e6, 45e6, 79e6])
q = a.parse_args()
sys.argv = [sys.argv[0], "--kvco", str(q.kvco_design)]
p = pm.args_()
p.f_vco = p.post_div * p.f_carrier
n = p.f_vco / p.f_ref
lf = pm.loop_filter(p.bw, p.pm, p.kvco, n, p.icp, p.c_total)
f = np.logspace(2, np.log10(p.f_ref / 2), 4000)
print(f"Filter designed for Kvco {q.kvco_design/1e6:.0f} MHz/V, BW {p.bw/1e6:g} MHz, PM {p.pm:.0f} deg: "
      f"Icp {lf['icp']*1e6:.1f} uA, C1 {lf['c1']*1e12:.1f} pF, C2 {lf['c2']*1e12:.2f} pF, R {lf['r']/1e3:.1f} kOhm")
print(f"{'Kvco MHz/V':>11} {'BW MHz':>7} {'PM deg':>7} {'peaking dB':>10} {'rms deg (carrier)':>18} "
      f"{'1-50k deg':>9} {'settle us':>9}")
for kv in q.kvcos:
    p.kvco = kv
    out, g = pm.noise(f, p, lf, n)
    k = np.argmin(np.abs(np.abs(g) - 1))
    bw, pmd = f[k], 180 + np.degrees(np.angle(g[k]))
    peak = 20 * np.log10(np.max(np.abs(g / (1 + g))))
    tot = sum(out.values()) / p.post_div ** 2
    rms = np.degrees(pm.integrate(f, tot, 1e3, p.f_ref / 2))
    rms50 = np.degrees(pm.integrate(f, tot, 1e3, 50e3))
    ts, _, _ = pm.settle(lf, kv, n, p.f_ref)
    print(f"{kv/1e6:11.0f} {bw/1e6:7.2f} {pmd:7.1f} {peak:10.2f} {rms:18.2f} {rms50:9.3f} {ts*1e6:9.1f}")
