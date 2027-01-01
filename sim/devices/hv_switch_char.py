#!/usr/bin/env python3
"""3.3 V devices as level-shifter switches (Claude, 2027-01-01): sg13_hv_nmos current per um at a 1.2 V gate drive,
|VDS| 1.65 V, against sg13_hv_pmos at |VGS| 3.3 V; and the hv NMOS gate capacitance per um. L 0.45 um, 2 um fingers.

    tools/osic-mac python3 sim/devices/hv_switch_char.py > sim/devices/results/hv_switch_char.txt
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bias"))
from biaslib import build_dir, run   # noqa: E402

W, L = 2.0, 0.45
CASES = [(c, t) for c in ("tt", "ss", "ff") for t in (20, 40)]
b = build_dir("hv_switch_char")
decks = [(f"{c}_{t}", f"""* hv switches
.lib cornerMOShv.lib mos_{c}
.temp {t}
.options gmin=1e-15
Vg g 0 0
Vd d 0 1.65
XN d g 0 0 sg13_hv_nmos w={W}u l={L}u ng=1 m=1
Vgp gp 0 0
Vdp dp 0 -1.65
XP dp gp 0 0 sg13_hv_pmos w={W}u l={L}u ng=1 m=1
Vga ga 0 dc 0.6 ac 1
Vda da 0 1.65
XA da ga 0 0 sg13_hv_nmos w=20u l={L}u ng=10 m=1
.control
dc Vg 0 1.3 0.01
wrdata n_{c}_{t}.txt i(Vd)
dc Vgp 0 -3.6 -0.01
wrdata p_{c}_{t}.txt i(Vdp)
ac lin 1 434e6 434e6
wrdata c_{c}_{t}.txt i(Vga)
.endc
.end
""") for c, t in CASES]
run(b, decks)
print(f"hv devices, W {W} um finger, L {L} um, |VDS| 1.65 V (current in uA per um of width)\n")
print(f"{'corner':>8} {'N @1.16':>8} {'N @1.2':>8} {'N @1.23':>8} {'P @3.3':>8} {'P/N @1.2':>9} {'Vth N':>6} {'Cg fF/um':>9}")
for c, t in CASES:
    n = np.loadtxt(os.path.join(b, f"n_{c}_{t}.txt")); p = np.loadtxt(os.path.join(b, f"p_{c}_{t}.txt"))
    vg, idn = n[:, 0], np.abs(n[:, 1]) / W * 1e6
    vgp, idp = np.abs(p[:, 0]), np.abs(p[:, 1]) / W * 1e6
    a = np.loadtxt(os.path.join(b, f"c_{c}_{t}.txt"))
    cg = abs(np.atleast_2d(a)[0, 2]) / (2 * np.pi * 434e6) / 20 * 1e15   # imag(i) / (2 pi f), per um
    vth = np.interp(0.1, idn, vg)   # constant-current threshold at 0.1 uA/um
    i = lambda v: np.interp(v, vg, idn)
    ip = np.interp(3.3, vgp, idp)
    print(f"{c+' '+str(t)+'C':>8} {i(1.16):8.1f} {i(1.2):8.1f} {i(1.23):8.1f} {ip:8.1f} {ip/i(1.2):9.2f} {vth:6.3f} {cg:9.2f}")
