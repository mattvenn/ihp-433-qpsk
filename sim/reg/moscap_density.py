#!/usr/bin/env python3
"""MOS-capacitor density and gate leakage for the regulator's capacitors (one 10/10 um finger, source / drain / body
on ground, tt 27 C): lv NMOS at 1.2 V (C_OUT) and hv NMOS at 1.2 V (C_F) and 2.0-2.4 V (C_G). C = Im(I) / (2 pi f V)
at 1 MHz; leakage = DC gate current. Written by Claude (AI), 2026-12-30.

    tools/osic-mac python3 sim/reg/moscap_density.py > sim/reg/results/moscap_density.txt
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reglib as R  # noqa: E402

b = R.build_dir("moscap")
rows = [("lv", "sg13_lv_nmos", v) for v in (0.6, 1.0, 1.2)] + [("hv", "sg13_hv_nmos", v) for v in (1.0, 1.2, 2.0, 2.4)]
decks = []
for k, (t, mdl, v) in enumerate(rows):
    decks.append((f"c{k}", f"""* moscap
{R.header('tt')}.temp 27
Vg g 0 {v} ac 1
XC 0 g 0 0 {mdl} w=10u l=10u ng=1 m=1
.control
op
echo "DC $&i(Vg)"
ac lin 1 1e6 1e6
let ci = imag(i(Vg))
echo "AC $&ci"
quit
.endc
.end
"""))
logs = R.run(b, decks)
print(__doc__.split("\n\n")[0] + "\n")
print(f"{'device':>6} {'V':>5} {'C fF/um2':>9} {'leak pA/um2':>12}")
for k, (t, mdl, v) in enumerate(rows):
    l = logs[f"c{k}"]
    dc = R.grab(l, "DC")[0][0]
    im = R.grab(l, "AC")[0][0]
    c = abs(im) / (2 * np.pi * 1e6) / 100 * 1e15
    print(f"{t:>6} {v:5.2f} {c:9.2f} {abs(dc) / 100 * 1e12:12.3f}")
