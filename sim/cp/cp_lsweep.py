#!/usr/bin/env python3
"""Charge-pump source length against UP / DN matching over Vctrl (tt, 27 C, VDD 1.14 V, ideal buffer). Each source keeps
about the same overdrive (W scaled with L). Prints I_up, I_dn at Vctrl 0.34 / 0.6 / 0.93 V and the output resistance
of each source over 0.4-0.8 V.

    tools/osic-mac python3 sim/cp/cp_lsweep.py > sim/cp/results/cp_lsweep.txt
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cplib import build_dir, run, LIBS, cpnet   # noqa: E402

b = build_dir("cp_lsweep")
CASES = {"P 320/0.5, N 160/1": dict(),
         "P 640/1, N 320/2": dict(wps=640, lps=1.0, wns=320, lns=2.0),
         "P 1280/2, N 640/4": dict(wps=1280, lps=2.0, wns=640, lns=4.0)}
decks = []
for k, (name, p) in enumerate(CASES.items()):
    v = 1.14
    decks.append((f"c{k}", f"""* cp L sweep
{LIBS.format(c='tt')}.temp 27
Vdd vdd 0 {v}
Vc vctrl 0 0.6
Edum dummy 0 vctrl 0 1
Vup up 0 {v}
Vupb upb 0 0
Vdn dn 0 0
Vdnb dnb 0 {v}
{cpnet(p)}.control
dc Vc 0.2 1.1 0.01
wrdata c{k}_up.dat i(Vc)
alter Vup dc=0
alter Vupb dc={v}
alter Vdn dc={v}
alter Vdnb dc=0
dc Vc 0.2 1.1 0.01
wrdata c{k}_dn.dat i(Vc)
.endc
.end
"""))
run(b, decks)
print("tt 27 C, VDD 1.14 V, ideal buffer; I in uA; r_o from the slope over Vctrl 0.4-0.8 V")
print(f"{'sources':>20} | {'0.34: up / dn':>16} | {'0.60: up / dn':>16} | {'0.93: up / dn':>16} | {'worst mism':>10} | "
      f"{'r_o up':>8} {'r_o dn':>8}")
for k, name in enumerate(CASES):
    u = np.loadtxt(os.path.join(b, f"c{k}_up.dat")); d = np.loadtxt(os.path.join(b, f"c{k}_dn.dat"))
    vc, iu, idn = u[:, 0], u[:, 1], -d[:, 1]
    cells, worst = [], 0
    for x in (0.34, 0.6, 0.93):
        a, c = np.interp(x, vc, iu) * 1e6, np.interp(x, vc, idn) * 1e6
        worst = max(worst, abs(200 * (a - c) / (a + c)))
        cells.append(f"{a:6.1f} / {c:6.1f}")
    ru = abs(0.4 / (np.interp(0.8, vc, iu) - np.interp(0.4, vc, iu)))
    rd = abs(0.4 / (np.interp(0.8, vc, idn) - np.interp(0.4, vc, idn)))
    print(f"{name:>20} | " + " | ".join(f"{c:>16}" for c in cells) + f" | {worst:8.1f} % | {ru/1e3:6.0f} k {rd/1e3:6.0f} k")
