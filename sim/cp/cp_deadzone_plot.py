#!/usr/bin/env python3
"""docs/img/cp_deadzone.png from sim/cp/results/cp_deadzone.json.
    tools/osic-mac python3 sim/cp/cp_deadzone_plot.py"""
import json
import os
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt   # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cplib import RESULTS, IMG   # noqa: E402

r = json.load(open(os.path.join(RESULTS, "cp_deadzone.json")))
TR = [50, 75, 100, 150, 200, 300]
fig, ax = plt.subplots(1, 2, figsize=(11, 4.4))
for c, col, ls in (("tt", "k", "-"), ("ss", "tab:blue", "--"), ("ff", "tab:orange", "-.")):
    ax[0].plot(TR, [r[f"{c}_{t}"]["gain"][0] for t in TR], ls, color=col, marker="o", label=c)
    ax[1].plot(TR, [r[f"{c}_{t}"]["i_eff"] * 1e6 for t in TR], ls, color=col, marker="o", label=c)
ax[0].axhline(1, color="0.5", lw=0.8)
ax[0].axhspan(0.99, 1.01, color="tab:blue", alpha=0.08)
ax[0].set_ylim(0.9, 1.16)
ax[0].set_xlabel("reset time t_rst (ps)")
ax[0].set_ylabel("gain within ±10 ps ÷ gain over ±100 ps")
ax[0].set_title("Near zero phase error the gain is HIGHER, not lower:\nno dead zone, but a kink that fades above ~150 ps")
ax[1].set_xlabel("reset time t_rst (ps)")
ax[1].set_ylabel("effective pump current over ±100 ps (µA)")
ax[1].set_title("Effective current also falls towards the DC value\nas the reset gets longer")
for a in ax:
    a.grid(alpha=0.3)
    a.legend(fontsize=8)
fig.suptitle("Charge pump against PFD reset time: VDD 1.2 V, Vctrl 0.6 V, 27 °C, ideal 30 ps drive edges", fontsize=10)
fig.tight_layout()
fig.savefig(os.path.join(IMG, "cp_deadzone.png"), dpi=130)
