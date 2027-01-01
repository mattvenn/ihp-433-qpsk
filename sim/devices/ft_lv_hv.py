#!/usr/bin/env python3
"""f_T and g_m per mA of lv (L 0.13 um, VDS 0.6 V) against hv (L 0.45 um, VDS 1.5 V) NMOS, for the RX LNA choice
(Claude, 2027-01-01). W 10 um (5 x 2 um fingers), tt 27 C. gm from the DC sweep, Cgg from the gate's AC current at
434 MHz with the drain held at its DC level (so Cgg includes Cgd). f_T = gm / (2 pi Cgg); reported at gm/ID 8, 12, 16.

    tools/osic-mac python3 sim/devices/ft_lv_hv.py > sim/devices/results/ft_lv_hv.txt
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bias"))
from biaslib import build_dir, run   # noqa: E402

DEV = [("lv", "sg13_lv_nmos", "cornerMOSlv.lib", 0.13, 0.6, 1.2), ("hv", "sg13_hv_nmos", "cornerMOShv.lib", 0.45, 1.5, 3.3)]
VGS = np.round(np.arange(0.25, 1.0001, 0.025), 4)
b = build_dir("ft_lv_hv")
decks = []
for name, dev, lib, L, vds, vmax in DEV:
    acs = "".join(f"alter Vg dc = {v}\nac lin 1 434e6 434e6\nprint imag(i(Vg))\n" for v in VGS)
    decks.append((name, f"""* ft {name}
.lib {lib} mos_tt
.temp 27
Vd d 0 {vds}
Vg g 0 dc 0.5 ac 1
XM d g 0 0 {dev} w=10u l={L}u ng=5 m=1
.control
dc Vg 0.2 1.05 0.005
wrdata {name}.txt i(Vd)
{acs}.endc
.end
"""))
logs = run(b, decks)
import re
print("NMOS, W 10 um (5 fingers), tt 27 C; lv L 0.13 um VDS 0.6 V, hv L 0.45 um VDS 1.5 V\n")
print(f"{'dev':>4} {'gm/ID':>6} {'ID/W uA/um':>11} {'fT GHz':>7} {'Cgg fF/mS':>10}")
for name, *_ in DEV:
    d = np.loadtxt(os.path.join(b, name + ".txt")); vg, idd = d[:, 0], np.abs(d[:, 1])
    gm = np.gradient(idd, vg); gmid = gm / idd
    cg = np.array([abs(float(x)) for x in re.findall(r"imag\(i\(vg\)\) = ([-\d.e+]+)", logs[name])]) / (2*np.pi*434e6)
    gmv = np.interp(VGS, vg, gm); gmidv = np.interp(VGS, vg, gmid); idv = np.interp(VGS, vg, idd)
    ft = gmv / (2*np.pi*cg)
    for t in (16, 12, 8):
        k = np.argmin(abs(gmidv - t))
        print(f"{name:>4} {gmidv[k]:6.1f} {idv[k]/10*1e6:11.2f} {ft[k]/1e9:7.2f} {cg[k]/gmv[k]*1e-3*1e15:10.1f}")
