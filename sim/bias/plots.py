#!/usr/bin/env python3
"""Figures for the bias-reference comparison, from the results of cgm_rmix.py and ptat_ctat.py.

    tools/osic-mac python3 sim/bias/plots.py
Writes docs/img/bias_null_sweep.png, bias_ring_drift.png, bias_noise.png, bias_startup.png.
"""
import json
import os
import pickle
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from biaslib import IMG, REPO, RESULTS  # noqa: E402

BLUE, ORANGE, BLACK = "#1f77b4", "#ff7f0e", "black"
A = json.load(open(os.path.join(RESULTS, "cgm_rmix_search.json")))
B = json.load(open(os.path.join(RESULTS, "ptat_ctat_search.json")))
oA = pickle.load(open(os.path.join(REPO, "build", "bias", "cgm_rmix.pkl"), "rb"))
oB = pickle.load(open(os.path.join(REPO, "build", "bias", "ptat_ctat.pkl"), "rb"))

# 1. null sweeps
fig, ax = plt.subplots(figsize=(7, 4.2))
ax.plot([w["frac"] for w in A["rows_A"]], [w["df"] / 1e6 for w in A["rows_A"]], color=BLACK, ls=":", marker="s",
        label="A, NMOS input: x = rsil fraction of R")
ax.plot([w["frac"] for w in A["rows_P"]], [w["df"] / 1e6 for w in A["rows_P"]], color=BLUE, ls="-", marker="o",
        label="Ap, PMOS input: x = rsil fraction of R")
ax.plot([w["share"] for w in B["rows"]], [w["df"] / 1e6 for w in B["rows"]], color=ORANGE, ls="--", marker="^",
        label="B, PTAT + CTAT: x = PTAT share of the current")
for y in (17, -17):
    ax.axhline(y, color=BLACK, lw=0.8, ls="-.")
ax.axhline(0, color=BLACK, lw=0.5)
ax.text(0.01, 19, "budget ±17 MHz", fontsize=8)
ax.set_xlabel("x")
ax.set_ylabel("ring f(40 °C) − f(20 °C), MHz (tt, from the ring map)")
ax.set_title("Null search at tt: 220 µA at 30 °C held for every x")
ax.legend(fontsize=8)
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(IMG, "bias_null_sweep.png"), dpi=150)

# 2. ring frequency against temperature, relative to 20 C
fig, ax = plt.subplots(figsize=(7, 4.2))
for o, col, lab in ((oA, BLUE, "Ap"), (oB, ORANGE, "B")):
    for c, ls, mk in (("tt", "-", "o"), ("ss", "--", "v"), ("ff", ":", "^")):
        ts = [t for t in (20, 30, 40) if (c, t) in o["ring"]]
        f0 = o["ring"][(c, 20)][0]
        ax.plot(ts, [(o["ring"][(c, t)][0] - f0) / 1e6 for t in ts], color=col, ls=ls, marker=mk,
                label=f"{lab} {c} ({f0/1e6:.0f} MHz at 20 °C)")
ax.set_xlabel("temperature, °C")
ax.set_ylabel("ring frequency change from 20 °C, MHz")
ax.set_title("Ring fed by each reference, weights tuned at tt and kept")
ax.legend(fontsize=8, ncol=2)
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(IMG, "bias_ring_drift.png"), dpi=150)

# 3. noise
fig, ax = plt.subplots(figsize=(7, 4.2))
for o, col, lab in ((oA, BLUE, "Ap"), (oB, ORANGE, "B")):
    for k, ls in (("nofilt", "-"), ("filt", "--")):
        f, v = o["noise"][k]
        ax.loglog(f, v, color=col, ls=ls, label=f"{lab}, {'RC filter' if k == 'filt' else 'no filter'}")
# baseline from the noise results of the ideal-reference runs
for k, ls in (("nofilt", "-"), ("filt", "--")):
    a = np.loadtxt(os.path.join(REPO, "build", "bias", f"base_noise_{k}", "noise.dat"))
    ax.loglog(a[:, 0], a[:, 1], color=BLACK, ls=ls, lw=0.9, label=f"ideal reference, {'RC filter' if k == 'filt' else 'no filter'}")
ax.set_xlabel("frequency, Hz")
ax.set_ylabel("DAC output current noise, A/√Hz")
ax.set_title("tt, 30 °C: 220 µA DAC current (6.3 MHz/µA: 1e-11 A/√Hz = 63 Hz/√Hz)")
ax.legend(fontsize=8)
ax.grid(alpha=0.3, which="both")
fig.tight_layout()
fig.savefig(os.path.join(IMG, "bias_noise.png"), dpi=150)

# 4. start-up
fig, ax = plt.subplots(figsize=(7, 3.6))
for o, col, ls, lab in ((oA, BLUE, "-", "Ap"), (oB, ORANGE, "--", "B")):
    t, i = o["startup_wave"]
    k = t > 0.1e-6   # drop the first step: Vo charging MO's drain capacitance at the uic start
    t, i = t[k], i[k]
    ax.plot(t * 1e6, i * 1e6, color=col, ls=ls, label=lab)
ax.set_xlabel("time, µs (VDD 0 → 1.2 V in 10 µs)")
ax.set_ylabel("DAC current, µA")
ax.set_title("Start-up, tt, 30 °C, RC filter in")
ax.legend(fontsize=8)
ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(IMG, "bias_startup.png"), dpi=150)
print("wrote docs/img/bias_null_sweep.png, bias_ring_drift.png, bias_noise.png, bias_startup.png")
