#!/usr/bin/env python3
"""Coarse DAC Monte Carlo with every 2/5 um finger as its own instance (as in layout), not one m = 4u instance per
leg: the PDK's W and L mismatch (dw 4 nm, dl 2 nm) is drawn once per instance and not divided by m, so a single
m-instance per leg makes the whole leg's W error common (pessimistic). NC chips, tt, 27 C, vg = 0.15 V, ideal 24 uA
into MD (14 units, kept as one instance: its error scales every leg alike).

    tools/osic-mac python3 sim/dac/coarse_dac_mc_fingers.py
"""
import os
import re
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "sim", "bias"))
from biaslib import build_dir, run

NC, BITS = 60, [1, 2, 4, 8, 16, 32]
b = build_dir("coarse_dac_mc_fingers")
FET = "sg13_lv_nmos w=2u l=5u ng=1 m=1"
s = ""
for k in range(NC):
    s += f"Ir{k} 0 vb{k} 24u\nXMD{k} vb{k} vb{k} 0 0 sg13_lv_nmos w=2u l=5u ng=1 m=56\n"
    for j, u in enumerate(BITS):
        for f in range(4 * u):
            s += f"XF{k}_{j}_{f} d{k}_{j} vb{k} 0 0 {FET}\n"
        s += f"Va{k}_{j} vg d{k}_{j} 0\n"
ctl = "op\n" + "".join(f'echo "I{k} ' + " ".join(f"$&i(Va{k}_{j})" for j in range(6)) + '"\n' for k in range(NC))
log = run(b, [("mc", f"* dac mc fingers\n.lib cornerMOSlv.lib mos_tt_mismatch\n.temp 27\nVg vg 0 0.15\n{s}"
                     f".control\n{ctl}.endc\n.end\n")])["mc"]
steps = []
for k in range(NC):
    i = [abs(float(x)) for x in re.search(rf"^I{k} (.*)$", log, re.M).group(1).split()]
    lsb = sum(i) / 63
    codes = np.array([sum(i[j] for j in range(6) if (n >> j) & 1) for n in range(64)])
    steps.append(np.diff(codes) / lsb)
steps = np.array(steps)
w = steps[:, 31]
print(f"per-finger Monte Carlo, {NC} chips, tt, vg 0.15 V: step 31->32 mean {w.mean():.3f}, sigma {w.std():.4f} LSB; "
      f"4-sigma {w.mean()-4*w.std():.3f} .. {w.mean()+4*w.std():.3f}")
print(f"largest step {steps.max():.3f}, smallest {steps.min():.3f} LSB; single-unit step sigma {steps[:, 0].std():.4f}")
