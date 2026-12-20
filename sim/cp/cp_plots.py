#!/usr/bin/env python3
"""Figures for docs/cp_results.md from sim/cp/results/*.json and build/bias/buf_check/*.dat.

    tools/osic-mac python3 sim/cp/cp_plots.py
"""
import json
import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
RES, IMG = os.path.join(HERE, "results"), os.path.join(REPO, "docs", "img")
BLUE, ORANGE = "#1f77b4", "#ff7f0e"

# Fig. 1: I_up / I_dn against Vctrl, plain sources vs the replica loop (real amplifiers), tt and ff, VDD 1.14 V
fig, ax = plt.subplots(figsize=(8, 4.6))
for f, ls, lab in (("cp_dc.json", "-", "plain mirror bias"), ("cp_dc_repreal_bufreal.json", "--", "replica loop (real amps)")):
    d = json.load(open(os.path.join(RES, f)))["tt_1.14"]
    ax.plot(d["vc"], np.array(d["iup"]) * 1e6, ls, color=BLUE, lw=1.6, label=f"I_up, {lab}")
    ax.plot(d["vc"], np.array(d["idn"]) * 1e6, ls, color=ORANGE, lw=1.6, label=f"I_dn, {lab}")
ax.axvspan(0.34, 0.93, color="0.92", zorder=0)
ax.set_xlabel("Vctrl (V)"); ax.set_ylabel("current (µA)")
ax.set_title("Charge pump UP / DN currents, tt, 27 °C, VDD 1.14 V (grey: the fine-tuning range)")
ax.legend(fontsize=8); ax.grid(alpha=0.3); fig.tight_layout()
fig.savefig(os.path.join(IMG, "cp_dc_match.png"), dpi=150, facecolor="white")

# Fig. 2: charge per cycle against phase error, ideal vs real amplifiers, deviation from a straight line
fig, ax = plt.subplots(figsize=(8, 4.6))
for f, ls, lab in (("cp_tran_repideal.json", "-", "ideal amps"), ("cp_tran_repreal_bufreal.json", "--", "real amps")):
    p = os.path.join(RES, f)
    if not os.path.exists(p):
        continue
    d = json.load(open(p))
    for vc, col in (("0.34", BLUE), ("0.93", ORANGE)):
        dt, q = np.array(d[vc]["dt"]) * 1e12, np.array(d[vc]["q"]) * 1e15
        line = np.polyfit(dt, q, 1)
        ax.plot(dt, q - np.polyval(line, dt), ls, marker="o", ms=3, color=col, lw=1.4,
                label=f"Vctrl {vc} V, {lab} (slope {line[0]*1e3:.0f} µA)")
ax.axhline(0, color="black", lw=0.8)
ax.set_xlabel("phase error dt (ps): UP longer (> 0) or DN longer (< 0)")
ax.set_ylabel("charge per cycle minus a straight-line fit (fC)")
ax.set_title("Charge-pump linearity, tt, 27 °C, VDD 1.2 V")
ax.legend(fontsize=8); ax.grid(alpha=0.3); fig.tight_layout()
fig.savefig(os.path.join(IMG, "cp_linearity.png"), dpi=150, facecolor="white")

# Fig. 3: buffer open-loop gain and phase, C_dum 0.5 / 2 / 5 pF, Vctrl 0.34 V
b = os.path.join(REPO, "build", "bias", "buf_check")
fig, (a1, a2) = plt.subplots(2, 1, figsize=(8, 6), sharex=True)
for cd, ls in (("0.5", ":"), ("2", "-"), ("5", "--")):
    p = os.path.join(b, f"ac_{cd}_0.34.dat")
    if not os.path.exists(p):
        continue
    d = np.loadtxt(p)
    a1.semilogx(d[:, 0], 20 * np.log10(d[:, 1]), ls, color="black", lw=1.4, label=f"C_dum {cd} pF")
    a2.semilogx(d[:, 0], np.degrees(np.unwrap(d[:, 3])), ls, color=BLUE, lw=1.4, label=f"C_dum {cd} pF")
a1.axhline(0, color="0.5", lw=0.8); a2.axhline(-180, color="0.5", lw=0.8)
a1.set_ylabel("loop gain (dB)"); a2.set_ylabel("phase (deg)"); a2.set_xlabel("frequency (Hz)")
a1.set_title("Dummy-node buffer, open loop (follower broken), tt, VDD 1.14 V, Vctrl 0.34 V")
a1.legend(fontsize=8); a1.grid(alpha=0.3, which="both"); a2.grid(alpha=0.3, which="both")
fig.tight_layout(); fig.savefig(os.path.join(IMG, "cp_buffer_loop.png"), dpi=150, facecolor="white")
print("ok")
