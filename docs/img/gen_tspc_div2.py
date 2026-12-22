#!/usr/bin/env python3
"""TSPC flip-flop as four inverting stages, with the /2 feedback proposed from X. Run: python3 docs/img/gen_tspc_div2.py"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BLUE, ORANGE = "#1f77b4", "#ff7f0e"
fig, ax = plt.subplots(figsize=(11, 3.6), facecolor="white")
xs = [2.0, 4.4, 6.8, 9.2]
labels = ["stage 1\nPMOS clock", "stage 2\nPMOS clock", "stage 3\nNMOS clock", "stage 4\nNMOS clock"]
cols = [BLUE, BLUE, ORANGE, ORANGE]
for x, l, c in zip(xs, labels, cols):
    ax.add_patch(FancyBboxPatch((x - 0.7, 1.6), 1.4, 1.0, boxstyle="round,pad=0.02", fc="white", ec=c, lw=2))
    ax.text(x, 2.1, l, ha="center", va="center", fontsize=10)
nodes = ["D", "A", "B", "X", "Q"]
px = [0.6, 3.2, 5.6, 8.0, 10.6]
for i, (n, x) in enumerate(zip(nodes, px)):
    ax.text(x, 2.45, n, ha="center", fontsize=13, weight="bold")
for x0, x1 in zip([0.6, 2.7, 5.1, 7.5, 9.9], [1.3, 3.7, 6.1, 8.5, 10.8]):
    ax.annotate("", xy=(x1, 2.1), xytext=(x0, 2.1), arrowprops=dict(arrowstyle="->", lw=1.8))
ax.text(0.1, 2.1, "input", ha="right", va="center", fontsize=10)
ax.text(11.0, 2.1, "output", ha="left", va="center", fontsize=10)
ax.add_patch(FancyBboxPatch((1.1, 1.35), 4.6, 1.55, boxstyle="round,pad=0.02", fill=False, ec=BLUE, lw=1, ls="--"))
ax.text(3.4, 3.05, "latch 1: transparent when clk LOW", ha="center", fontsize=10, color=BLUE)
ax.add_patch(FancyBboxPatch((5.9, 1.35), 4.6, 1.55, boxstyle="round,pad=0.02", fill=False, ec=ORANGE, lw=1, ls="--"))
ax.text(8.2, 3.05, "latch 2: transparent when clk HIGH", ha="center", fontsize=10, color=ORANGE)
ax.plot([8.0, 8.0, 0.6, 0.6], [2.1, 0.7, 0.7, 2.1], color="black", lw=1.8, ls=":")
ax.text(4.3, 0.45, "proposed /2 feedback: X back to D (X is the inverse of Q)", ha="center", fontsize=10)
ax.set_xlim(-0.8, 12.2); ax.set_ylim(0.2, 3.4); ax.axis("off")
fig.tight_layout()
fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "tspc_div2.png"), dpi=120, facecolor="white")
