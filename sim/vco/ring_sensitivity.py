#!/usr/bin/env python3
"""Supply and temperature sensitivity of the current-fed ring at a fixed feed current.

Same ring and measurement as nmos_width_sweep.py (ideal current source on vg, 100 fF on vg, NMOS 2.5/0.13 um,
PMOS 5/0.13 um, 2 fF wiring per node). The feed current is held at I0 (default 220 uA, about 1.74 GHz at ss /
1.14 V); the supply is stepped 1.14-1.26 V at 27 C, and the temperature 17 / 27 / 37 C at 1.2 V.

    tools/osic-mac python3 sim/vco/ring_sensitivity.py > sim/vco/results/ring_sensitivity.txt   (env: I0, CORNERS)
"""
import os
import shutil
import subprocess

import numpy as np

I0 = float(os.environ.get("I0", 220e-6))
CORNERS = os.environ.get("CORNERS", "ss tt ff").split()
VDDS = [1.14, 1.17, 1.20, 1.23, 1.26]
TEMPS = [17, 27, 37]
CVG, TS = 100e-15, 40e-9
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BUILD = os.path.join(REPO, "build", "ring_sensitivity")
os.makedirs(BUILD, exist_ok=True)
shutil.copy(os.path.join(REPO, ".spiceinit"), BUILD)


def deck(corner, vdd, temp, name):
    return f"""* current-fed ring, {corner}, {vdd} V, {temp} C, {I0*1e6:.0f} uA
.lib cornerMOSlv.lib mos_{corner}
.temp {temp}
Vdd vdd 0 {vdd}
Itail vg 0 {I0}
Cvg vg 0 {CVG}
.subckt inv in out vdd vg
XMN out in vg  0   sg13_lv_nmos w=2.5u l=0.13u ng=1
XMP out in vdd vdd sg13_lv_pmos w=5u l=0.13u ng=1
Cw  out 0 2f
.ends
X1 n1 n2 vdd vg inv
X2 n2 n3 vdd vg inv
X3 n3 n4 vdd vg inv
X4 n4 n5 vdd vg inv
X5 n5 n1 vdd vg inv
.ic v(n1)=0 v(n2)={vdd} v(n3)=0 v(n4)={vdd} v(n5)=0 v(vg)=0.2
.control
save v(n1) v(vg)
tran 2p {TS} uic
wrdata {name}.dat v(n1) v(vg)
.endc
.end
"""


def measure(name):
    a = np.loadtxt(os.path.join(BUILD, name + ".dat"))
    t, n1, vg = a[:, 0], a[:, 1], a[:, 3]
    late = t > TS / 2
    mid = (n1[late].min() + n1[late].max()) / 2
    k = np.where((n1[:-1] < mid) & (n1[1:] >= mid))[0]
    tc = t[k] + (mid - n1[k]) / (n1[k + 1] - n1[k]) * (t[k + 1] - t[k])
    tc = tc[tc > 10e-9]
    t0, t1 = tc[-11], tc[-1]
    w = (t >= t0) & (t <= t1)
    return 10 / (t1 - t0), np.trapezoid(vg[w], t[w]) / (t1 - t0)


cases = [(c, v, 27) for c in CORNERS for v in VDDS] + [(c, 1.2, tp) for c in CORNERS for tp in TEMPS if tp != 27]
jobs = {}
for c, v, tp in cases:
    name = f"{c}_{v:.2f}_{tp}"
    open(os.path.join(BUILD, name + ".spice"), "w").write(deck(c, v, tp, name))
    jobs[(c, v, tp)] = (name, subprocess.Popen(["/foss/tools/bin/ngspice", "-b", name + ".spice"], cwd=BUILD,
                                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True))
res = {}
for key, (name, pr) in jobs.items():
    log = pr.communicate()[0]
    if "singular" in log.lower():
        print(f"WARNING {name}: singular matrix")
    res[key] = measure(name)

print(f"Current-fed ring at a fixed {I0*1e6:.0f} uA (ideal feed), NMOS 2.5/0.13, PMOS 5/0.13 um, 2 fF per node\n")
print(f"{'corner':>6} {'VDD V':>6} {'temp C':>6} {'f MHz':>8} {'vg V':>7}")
for (c, v, tp), (f, vg) in sorted(res.items()):
    print(f"{c:>6} {v:6.2f} {tp:6d} {f/1e6:8.1f} {vg:7.3f}")
print(f"\n{'corner':>6} {'MHz/V (1.14-1.26 V)':>20} {'MHz per 50 mV':>14} {'MHz/C (17-37 C)':>16} {'MHz per 10 C':>13}")
for c in CORNERS:
    fv = [res[(c, v, 27)][0] for v in VDDS]
    kv = np.polyfit(VDDS, fv, 1)[0]
    kt = (res[(c, 1.2, 37)][0] - res[(c, 1.2, 17)][0]) / 20
    print(f"{c:>6} {kv/1e6:20.0f} {kv*0.05/1e6:14.1f} {kt/1e6:16.2f} {kt*10/1e6:13.1f}")
