#!/usr/bin/env python3
"""Teaching sketch (not simulated): where the two PMOS switch gates cross, and whether a switch is on there.
    tools/osic-mac python3 docs/img/gen_gate_crossing.py"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

t = np.linspace(0, 200, 801)                       # ps
ramp = lambda t0, tr: np.clip((t - t0) / tr, 0, 1)
VON = 0.3                                          # a PMOS switch with its source near 0.7 V is on below about 0.3 V
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
cases = (("Gates cross at mid-supply (0.6 V)", 60, 60, 60, 60),
         ("Gates cross low: fast fall, slow and late rise", 50, 30, 70, 70))
for a, (title, tf0, tf, tr0, tr) in zip(ax, cases):
    fall = 1.2 * (1 - ramp(tf0, tf))               # gate of the switch turning ON
    rise = 1.2 * ramp(tr0, tr)                     # gate of the switch turning OFF
    a.plot(t, fall, "-", color="tab:blue", lw=2, label="gate A falling: switch A turning on")
    a.plot(t, rise, "--", color="tab:orange", lw=2, label="gate B rising: switch B turning off")
    a.axhspan(0, VON, color="tab:blue", alpha=0.08)
    a.axhline(VON, color="0.4", lw=0.8, ls=":")
    a.text(198, VON + 0.03, "below here a PMOS switch is on", ha="right", fontsize=8)
    i = np.argmin(np.abs(fall - rise) + (t < 40) * 9)
    a.plot(t[i], fall[i], "ko")
    a.annotate(f"crossing at {fall[i]:.2f} V", (t[i], fall[i]), (t[i] + 25, fall[i] + 0.35), fontsize=9,
               arrowprops=dict(arrowstyle="->", color="0.3"))
    both_off = (fall > VON) & (rise > VON) & (t > 40) & (t < 160)
    both_on = (fall < VON) & (rise < VON) & (t > 40) & (t < 160)
    if both_off.any():
        a.axvspan(t[both_off][0], t[both_off][-1], color="tab:orange", alpha=0.15)
        a.text(t[both_off].mean(), 1.28, "both switches OFF\n(gap)", ha="center", fontsize=8.5, color="tab:orange")
    if both_on.any():
        a.axvspan(t[both_on][0], t[both_on][-1], color="tab:blue", alpha=0.15)
        a.text(t[both_on].mean(), 1.28, "both ON\n(overlap)", ha="center", fontsize=8.5, color="tab:blue")
    a.set_title(title, fontsize=10)
    a.set_xlabel("time (ps)")
    a.set_ylim(-0.05, 1.45)
    a.grid(alpha=0.3)
ax[0].set_ylabel("gate voltage (V)")
ax[0].legend(fontsize=8, loc="center left")
fig.suptitle("The two PMOS switch gates during one UP edge (sketch; switch source at about 0.7 V)", fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gate_crossing.png"), dpi=130)
