#!/usr/bin/env python3
"""gm/ID against current density for longer channels, at the 2 um finger width we build with.
sg13_lv_nmos and sg13_lv_pmos, W = 2 um (one finger), L = 0.5 / 1 / 2 / 4 um, |VDS| = 0.6 V, tt, 27 C.

    tools/osic-mac python3 sim/devices/gmid_long.py  ->  docs/img/sg13_lv_{nmos,pmos}_gmid_long.png
"""
import os
import re
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
B = os.path.join(REPO, "build", "gmid_long")
os.makedirs(B, exist_ok=True)
txt = open(os.path.join(REPO, ".spiceinit")).read()
open(os.path.join(B, ".spiceinit"), "w").write(re.sub(r"set num_threads=\d+", "set num_threads=1", txt))
W, LS, VDS = 2.0, [0.5, 1.0, 2.0, 4.0], 0.6
STY = [("-", "#1f77b4"), ("--", "#ff7f0e"), ("-.", "black"), (":", "#1f77b4")]
for dev, pol in (("sg13_lv_nmos", 1), ("sg13_lv_pmos", -1)):
    s = "" if pol > 0 else "-"
    deck = f"* gmid long {dev}\n.lib cornerMOSlv.lib mos_tt\n.temp 27\n"
    deck += f"Vg g 0 0\nVd d 0 {s}{VDS}\n"
    for k, L in enumerate(LS):
        deck += f"Va{k} d d{k} 0\nXM{k} d{k} g 0 0 {dev} w={W}u l={L}u ng=1\n"
    deck += ".control\n" + f"dc Vg 0 {s}1.2 {s}0.002\n" + "wrdata gl_" + dev + ".dat " + \
            " ".join(f"i(Va{k})" for k in range(len(LS))) + "\n.endc\n.end\n"
    open(os.path.join(B, f"gl_{dev}.spice"), "w").write(deck)
    subprocess.run(["ngspice", "-b", f"gl_{dev}.spice"], cwd=B, capture_output=True, text=True)
    a = np.loadtxt(os.path.join(B, f"gl_{dev}.dat"))
    vg = np.abs(a[:, 0])
    fig, ax = plt.subplots(figsize=(8, 5))
    print(f"{dev}, W = {W} um, |VDS| = {VDS} V, tt 27 C: |ID|/W (uA/um) at gm/ID = 20 / 15 / 10 / 5")
    for k, L in enumerate(LS):
        idd = np.abs(a[:, 2 * k + 1])
        gm = np.gradient(idd, vg)
        m = idd > 1e-12
        dens, gmid = idd[m] / W * 1e6, gm[m] / idd[m]
        st, col = STY[k]
        ax.semilogx(dens, gmid, st, color=col, lw=2, label=f"L = {L:g} µm")
        o = np.argsort(gmid)
        row = [float(np.interp(g, gmid[o], dens[o])) for g in (20, 15, 10, 5)]
        print(f"  L = {L:3g} um: " + " / ".join(f"{x:.3g}" for x in row))
    ax.set_xlim(1e-4, None)
    ax.set_ylim(0, None)
    ax.set_xlabel("|ID|/W (µA/µm)")
    ax.set_ylabel("gm/ID (1/V)")
    ax.set_title(f"{'NMOS' if pol > 0 else 'PMOS'} {dev}, W = {W:g} µm finger, tt 27 °C, |VDS| = {VDS} V")
    ax.grid(True, which="both", alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(REPO, "docs", "img", f"{dev}_gmid_long.png"), dpi=150, facecolor="white")
