#!/usr/bin/env python3
"""On-resistance of 3.3 V devices for the TX output inverter (Claude, 2027-01-01): sg13_hv_nmos and sg13_hv_pmos at
|VGS| = VAPWR (3.19 / 3.3 / 3.38 V), |VDS| 0.1 V, L 0.45 um, one 2 um finger; reported as ohm x um (divide by W), plus
the gate capacitance per um when on.

    tools/osic-mac python3 sim/devices/hv_ron.py > sim/devices/results/hv_ron.txt
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bias"))
from biaslib import build_dir, run   # noqa: E402

CASES = [("ss", 3.19, 40), ("tt", 3.3, 27), ("ff", 3.38, 20)]
b = build_dir("hv_ron")
decks = [(c, f"""* hv ron
.lib cornerMOShv.lib mos_{c}
.temp {t}
Vd d 0 0.1
XN d g 0 0 sg13_hv_nmos w=2u l=0.45u ng=1 m=1
Vg g 0 {v}
Vdp dp 0 -0.1
XP dp gp 0 0 sg13_hv_pmos w=2u l=0.45u ng=1 m=1
Vgp gp 0 -{v}
Vga ga 0 dc {v} ac 1
XA 0 ga 0 0 sg13_hv_nmos w=20u l=0.45u ng=10 m=1
.control
op
print i(Vd) i(Vdp)
ac lin 1 434e6 434e6
print imag(i(Vga))
.endc
.end
""") for c, v, t in CASES]
logs = run(b, decks)
print("hv devices fully on, |VDS| 0.1 V, L 0.45 um\n")
print(f"{'corner':>16} {'N ohm*um':>9} {'P ohm*um':>9} {'P/N':>5} {'Cg on fF/um':>12}")
import re
for c, v, t in CASES:
    lg = logs[c]
    idn = abs(float(re.search(r"i\(vd\) = ([-\d.e+]+)", lg).group(1)))
    idp = abs(float(re.search(r"i\(vdp\) = ([-\d.e+]+)", lg).group(1)))
    ig = abs(float(re.search(r"imag\(i\(vga\)\) = ([-\d.e+]+)", lg).group(1)))
    rn, rp = 0.1 / idn * 2, 0.1 / idp * 2
    print(f"{c+' '+str(v)+'V '+str(t)+'C':>16} {rn:9.0f} {rp:9.0f} {rp/rn:5.2f} {ig/(2*np.pi*434e6)/20*1e15:12.2f}")
