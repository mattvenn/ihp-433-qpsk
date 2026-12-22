#!/usr/bin/env python3
"""Teaching sketch (not simulated): charge per cycle against phase error, with and without a dead zone.
    tools/osic-mac python3 docs/img/gen_pfd_deadzone.py"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

I = 204e-6
dt = np.linspace(-100e-12, 100e-12, 801)
ideal = I * dt
dz = 30e-12                                    # an illustrative dead zone of +-30 ps
dead = np.where(np.abs(dt) < dz, 0, I * (dt - np.sign(dt) * dz))

fig, ax = plt.subplots(1, 2, figsize=(11, 4.4))
a = ax[0]
a.plot(dt * 1e12, ideal * 1e15, "k-", lw=2, label="long enough reset: Q = I·dt, a straight line")
a.plot(dt * 1e12, dead * 1e15, "--", color="tab:orange", lw=2, label="reset too short: flat near zero (dead zone)")
a.axvspan(-dz * 1e12, dz * 1e12, color="tab:orange", alpha=0.1)
a.annotate("dead zone: a phase error here\ngives no charge, so the loop\ncan't see it and the phase wanders",
           (0, 0), (-95, 12), fontsize=8.5, arrowprops=dict(arrowstyle="->", color="0.4"))
a.set_xlabel("phase error dt (ps): UP longer than DN")
a.set_ylabel("charge into Vctrl per cycle (fC)")
a.set_title("Charge per cycle against phase error (sketch)")
a.legend(fontsize=8, loc="lower right")
a = ax[1]
for y, st, c, lab in ((ideal, "-", "k", "long enough"), (dead, "--", "tab:orange", "dead zone")):
    g = np.gradient(y, dt) / I
    a.plot(dt * 1e12, g, st, color=c, lw=2, label=lab)
a.set_ylim(-0.1, 1.2)
a.set_xlabel("phase error dt (ps)")
a.set_ylabel("slope dQ/d(dt) ÷ I  (1 = full gain)")
a.set_title("The same as slope: what to measure in the sweep")
a.annotate("pick the shortest reset whose\nslope stays near 1 right through 0,\nat every corner, plus margin",
           (0, 1.0), (-95, 0.55), fontsize=8.5, arrowprops=dict(arrowstyle="->", color="0.4"))
a.legend(fontsize=8, loc="lower right")
for x in ax:
    x.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pfd_deadzone.png"), dpi=130)
