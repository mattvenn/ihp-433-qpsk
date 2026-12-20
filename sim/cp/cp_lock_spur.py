#!/usr/bin/env python3
"""Is Vctrl's non-periodic ripple in lock from the simulator? Compares runs started in lock (cp_lock.py --locked) at
normal and tight time steps: spectrum of Vctrl over the last 50 reference cycles (2 us), the 25 MHz harmonics and the
level between them. Spur at the carrier from harmonic k: 20 log10(Kvco A_k / (k f_ref) / 2) - 12 dB (/4).
Writes docs/img/cp_lock_spur.png.

    tools/osic-mac python3 sim/cp/cp_lock_spur.py
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt   # noqa: E402
import numpy as np   # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cplib import RESULTS, IMG   # noqa: E402

import argparse
ap = argparse.ArgumentParser()
ap.add_argument("--cycles", type=int, default=50)
ap.add_argument("--runs", default="std,tight")
A = ap.parse_args()
F, NC = 25e6, A.cycles
RUNS = [("cp_lock_tt_1.2_locked_std", "time step ≤ 200 ps, reltol 1e-4", "tab:orange", "-"),
        ("cp_lock_tt_1.2_locked_tight", "time step ≤ 5 ps, reltol 1e-5", "k", "-"),
        ("cp_lock_tt_1.2_locked_tight10", "time step ≤ 5 ps, reltol 1e-5, 10 µs run", "tab:blue", "-")]
RUNS = [x for x in RUNS if x[0].rsplit("_", 1)[1] in A.runs.split(",")]
fig, ax = plt.subplots(2, 1, figsize=(9, 8))
for name, lab, col, ls in RUNS:
    fn = os.path.join(RESULTS, name + ".json")
    if not os.path.exists(fn):
        print("missing", name)
        continue
    r = json.load(open(fn))
    t, vc = np.array(r["t"]), np.array(r["vctrl"])
    t1 = r["t_on"] + np.floor((t[-1] - r["t_on"]) * F) / F
    t0 = t1 - NC / F
    g = np.linspace(t0, t1, NC * 2000, endpoint=False)
    v = np.interp(g, t, vc)
    v = v - np.polyval(np.polyfit(g - t0, v, 1), g - t0)
    X = np.abs(np.fft.rfft(v)) / len(v) * 2
    fx = np.fft.rfftfreq(len(v), g[1] - g[0])
    harm = np.arange(len(X)) % NC == 0
    near = (fx > 5e6) & (fx < 200e6) & ~harm
    print(f"{name}: {lab}")
    for k in (1, 2, 3, 4):
        a = X[NC * k]
        print(f"  {k*25:3d} MHz: {a*1e6:7.2f} uV, spur at the carrier {20*np.log10(r['kvco']*a/(k*F)/2)-12:6.1f} dBc")
    print(f"  between harmonics, 5-200 MHz: median {np.median(X[near])*1e6:.2f} uV, max {X[near].max()*1e6:.2f} uV")
    ax[0].semilogx(fx[1:] / 1e6, 20 * np.log10(X[1:] + 1e-12), ls, color=col, lw=1, label=lab)
    tw = (t > t1 - 0.12e-6) & (t < t1)
    ax[1].plot((t[tw] - t1) * 1e9, (vc[tw] - vc[tw].mean()) * 1e3, ls, color=col, lw=1, label=lab)
for k in range(1, 9):
    ax[0].axvline(k * 25, color="tab:blue", ls=":", lw=0.8)
ax[0].set_xlim(5, 1000)
ax[0].set_xlabel("frequency (MHz)")
ax[0].set_ylabel("Vctrl amplitude (dBV)")
ax[0].set_title(f"Vctrl in lock, last {NC} reference cycles (dotted: 25 MHz harmonics)")
ax[0].legend(fontsize=8)
ax[1].set_xlabel("time before the end (ns)")
ax[1].set_ylabel("Vctrl − mean (mV)")
ax[1].set_title("The last three cycles")
ax[1].legend(fontsize=8)
for a in ax:
    a.grid(True, which="both", alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(IMG, "cp_lock_spur.png"), dpi=120)
print("wrote cp_lock_spur.png")
