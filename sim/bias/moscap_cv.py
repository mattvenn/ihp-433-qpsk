#!/usr/bin/env python3
"""MOS capacitor C-V for the vb filter: sg13_lv_nmos with gate on the node, source / drain / body to ground (option a),
and sg13_lv_pmos with source / drain / body to VDD 1.2 V (option b), W = L = 10 um (100 um^2), tt, 27 C.
C from a 1 MHz AC current: C = Im(I) / (2 pi f).

    tools/osic-mac python3 sim/bias/moscap_cv.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from biaslib import build_dir, run

b = build_dir("moscap_cv")
deck = """* mos cap C-V
.lib cornerMOSlv.lib mos_tt
.temp 27
Vg g 0 dc 0 ac 1
Vdd vdd 0 1.2
XN 0 g 0 0 sg13_lv_nmos w=10u l=10u ng=1 m=1
Vg2 g2 0 dc 0 ac 1
XP vdd g2 vdd vdd sg13_lv_pmos w=10u l=10u ng=1 m=1
.control
foreach v 0 0.1 0.2 0.25 0.27 0.3 0.35 0.4 0.5 0.6 0.8 1.0 1.2
  alter Vg dc=$v
  alter Vg2 dc=$v
  ac lin 1 1meg 1meg
  let c1 = imag(i(Vg))
  let c2 = imag(i(Vg2))
  echo "C $v $&c1 $&c2"
end
.endc
.end
"""
log = run(b, [("cv", deck)])["cv"]
print("MOS capacitor, W = L = 10 um (100 um^2), tt 27 C, at 1 MHz")
print(f"{'V gate':>7} {'NMOS to gnd fF/um2':>19} {'PMOS to VDD fF/um2':>19}")
for line in log.splitlines():
    p = line.split()
    if p and p[0] == "C":
        v, i1, i2 = float(p[1]), abs(float(p[2])), abs(float(p[3]))
        c1, c2 = i1 / (2 * np.pi * 1e6) * 1e15 / 100, i2 / (2 * np.pi * 1e6) * 1e15 / 100
        print(f"{v:7.2f} {c1:19.2f} {c2:19.2f}")
