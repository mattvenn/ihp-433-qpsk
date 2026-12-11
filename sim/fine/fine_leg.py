#!/usr/bin/env python3
"""Fine tuning leg, first sizing (Matt, 2026-12-11): NMOS M1 2/0.5 um with an rppd source resistor (about 11 kOhm,
gm*R about 2), drain into a PMOS diode (4 x 2/0.5 um), the mirror input. DC sweep of Vctrl at tt / ss / ff, 27 C,
1.2 V. Kvco = d(I_M1 / 10)/dVctrl x 6.5 MHz/uA (10 : 1 mirror into vg, ring 6.5 MHz/uA).

    tools/osic-mac python3 sim/fine/fine_leg.py > sim/fine/results/fine_leg.txt   ->  docs/img/fine_leg_kvco.png
"""
import os
import re
import shutil
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
B = os.path.join(REPO, "build", "fine_leg")
os.makedirs(B, exist_ok=True)
txt = open(os.path.join(REPO, ".spiceinit")).read()
open(os.path.join(B, ".spiceinit"), "w").write(re.sub(r"set num_threads=\d+", "set num_threads=1", txt))
RATIO, KRING = 10, 6.5            # mirror ratio; ring MHz per uA
RL = float(os.environ.get("RL", 18.5))  # rppd length, 0.5 um wide (about 260 ohm/sq); 21 um gave 10.8 kOhm, 36 MHz/V
CORNERS = ["tt", "ss", "ff"]
res = {}
for c in CORNERS:
    deck = f"""* fine leg {c}
.lib cornerMOSlv.lib mos_{c}
.lib cornerRES.lib res_typ
.temp 27
Vdd vdd 0 1.2
Vc vc 0 0.8
XM1 d vc s 0 sg13_lv_nmos w=2u l=0.5u ng=1
XR s 0 0 rppd w=0.5e-6 l={RL}e-6
XMP d d vdd vdd sg13_lv_pmos w=2u l=0.5u ng=1 m=4
.control
dc Vc 0.3 1.2 0.002
wrdata fine_{c}.dat i(Vdd) v(s) v(d)
.endc
.end
"""
    open(os.path.join(B, f"fine_{c}.spice"), "w").write(deck)
    p = subprocess.run(["ngspice", "-b", f"fine_{c}.spice"], cwd=B, capture_output=True, text=True)
    if "singular" in (p.stdout + p.stderr).lower():
        print(f"WARNING {c}: singular")
    a = np.loadtxt(os.path.join(B, f"fine_{c}.dat"))
    vc, i, vs, vd = a[:, 0], -a[:, 1], a[:, 3], a[:, 5]
    res[c] = (vc, i, vs, vd)

print(f"Fine leg: NMOS 2/0.5 um + rppd 0.5 x {RL:g} um, PMOS diode 4 x 2/0.5 um; 27 C, 1.2 V, res_typ.")
print("Kvco = dI/dVctrl / 10 x 6.5 MHz/uA. The window is the 0.4 V of Vctrl centred where I_M1 = 20 uA.\n")
fig, ax = plt.subplots(2, 1, figsize=(8, 7.5), sharex=True)
sty = {"tt": ("-", "#1f77b4"), "ss": ("--", "#ff7f0e"), "ff": ("-.", "black")}
for c in CORNERS:
    vc, i, vs, vd = res[c]
    kv = np.gradient(i, vc) * 1e6 / RATIO * KRING
    v0 = np.interp(20e-6, i, vc)
    w = (vc >= v0 - 0.2) & (vc <= v0 + 0.2)
    vds = vd - vs
    print(f"{c}: I = 20 uA at Vctrl {v0:.3f} V; window {v0-0.2:.2f}-{v0+0.2:.2f} V: I {i[w][0]*1e6:.1f}-{i[w][-1]*1e6:.1f} uA, "
          f"Kvco {kv[w].min():.1f}-{kv[w].max():.1f} MHz/V (middle {np.interp(v0, vc, kv):.1f}), "
          f"fine range {(i[w][-1]-i[w][0])*1e6/RATIO*KRING:.1f} MHz; R {np.interp(v0, vc, vs)/20e-6/1e3:.1f} kOhm; "
          f"M1 VDS at top {vds[w][-1]:.3f} V")
    st, col = sty[c]
    ax[0].plot(vc, i * 1e6, st, color=col, label=c)
    ax[1].plot(vc, kv, st, color=col, label=c)
    ax[1].axvspan(v0 - 0.2, v0 + 0.2, color="0.9", zorder=0)
ax[0].set_ylabel("M1 current (µA)")
ax[0].axhline(20, color="0.6", lw=0.8)
ax[1].set_ylabel("Kvco (MHz/V)")
ax[1].set_xlabel("Vctrl (V)")
ax[1].axhline(40, color="0.6", lw=0.8)
ax[1].set_ylim(0, 70)
for a_ in ax:
    a_.grid(True, alpha=0.3)
    a_.legend()
ax[0].set_title(f"Fine leg, first sizing: NMOS 2/0.5 µm + rppd 0.5 × {RL:g} µm, PMOS diode 4 × 2/0.5 µm (grey: 0.4 V windows)")
fig.tight_layout()
fig.savefig(os.path.join(REPO, "docs", "img", "fine_leg_kvco.png"), dpi=150)
