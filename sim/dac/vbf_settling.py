#!/usr/bin/env python3
"""vb filter and DAC gate switching during a calibration step (Matt's sizing, 2026-12-19). Ideal 24 uA into MD
(14 units of 4 x 2/5 um) -> R_f rhigh 0.5 x 31 um (about 100 kOhm) -> vbf, C_f NMOS 10/10 um x 11 (1100 um^2) to
ground. Each bit's gate: NMOS pass switch 1/0.13 um from vbf (bit high) and an NMOS pull-down 1/0.13 um (bit low).
Bit legs drain into vg held at 0.3 V. tt, 27 C, 1.2 V. Two steps at t = 2 us: A) code 0 -> 32 (the search's
first step), B) code 15 -> 16 (the major carry). Settling: time until the DAC current stays within 0.1 LSB of its
final value. Gear integration (trapezoidal rang numerically on i(Vvg)).

    tools/osic-mac python3 sim/dac/vbf_settling.py
"""
import os
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "sim", "bias"))
from biaslib import build_dir, nm, res, run

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

T0, TSTOP = 2e-6, 40e-6
b = build_dir("vbf_settling")


def deck(c0, c1, name):
    s = "Ir 0 vb 24u\n" + nm("MD", "vb", "vb", "0", 2, 5, m=56) + res("RF", "vb", "vbf", "rhigh", 0.5, 31)
    s += "XCF 0 vbf 0 0 sg13_lv_nmos w=10u l=10u ng=1 m=11\n"
    for j in range(6):
        b0, b1 = (c0 >> j) & 1, (c1 >> j) & 1
        v0, v1 = 1.2 * b0, 1.2 * b1
        s += f"Vb{j} bit{j} 0 PWL(0 {v0} {T0} {v0} {T0+100e-12} {v1})\n"
        s += f"Vn{j} bitn{j} 0 PWL(0 {1.2-v0} {T0} {1.2-v0} {T0+100e-12} {1.2-v1})\n"
        s += nm(f"SW{j}", f"g{j}", f"bit{j}", "vbf", 1, 0.13) + nm(f"SN{j}", f"g{j}", f"bitn{j}", "0", 1, 0.13)
        s += nm(f"MB{j}", "vg", f"g{j}", "0", 2, 5, m=4 * (1 << j))
    return f"""* vbf settling {c0} -> {c1}
.lib cornerMOSlv.lib mos_tt
.lib cornerRES.lib res_typ
.temp 27
.options method=gear
Vvg vg 0 0.3
{s}.control
tran 5n {TSTOP}
wrdata {name}.dat i(Vvg) v(vbf) v(vb)
.endc
.end
"""


cases = [("A", 0, 32), ("B", 15, 16)]
run(b, [(f"st_{n}", deck(c0, c1, f"st_{n}")) for n, c0, c1 in cases])
fig, ax = plt.subplots(2, 1, figsize=(8, 6.5), sharex=True)
print("vbf settling, tt 27 C: R_f about 100 kOhm, C_f 1100 um^2 NMOS, step at 2 us")
for (n, c0, c1), col in zip(cases, ("#1f77b4", "#ff7f0e")):
    a = np.loadtxt(os.path.join(b, f"st_{n}.dat"))
    t, i, vbf = a[:, 0], -a[:, 1], a[:, 3]
    lsb = i[-1] / c1
    fin = i[-1]
    out = np.where(np.abs(i - fin) > 0.1 * lsb)[0]
    ts = t[out[-1]] - T0 if len(out) else 0.0
    pre = vbf[t < T0][-1]
    dip = vbf[t >= T0].min()
    print(f"{n}) code {c0} -> {c1}: LSB {lsb*1e6:.3f} uA; vbf {pre:.3f} V, dips to {dip:.3f} V; settles to 0.1 LSB in "
          f"{ts*1e6:.1f} us")
    ax[0].plot((t - T0) * 1e6, vbf, color=col, label=f"{c0} → {c1}")
    ax[1].plot((t - T0) * 1e6, i / lsb, color=col, label=f"{c0} → {c1}")
ax[0].set_ylabel("vbf (V)")
ax[1].set_ylabel("DAC bit current (LSB)")
ax[1].set_xlabel("time after the code change (µs)")
ax[0].set_title("vb filter (about 100 kΩ, 10 pF NMOS): calibration steps, tt 27 °C")
for x in ax:
    x.grid(alpha=0.3)
    x.legend()
fig.tight_layout()
fig.savefig(os.path.join(REPO, "docs", "img", "vbf_settling.png"), dpi=150, facecolor="white")
