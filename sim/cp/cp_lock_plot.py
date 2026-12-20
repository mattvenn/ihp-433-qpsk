#!/usr/bin/env python3
"""Figures from sim/cp/cp_lock.py: docs/img/cp_lock.png (whole run, one point per reference cycle) and
docs/img/cp_lock_zoom.png (a few cycles in lock: UP / DN pulses and the ripple on Vctrl).

    tools/osic-mac python3 sim/cp/cp_lock_plot.py [--name cp_lock_tt_1.2]
"""
import argparse
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt   # noqa: E402
import numpy as np   # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cplib import RESULTS, IMG   # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--name", default="cp_lock_tt_1.2")
ap.add_argument("--zoom", type=float, default=None, help="start of the zoom window, s (default: the last 0.4 us)")
A = ap.parse_args()
r = json.load(open(os.path.join(RESULTS, A.name + ".json")))
c = {k: np.array(x) for k, x in r["cyc"].items()}
t = c["t"] * 1e6
target = 0.6 + (c["nn"] - r["n0"]) * 25e6 / r["kvco"]

fig, ax = plt.subplots(4, 1, figsize=(10, 10), sharex=True)
ax[0].plot(t, c["vctrl"], "k-", label="Vctrl (average per reference cycle)")
ax[0].plot(t, target, "--", color="tab:orange", label="Vctrl needed for the divider ratio N")
ax[0].set_ylabel("V")
ax[0].legend(loc="lower right", fontsize=8)
ax[0].set_title("Closed loop with the transistor charge pump (both amplifiers real), tt, 1.2 V, 27 °C")
ax[1].plot(t, c["f_err"] / 1e6, "-", color="tab:blue")
ax[1].set_ylabel("VCO frequency error\n(MHz)")
ax[1].axhline(0, color="k", lw=0.5)
ax[2].plot(t, (c["dummy"] - c["vctrl"]) * 1e3, "-", color="tab:blue", label="dummy - Vctrl (buffer)")
ax[2].plot(t, (c["rep"] - c["vctrl"]) * 1e3, "--", color="tab:orange", label="replica node - Vctrl (replica loop)")
ax[2].set_ylabel("mV")
ax[2].set_ylim(-50, 50)
ax[2].legend(loc="upper right", fontsize=8)
a2 = ax[2].twinx()
a2.plot(t, c["pb"], ":", color="k", label="pb (UP source gate)")
a2.set_ylabel("pb (V), dotted")
ax[3].plot(t, (c["up"] - c["dn"]) * 1e12, "-", color="tab:blue")
ax[3].set_ylabel("UP - DN pulse width\n(ps)")
ax[3].set_xlabel("time (µs)")
ax[3].set_ylim(-1000, 1000)
for a in ax:
    a.grid(alpha=0.3)
    for ts, _ in r["steps"]:
        a.axvline(ts * 1e6, color="0.6", lw=0.8, ls="--")
    a.axvline(r["t_on"] * 1e6, color="0.6", lw=0.8, ls="--")
fig.tight_layout()
fig.savefig(os.path.join(IMG, "cp_lock.png"), dpi=120)

tw = np.array(r["t"])
A.zoom = A.zoom or tw[-1] - 0.17e-6
m = (tw >= A.zoom) & (tw < A.zoom + 0.16e-6)
fig, ax = plt.subplots(2, 1, figsize=(10, 5.5), sharex=True)
ax[0].plot(tw[m] * 1e9, np.array(r["up"])[m], "-", color="tab:blue", label="UP")
ax[0].plot(tw[m] * 1e9, np.array(r["dn"])[m], "--", color="tab:orange", label="DN")
ax[0].set_ylabel("V")
ax[0].legend(loc="upper right", fontsize=8)
ax[0].set_title(f"In lock, from {A.zoom*1e6:.0f} µs: the PFD's minimum pulses and the ripple they leave on Vctrl")
vc = np.array(r["vctrl"])[m]
ax[1].plot(tw[m] * 1e9, (vc - vc.mean()) * 1e3, "k-", label="Vctrl - mean")
ax[1].plot(tw[m] * 1e9, (np.array(r["dummy"])[m] - vc.mean()) * 1e3, ":", color="tab:blue", label="dummy - mean Vctrl")
ax[1].set_ylabel("mV")
ax[1].set_xlabel("time (ns)")
ax[1].legend(loc="upper right", fontsize=8)
for a in ax:
    a.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(IMG, "cp_lock_zoom.png"), dpi=120)
print("wrote cp_lock.png, cp_lock_zoom.png")
