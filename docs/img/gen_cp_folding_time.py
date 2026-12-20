"""Charge-pump mismatch folding, in time: the sigma-delta's phase error at the PFD (top), and the charge per cycle
low-passed at 50 kHz (well inside the loop bandwidth) for a matched charge pump and one with UP
10 % stronger (bottom). Writes docs/img/cp_folding_time.png."""
import os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import signal

T_VCO_NS, N_S, frac = 1e3 / 1735.68, 60000, 0.4272
rng = np.random.default_rng(1)
x = frac + 1e-6 * rng.standard_normal(N_S)
a1 = a2 = a3 = 0.0; c2p = c3p = c3pp = 0; y = np.empty(N_S)
for n in range(N_S):
    a1 += x[n]; c1 = int(a1 >= 1); a1 -= c1
    a2 += a1; c2 = int(a2 >= 1); a2 -= c2
    a3 += a2; c3 = int(a3 >= 1); a3 -= c3
    y[n] = c1 + (c2 - c2p) + (c3 - 2 * c3p + c3pp); c2p = c2; c3pp = c3p; c3p = c3
err = np.cumsum(y - x); err -= err.mean()             # VCO periods
e_ns = err * T_VCO_NS
blue, orange = "#1f77b4", "#ff7f0e"
w = 2000
bb, aa = signal.butter(4, 50e3, fs=25e6)             # a steep 50 kHz low-pass: the slow part only
avg = lambda q: signal.filtfilt(bb, aa, q) * 1e3      # ns -> ps
q_m = e_ns.copy()
q_x = np.where(e_ns > 0, 1.10 * e_ns, e_ns)
t_us = np.arange(N_S) * 0.04
s = slice(w, N_S - w)
fig, (a, b) = plt.subplots(2, 1, figsize=(9, 6.4), sharex=False)
a.plot(t_us[:2500], e_ns[:2500], color="black", lw=0.4)
a.set_ylabel("divided edge vs\nreference (ns)")
a.set_title("Top: the sigma-delta's timing error, every 40 ns cycle (fast, both signs; first 100 us)")
b.plot(t_us[s], avg(q_m)[s], color=blue, lw=1.6, label="matched: average stays at 0")
b.plot(t_us[s], avg(q_x)[s] - avg(q_x)[s].mean(), color=orange, lw=1.6, ls="--",
       label="UP 10 % stronger: average wanders (fixed offset removed)")
b.axhline(0, color="0.5", lw=0.8)
b.set_ylabel("slow part of the charge\nper cycle (ps x I_cp)")
b.set_xlabel("time (us)")
b.set_title("Bottom: what is left below 50 kHz, inside the loop bandwidth, which the loop follows")
b.legend(fontsize=9, loc="upper right")
for ax in (a, b):
    ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cp_folding_time.png"), dpi=150, facecolor="white")
