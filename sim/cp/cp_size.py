#!/usr/bin/env python3
"""Charge-pump current-source sizing: a diode-connected sg13_lv NMOS / PMOS at 178 uA, built from 2 um fingers, for
L = 0.5 / 1 / 2 um and a range of finger counts. Prints VGS, the overdrive VGS - VTH and the PSP model's VDSsat (vdss),
tt 27 C. Aim: VDSsat about 0.12-0.14 V, so the UP source and its 24 um switch fit in the 0.21 V left at Vctrl 0.93 V.

    tools/osic-mac python3 sim/cp/cp_size.py > sim/cp/results/cp_size.txt
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bias"))
from biaslib import build_dir, run, grab, nm, pm   # noqa: E402

I = 178e-6
b = build_dir("cp_size")
decks = []
for typ in ("n", "p"):
    for l in (0.5, 1.0, 2.0):
        for m in (10, 20, 40, 80, 160):
            w = 2.0 * m
            if typ == "n":
                dev = nm("M", "d", "d", "0", w, l)
                src = f"I1 vdd d {I}\n"
                name = "nsg13_lv_nmos"
            else:
                dev = pm("M", "d", "d", "vdd", w, l)
                src = f"I1 d 0 {I}\n"
                name = "nsg13_lv_pmos"
            decks.append((f"{typ}_{l}_{m}", f"""* diode sizing
.lib cornerMOSlv.lib mos_tt
.temp 27
Vdd vdd 0 1.2
{src}{dev}.control
op
let vgs = {'v(d)' if typ == 'n' else '1.2 - v(d)'}
let vth = abs(@n.xm.{name}[vth])
let vds = abs(@n.xm.{name}[vdss])
echo "R $&vgs $&vth $&vds"
.endc
.end
"""))
logs = run(b, decks)
print(f"Diode-connected sg13_lv at {I*1e6:.0f} uA, 2 um fingers, tt 27 C")
print(f"{'type':>4} {'L um':>5} {'W um':>6} {'VGS':>7} {'VTH':>7} {'VGS-VTH':>8} {'VDSsat':>7}")
for n, log in logs.items():
    t, l, m = n.split("_")
    r = grab(log, "R")
    if not r:
        print(n, "FAILED"); continue
    vgs, vth, vds = r[0]
    print(f"{'NMOS' if t == 'n' else 'PMOS':>4} {float(l):5.1f} {2*int(m):6d} {vgs:7.3f} {vth:7.3f} {vgs-vth:8.3f} {vds:7.3f}")
