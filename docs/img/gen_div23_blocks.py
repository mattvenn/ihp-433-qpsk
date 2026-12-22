#!/usr/bin/env python3
"""The /2/3 cell as two TSPC flip-flops: the main one (output) and the hold one. Run: python3 docs/img/gen_div23_blocks.py"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BLUE, ORANGE = "#1f77b4", "#ff7f0e"


def box(ax, x, y, w, h, txt, col):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.03", fc="white", ec=col, lw=2))
    ax.text(x, y, txt, ha="center", va="center", fontsize=10)


def arr(ax, pts, col="black"):
    xs, ys = zip(*pts)
    ax.plot(xs[:-1] + (xs[-1],), ys, color=col, lw=1.8)
    ax.annotate("", xy=pts[-1], xytext=pts[-2], arrowprops=dict(arrowstyle="->", color=col, lw=1.8))


fig, ax = plt.subplots(figsize=(10, 5.2), facecolor="white")
box(ax, 5.0, 3.6, 2.4, 1.1, "MAIN flip-flop\n(TSPC, 4 stages)", BLUE)
box(ax, 2.3, 3.6, 1.3, 0.9, "NOR", BLUE)
box(ax, 5.0, 1.2, 2.4, 1.1, "HOLD flip-flop\n(TSPC, 4 stages)\nfirst stage: ?", ORANGE)
arr(ax, [(2.95, 3.6), (3.8, 3.6)], BLUE)                       # NOR -> D
ax.text(3.35, 3.75, "D", fontsize=11, weight="bold")
arr(ax, [(6.2, 3.6), (8.6, 3.6)], BLUE)                        # Q out
ax.text(8.7, 3.6, "Q: output\n(to next cell)", va="center", fontsize=10)
ax.plot(7.0, 3.6, "o", color=BLUE)
arr(ax, [(7.0, 3.6), (7.0, 4.6), (1.3, 4.6), (1.3, 3.8), (1.65, 3.8)], BLUE)     # Q -> NOR
arr(ax, [(7.0, 3.6), (7.0, 2.3), (3.3, 2.3), (3.3, 1.35), (3.8, 1.35)], BLUE)    # Q -> hold flop
ax.text(3.0, 2.45, "Q", fontsize=11, color=BLUE, weight="bold")
arr(ax, [(0.6, 1.0), (3.8, 1.0)], "black")                    # ctl in
ax.text(0.5, 1.0, "ctl\n(slow, from the\nsigma-delta)", ha="right", va="center", fontsize=10)
arr(ax, [(6.2, 1.2), (7.8, 1.2), (7.8, 0.3), (1.0, 0.3), (1.0, 3.4), (1.65, 3.4)], ORANGE)   # hold -> NOR
ax.text(4.2, 0.08, "hold (one ring clock wide)", fontsize=10, color=ORANGE)
box(ax, 5.0, 5.4, 3.4, 0.6, "ring clock, 1.74 GHz, to both flip-flops", "black")
ax.set_xlim(-1.6, 10.6); ax.set_ylim(-0.2, 5.9); ax.axis("off")
fig.tight_layout()
fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "div23_blocks.png"), dpi=120, facecolor="white")
