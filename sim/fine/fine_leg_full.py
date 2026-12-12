#!/usr/bin/env python3
"""Fine tuning leg, complete (Matt, 2026-12-12): M1 NMOS 2/0.5 um + rppd 0.5 x 18.5 um (9.5 kOhm); PMOS diode
10 x 2/0.5 um, PMOS copy 1 x 2/0.5 um (10 : 1); NMOS diode 2/0.5 um, NMOS output 2/0.5 um with its drain on vg
(held by a voltage source). DC sweep of Vctrl at tt / ss / ff with vg at 0.15 V (the ss worst case) and 0.28 V
(tt); Kvco = dI_out/dVctrl x 6.5 MHz/uA. AC from Vctrl to the output current at tt to find the mirror chain's pole.
27 C, 1.2 V, res_typ.

    tools/osic-mac python3 sim/fine/fine_leg_full.py [rppd length um] > sim/fine/results/fine_leg_full.txt
"""
import os
import re
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
B = os.path.join(REPO, "build", "fine_leg_full")
os.makedirs(B, exist_ok=True)
txt = open(os.path.join(REPO, ".spiceinit")).read()
open(os.path.join(B, ".spiceinit"), "w").write(re.sub(r"set num_threads=\d+", "set num_threads=1", txt))
KRING = 6.5
import sys
RL = float(sys.argv[1]) if len(sys.argv) > 1 else 14.0   # rppd length (um), 0.5 um wide; 18.5 gave 13 MHz at ss, vg 0.15 V
CORNERS, VGS_ = ["tt", "ss", "ff"], [0.15, 0.28]


def leg(c, vg, vc=0.7):
    return f""".lib cornerMOSlv.lib mos_{c}
.lib cornerRES.lib res_typ
.temp 27
Vdd vdd 0 1.2
Vc vc 0 {vc} ac 1
XM1  d vc s 0 sg13_lv_nmos w=2u l=0.5u ng=1
XR   s 0 0 rppd w=0.5e-6 l={RL}e-6
XMPD d d vdd vdd sg13_lv_pmos w=2u l=0.5u ng=1 m=10
XMPC m d vdd vdd sg13_lv_pmos w=2u l=0.5u ng=1 m=1
XMND m m 0 0 sg13_lv_nmos w=2u l=0.5u ng=1
XMNO o m 0 0 sg13_lv_nmos w=2u l=0.5u ng=1
Vvg o 0 {vg}
"""


def ngspice(name, deck):
    open(os.path.join(B, name + ".spice"), "w").write(deck)
    p = subprocess.run(["ngspice", "-b", name + ".spice"], cwd=B, capture_output=True, text=True)
    if "singular" in (p.stdout + p.stderr).lower():
        print(f"WARNING {name}: singular")


res = {}
for c in CORNERS:
    for vg in VGS_:
        n = f"dc_{c}_{vg}"
        ngspice(n, f"* {n}\n{leg(c, vg)}.control\ndc Vc 0.3 1.2 0.002\nwrdata {n}.dat i(Vvg) v(d) v(s) v(m)\n.endc\n.end\n")
        a = np.loadtxt(os.path.join(B, n + ".dat"))
        res[(c, vg)] = (a[:, 0], -a[:, 1], a[:, 3], a[:, 5], a[:, 7])

print(f"Fine leg, complete: M1 2/0.5 + rppd 0.5 x {RL:g} um; PMOS 10 : 1 (2/0.5 fingers); NMOS 1 : 1 (2/0.5) into vg.")
print("Window: 0.4 V of Vctrl centred where I_out = 2 uA. 27 C, 1.2 V.\n")
print(f"{'corner':>6} {'vg V':>5} {'Vctrl window V':>15} {'I_out uA':>11} {'Kvco MHz/V':>14} {'mid':>5} "
      f"{'range MHz':>9} {'M1 VDS top':>10}")
fig, ax = plt.subplots(figsize=(8, 5))
sty = {"tt": ("-", "#1f77b4"), "ss": ("--", "#ff7f0e"), "ff": ("-.", "black")}
for (c, vg), (vc, io, vd, vs, vm) in res.items():
    kv = np.gradient(io, vc) * 1e6 * KRING
    v0 = np.interp(2e-6, io, vc)
    w = (vc >= v0 - 0.2) & (vc <= v0 + 0.2)
    print(f"{c:>6} {vg:5.2f} {v0-0.2:6.2f}-{v0+0.2:<6.2f}   {io[w][0]*1e6:4.2f}-{io[w][-1]*1e6:4.2f} "
          f"{kv[w].min():6.1f}-{kv[w].max():5.1f} {np.interp(v0, vc, kv):5.1f} "
          f"{(io[w][-1]-io[w][0])*1e6*KRING:9.1f} {(vd-vs)[w][-1]:10.3f}")
    st, col = sty[c]
    ax.plot(vc, kv, st, color=col, lw=2 if vg == 0.15 else 1, label=f"{c}, vg {vg} V")
ax.axhline(40, color="0.6", lw=0.8)
ax.set_xlabel("Vctrl (V)")
ax.set_ylabel("Kvco (MHz/V)")
ax.set_ylim(0, 60)
ax.set_xlim(0.3, 1.2)
ax.grid(True, alpha=0.3)
ax.legend(fontsize=8, ncol=2)
ax.set_title(f"Fine leg, complete (M1 + rppd 0.5 × {RL:g} µm, PMOS 10:1, NMOS 1:1 into vg)")
fig.tight_layout()
fig.savefig(os.path.join(REPO, "docs", "img", "fine_leg_full.png"), dpi=150)

# AC: tt, vg 0.28 V, Vctrl at the middle of the window
vc, io = res[("tt", 0.28)][0], res[("tt", 0.28)][1]
v0 = float(np.interp(2e-6, io, vc))
ngspice("ac_tt", f"* ac\n{leg('tt', 0.28, v0)}.control\nac dec 40 1e4 1e10\nwrdata ac_tt.dat mag(i(Vvg))\n.endc\n.end\n")
a = np.loadtxt(os.path.join(B, "ac_tt.dat"))
f, m = a[:, 0], a[:, 1]
k3 = np.where(m < m[0] / np.sqrt(2))[0]
fp = f[k3[0]] if len(k3) else float("nan")
ph1 = None
print(f"\nAC, tt, vg 0.28 V, Vctrl {v0:.3f} V: low-frequency gm {m[0]*1e6:.2f} uA/V; -3 dB at {fp/1e6:.0f} MHz "
      f"(about {np.degrees(np.arctan(1e6/fp)):.1f} deg of lag at a 1 MHz loop bandwidth, one-pole estimate).")
