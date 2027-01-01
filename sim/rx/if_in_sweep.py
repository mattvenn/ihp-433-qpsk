#!/usr/bin/env python3
"""RX IF amplifier input device: lv NMOS noise at 50 kHz against gate area and current (Claude, 2027-01-01).
Target (Matt): about 5 nV/rtHz at 50 kHz per device. Common-source test bench: drain held near 0.5 V by a resistor
from a test supply (1 V across it, so its noise referred to the gate is under 1 nV^2/Hz); tt 27 C, |VDS| 0.5 V.
Fingers of at most 5 um. Reports gm/ID, the noise at 50 kHz and 10 MHz (thermal), and the gate area W x L.

    tools/osic-mac python3 sim/rx/if_in_sweep.py > sim/rx/results/if_in_sweep.txt
"""
import math
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bias"))
from biaslib import build_dir, run   # noqa: E402

LS = (1.0, 2.0, 4.0)
AREAS = (40, 140, 280, 400)      # W x L, um^2
IS = (50e-6, 100e-6, 200e-6)
b = build_dir("if_in_sweep")
cases, decks = [], []
for L in LS:
    for A in AREAS:
        W = A / L
        ng = max(1, math.ceil(W / 5))
        for I in IS:
            R = 1.0 / I
            n = f"L{L}_A{A}_I{int(I * 1e6)}"
            cases.append((n, L, W, ng, A, I))
            decks.append((n, f"""* IF input device
.lib cornerMOSlv.lib mos_tt
.temp 27
Vs s 0 {0.5 + I * R}
RL s d {R}
Vg g 0 0
XM d g 0 0 sg13_lv_nmos w={W}u l={L}u ng={ng} m=1
.control
dc Vg 0 1.2 0.0005
let id = abs(i(Vs))
let gmid = deriv(id) / id
meas dc vgs find v(g) when id={I}
meas dc gmidop find gmid when id={I}
alter Vg dc = $&vgs
alter Vg ac = 1
noise v(d) Vg dec 10 1e4 1e8
setplot noise1
wrdata {n}.txt inoise_spectrum
.endc
.end
"""))
logs = run(b, decks)
print("lv NMOS input device, tt 27 C, |VDS| 0.5 V: input-referred noise (target about 5 nV/rtHz at 50 kHz)\n")
print(f"{'L um':>5} {'W um':>6} {'ng':>3} {'WL um2':>7} {'I uA':>5} {'gm/ID':>6} {'VGS':>6} {'50k nV':>7} {'10M nV':>7}")
for (n, L, W, ng, A, I) in cases:
    lg = logs[n]
    mg = re.search(r"gmidop\s*=\s*([-\d.e+]+)", lg)
    if not mg:
        print(f"{L:5.1f} {W:6.0f} {ng:3d} {A:7.0f} {I * 1e6:5.0f}  (no operating point at |VDS| 0.5 V)")
        continue
    gmid = float(mg.group(1))
    vgs = float(re.search(r"vgs\s*=\s*([-\d.e+]+)", lg).group(1))
    d = np.loadtxt(os.path.join(b, n + ".txt"))
    f, v = d[:, 0], d[:, 1]
    v50 = np.exp(np.interp(np.log(5e4), np.log(f), np.log(v))) * 1e9
    vth = v[-1] * 1e9
    mark = "  <- meets 5" if v50 <= 5.0 else ""
    print(f"{L:5.1f} {W:6.0f} {ng:3d} {A:7.0f} {I * 1e6:5.0f} {gmid:6.1f} {vgs:6.3f} {v50:7.2f} {vth:7.2f}{mark}")
