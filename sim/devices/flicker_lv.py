#!/usr/bin/env python3
"""Flicker noise of lv NMOS against lv PMOS for the RX IF amplifier's input pair (Claude, 2027-01-01).
Same gate area and current: W 40 um (10 x 4 um fingers), L 1 um, 50 uA, |VDS| 0.5 V, tt 27 C. The gate is biased by a
DC source with the drain fed by an ideal current source plus a 0 V sense source; input-referred noise = drain noise
current / gm. Reports nV/rtHz at 1, 10, 50, 100 kHz and 10 MHz, and the corner where it is sqrt(2) x the 10 MHz value.

    tools/osic-mac python3 sim/devices/flicker_lv.py > sim/devices/results/flicker_lv.txt
"""
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bias"))
from biaslib import build_dir, run   # noqa: E402

I0, W, L, NG = 50e-6, 40, 1.0, 10
b = build_dir("flicker_lv")
decks = []
R = 5e3
for dev, pol in (("nmos", 1), ("pmos", -1)):
    vs = pol * (0.5 + I0 * R)
    decks.append((dev, f"""* flicker {dev}
.lib cornerMOSlv.lib mos_tt
.temp 27
Vs s 0 {vs}
RL s d {R}
Vg g 0 0
XM d g 0 0 sg13_lv_{dev} w={W}u l={L}u ng={NG} m=1
.control
dc Vg 0 {0.9*pol} {0.0005*pol}
let id = abs(i(Vs))
meas dc vgs find v(g) when id={I0}
alter Vg dc = $&vgs
alter Vg ac = 1
noise v(d) Vg dec 20 100 1e8
setplot noise1
wrdata {dev}.txt inoise_spectrum
.endc
.end
"""))
logs = run(b, decks)
print(f"lv devices, W {W} um ({NG} fingers), L {L} um, {I0*1e6:.0f} uA, |VDS| 0.5 V, tt 27 C: input-referred noise\n")
FS = (1e3, 1e4, 5e4, 1e5, 1e7)
print(f"{'dev':>5} " + " ".join(f"{f/1e3:>8.0f}k" for f in FS) + "   corner")
for dev in ("nmos", "pmos"):
    d = np.loadtxt(os.path.join(b, dev + ".txt")); f, v = d[:, 0], d[:, 1]
    vals = [np.interp(x, f, v) * 1e9 for x in FS]
    th = vals[-1]; c = f[np.where(v * 1e9 < th * np.sqrt(2))[0][0]]
    print(f"{dev:>5} " + " ".join(f"{x:9.1f}" for x in vals) + f"  {c/1e3:7.0f} kHz")
print("\nnV/rtHz at each frequency; the corner is where the noise falls to sqrt(2) x its 10 MHz (thermal) value.")
print("Includes the 5 kohm load's noise referred to the input (small).")
