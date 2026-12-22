#!/usr/bin/env python3
"""One TSPC building block: an inverter with only an NMOS clock switch. Run: python3 docs/img/gen_tspc_stage.py"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, ORANGE = "#1f77b4", "#ff7f0e"


def mos(ax, x, y, kind, gate, col):
    """vertical MOS at (x, y): channel from y-0.35 to y+0.35, gate on the left"""
    ax.plot([x, x], [y - 0.35, y + 0.35], color="black", lw=2.5)                 # channel
    ax.plot([x - 0.12, x - 0.12], [y - 0.25, y + 0.25], color=col, lw=2.5)        # gate plate
    gx = x - 0.12 - (0.12 if kind == "p" else 0)
    if kind == "p":
        ax.add_patch(plt.Circle((x - 0.18, y), 0.06, fill=False, ec=col, lw=2))   # bubble
    ax.plot([gx - 0.6, gx], [y, y], color=col, lw=2)
    ax.text(gx - 0.65, y, gate, ha="right", va="center", fontsize=11, color=col)
    ax.text(x + 0.12, y, ("PMOS" if kind == "p" else "NMOS"), ha="left", va="center", fontsize=9, color="0.3")


def stage(ax, x, inp, out, note=None):
    ax.plot([x - 0.4, x + 0.4], [5.0, 5.0], color="black", lw=2.5); ax.text(x, 5.15, "VDD", ha="center", fontsize=11)
    ax.plot([x, x], [5.0, 4.35], color="black", lw=2)
    mos(ax, x, 4.0, "p", inp, BLUE)
    ax.plot([x, x], [3.65, 2.65], color="black", lw=2)
    ax.plot([x, x + 0.9], [3.15, 3.15], color="black", lw=2); ax.plot(x, 3.15, "ko", ms=6)
    ax.text(x + 1.0, 3.15, out, va="center", fontsize=12, weight="bold")
    mos(ax, x, 2.3, "n", "clk", ORANGE)
    ax.plot([x, x], [1.95, 1.45], color="black", lw=2)
    mos(ax, x, 1.1, "n", inp, BLUE)
    ax.plot([x, x], [0.75, 0.3], color="black", lw=2)
    ax.plot([x - 0.4, x + 0.4], [0.3, 0.3], color="black", lw=2.5); ax.text(x, 0.0, "GND", ha="center", fontsize=11)


fig2, ax2 = plt.subplots(figsize=(9, 6.5), facecolor="white")
stage(ax2, 2.0, "in", "X")
stage(ax2, 6.2, "X", "out")
ax2.set_xlim(0, 8.4); ax2.set_ylim(-0.3, 5.5); ax2.axis("off")
ax2.set_title("Two NMOS-clocked stages in a row, same clk: stage 1 makes X, stage 2 takes X and makes out", fontsize=11)
fig2.tight_layout()
fig2.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tspc_two_stages.png"), dpi=120, facecolor="white")

fig, ax = plt.subplots(figsize=(5.5, 6.5), facecolor="white")
x = 2.0
ax.plot([x - 0.4, x + 0.4], [5.0, 5.0], color="black", lw=2.5); ax.text(x, 5.15, "VDD", ha="center", fontsize=11)
ax.plot([x, x], [5.0, 4.35], color="black", lw=2)
mos(ax, x, 4.0, "p", "input", BLUE)
ax.plot([x, x], [3.65, 2.65], color="black", lw=2)
ax.plot([x, x + 0.9], [3.15, 3.15], color="black", lw=2); ax.plot(x, 3.15, "ko", ms=6)
ax.text(x + 1.0, 3.15, "out", va="center", fontsize=12, weight="bold")
mos(ax, x, 2.3, "n", "clk", ORANGE)
ax.plot([x, x], [1.95, 1.45], color="black", lw=2)
mos(ax, x, 1.1, "n", "input", BLUE)
ax.plot([x, x], [0.75, 0.3], color="black", lw=2)
ax.plot([x - 0.4, x + 0.4], [0.3, 0.3], color="black", lw=2.5); ax.text(x, 0.0, "GND", ha="center", fontsize=11)
ax.set_xlim(0, 4.2); ax.set_ylim(-0.3, 5.5); ax.axis("off")
ax.set_title("Inverter with only an NMOS clock switch", fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tspc_stage.png"), dpi=120, facecolor="white")
