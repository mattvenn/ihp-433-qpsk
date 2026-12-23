#!/usr/bin/env python3
"""Coarse DAC Monte Carlo with every 2/5 um finger as its own instance (as in layout), not one m = 4u instance per
leg: the PDK's W and L mismatch (dw 4 nm, dl 2 nm) is drawn once per instance and not divided by m, so a single
m-instance per leg makes the whole leg's W error common (pessimistic). NC chips, tt, 27 C, vg = 0.15 V, ideal 24 uA
into MD (14 units, kept as one instance: its error scales every leg alike).

    tools/osic-mac python3 sim/dac/coarse_dac_mc_fingers.py [--corner tt] [--nc 60] [--vg 0.15] [--temp 27]
"""
import argparse
import os
import re
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "sim", "bias"))
from biaslib import build_dir, run

ap = argparse.ArgumentParser()
ap.add_argument("--corner", default="tt")
ap.add_argument("--nc", type=int, default=60)
ap.add_argument("--vg", type=float, default=0.15)
ap.add_argument("--temp", type=float, default=27)
ap.add_argument("--seed", type=int, default=0, help="0: ngspice default seed; else .options seed (its own build dir)")
ap.add_argument("--save", default="", help="write every chip's 63 steps (LSB) to this .npy")
A = ap.parse_args()
NC, BITS = A.nc, [1, 2, 4, 8, 16, 32]
b = build_dir(f"coarse_dac_mc_fingers_{A.corner}_{A.vg:.2f}_{A.temp:g}_{NC}" + (f"_s{A.seed}" if A.seed else ""))
FET = "sg13_lv_nmos w=2u l=5u ng=1 m=1"
s = ""
for k in range(NC):
    s += f"Ir{k} 0 vb{k} 24u\nXMD{k} vb{k} vb{k} 0 0 sg13_lv_nmos w=2u l=5u ng=1 m=56\n"
    for j, u in enumerate(BITS):
        for f in range(4 * u):
            s += f"XF{k}_{j}_{f} d{k}_{j} vb{k} 0 0 {FET}\n"
        s += f"Va{k}_{j} vg d{k}_{j} 0\n"
ctl = "op\n" + "".join(f'echo "I{k} ' + " ".join(f"$&i(Va{k}_{j})" for j in range(6)) + '"\n' for k in range(NC))
log = run(b, [("mc", f"* dac mc fingers\n" + (f".options seed={A.seed}\n" if A.seed else "") + f".lib cornerMOSlv.lib mos_{A.corner}_mismatch\n.temp {A.temp:g}\nVg vg 0 {A.vg}\n{s}"
                     f".control\n{ctl}.endc\n.end\n")])["mc"]
steps = []
for k in range(NC):
    i = [abs(float(x)) for x in re.search(rf"^I{k} (.*)$", log, re.M).group(1).split()]
    lsb = sum(i) / 63
    codes = np.array([sum(i[j] for j in range(6) if (n >> j) & 1) for n in range(64)])
    steps.append(np.diff(codes) / lsb)
steps = np.array(steps)
if A.save:
    np.save(A.save, steps)
w = steps[:, 31]
print(f"per-finger Monte Carlo, {NC} chips, {A.corner}, {A.temp:g} C, vg {A.vg} V: step 31->32 mean {w.mean():.3f}, sigma {w.std():.4f} LSB; "
      f"4-sigma {w.mean()-4*w.std():.3f} .. {w.mean()+4*w.std():.3f}")
print(f"largest step {steps.max():.3f}, smallest {steps.min():.3f} LSB; single-unit step sigma {steps[:, 0].std():.4f}")
m, sd = steps.mean(axis=0), steps.std(axis=0)
lo4, hi4 = (m - 4 * sd).min(), (m + 4 * sd).max()
print(f"every step, mean +- 4 sigma: {lo4:.3f} .. {hi4:.3f} LSB (worst code {int(np.argmax(sd))} -> {int(np.argmax(sd)) + 1}); "
      f"pass (monotonic, and within the fine leg's 1.4 steps): {'PASS' if lo4 > 0 and hi4 < 1.4 else 'FAIL'}")
dup = len({tuple(np.round(r, 9)) for r in steps}) < NC
print(f"duplicate chips: {'YES - the draws repeat' if dup else 'none'}")
