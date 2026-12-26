#!/usr/bin/env python3
"""Leakage reference spur for the sized loop filter (Claude, 2026-12-26). Same equation as model/cp_spurs.py: the
gate leakage is a current the charge pump replaces once per reference cycle, a train of packets whose 25 MHz
fundamental (2 x I_leak) ripples Vctrl through the filter's impedance and frequency-modulates the ring.
Leakage = gate area (C1 810 + C2 63 um^2) x pA/um^2 from sim/lf/results/lf_moscap.txt.

    tools/osic-mac python3 sim/lf/lf_spur.py > sim/lf/results/lf_spur.txt
"""
import os
import sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "model"))
import pll_model as pm  # noqa: E402

F_REF, F_VCO, KVCO, BW, PM = 25e6, 4 * 433.92e6, 41.3e6, 1e6, 60
N = F_VCO / F_REF
AREA = 810 + 63                                     # um^2
lf = pm.loop_filter(BW, PM, KVCO, N, None, 10e-12)


def spur_dbc(i_avg):
    _, z = pm.transfer(np.array([F_REF]), lf, KVCO, N)
    v1 = 2 * i_avg * abs(z[0])
    return 20 * np.log10(KVCO * v1 / F_REF / 2) - 20 * np.log10(4), v1


# pA/um^2 from lf_moscap.txt
LEAK = {"ss 40 C": {0.54: 1.769, 0.64: 4.015, 0.74: 8.367, 0.93: 28.740},
        "tt 40 C": {0.54: 7.424, 0.64: 16.490, 0.74: 33.766, 0.93: 112.410},
        "ff 40 C": {0.54: 30.455, 0.64: 66.165, 0.74: 133.077, 0.93: 429.541}}
print(__doc__.split("\n\n")[0])
print(f"filter: C1 {lf['c1']*1e12:.2f} pF, C2 {lf['c2']*1e12:.3f} pF, R {lf['r']/1e3:.1f} kOhm, I_cp {lf['icp']*1e6:.0f} uA;"
      f" gate area {AREA} um^2\n")
print(f"{'case':>8} {'Vctrl':>6} {'I_leak':>9} {'ripple':>9} {'spur at carrier':>16} {'static offset':>14}")
for k, d in LEAK.items():
    for v, pa in d.items():
        i = pa * 1e-12 * AREA
        s, v1 = spur_dbc(i)
        print(f"{k:>8} {v:6.2f} {i*1e9:7.1f} nA {v1*1e6:6.2f} uV {s:12.1f} dBc {i/lf['icp']/F_REF*1e12:9.1f} ps")
print("\nold estimate (model/cp_spurs.py, ff 40 C, 0.93 V, 39.3 nA per 0.91 pF x 10 pF = 432 nA):",
      f"{spur_dbc(39.3e-9 / 0.91e-12 * 10e-12)[0]:.1f} dBc")
