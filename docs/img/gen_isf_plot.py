"""Plot the ring's impulse sensitivity function (ISF) from sim/pn/isf.py's saved data.
Usage: python3 docs/img/gen_isf_plot.py [tag]   (reads sim/pn/results/isf_<tag>_{0,vg}.csv, default tag wp5)"""
import csv, sys, os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

tag = sys.argv[1] if len(sys.argv) > 1 else "wp5"
here = os.path.dirname(os.path.abspath(__file__))
res = os.path.join(here, "..", "..", "sim", "pn", "results")
def load(n):
    r = list(csv.DictReader(open(os.path.join(res, f"isf_{tag}_{n}.csv"))))
    return (np.array([float(x["phi"]) for x in r]), np.array([float(x["g_rad_per_C"]) for x in r]),
            np.array([float(x["v_before"]) for x in r]))
phi, g0, v = load("0")
_, gv, _ = load("vg")
# two cycles, so the low stretch that wraps past x = 1 shows in one piece
phi = np.concatenate([phi, phi + 2 * np.pi]); g0, gv, v = (np.tile(a, 2) for a in (g0, gv, v))
blue, orange = "#1f77b4", "#ff7f0e"
fig, ax = plt.subplots(figsize=(9, 5.8))
ax.plot(phi / (2 * np.pi), g0 / 1e13, color=blue, marker="o", ms=4, label="charge into the node from ground (PMOS noise)")
ax.plot(phi / (2 * np.pi), gv / 1e13, color=orange, marker="s", ms=4, ls="--",
        label="charge from vg into the node (NMOS noise, vg-referred)")
ax.axhline(0, color="black", lw=0.8)
for g, c in ((g0, blue), (gv, orange)):
    ax.axhline(g.mean() / 1e13, color=c, lw=1, ls=":")
ax.text(2.0, g0.mean() / 1e13, f" mean {g0.mean()/1e13:.2f}", color=blue, va="center", fontsize=9)
ax.text(2.0, gv.mean() / 1e13, f" mean {gv.mean()/1e13:.2f}", color=orange, va="center", fontsize=9)
ax.set_xlabel("moment of the charge kick, cycles (period 0.59 ns)")
ax.set_ylabel("phase shift per charge (10$^{13}$ rad/C)")
ax.set_xlim(0, 2)
for x0, x1, lab in ((0.33, 0.55, "sitting high"), (0.78, 1.10, "sitting low"), (1.33, 1.55, "sitting high"), (1.78, 2.0, "sitting low")):
    ax.axvspan(x0, x1, color="0.9", zorder=0); ax.text((x0 + x1) / 2, 4.7, lab, ha="center", fontsize=8.5)
ax2 = ax.twinx()
ax2.plot(phi / (2 * np.pi), v, color="black", lw=1.2, ls="-.", label="node voltage (right axis)")
ax2.set_ylabel("node voltage (V)")
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=3, fontsize=8.5)
ax.set_title(f"Ring ISF, PMOS {tag[2:]} um, tt 27 C, 1.2 V, code 16 (dotted: averages, which set flicker upconversion)")
ax.title.set_fontsize(10)
ax.grid(alpha=0.3)
fig.tight_layout()
out = os.path.join(here, f"ring_isf_{tag}.png")
fig.savefig(out, dpi=150, facecolor="white"); print(out)
