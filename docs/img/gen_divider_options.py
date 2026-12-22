#!/usr/bin/env python3
"""Two places the feedback divider can take its input: the ring (A) or the /4 output (B). Run: python3 docs/img/gen_divider_options.py"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BLUE, ORANGE = "#1f77b4", "#ff7f0e"


def box(ax, x, y, w, h, txt, col="black"):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02", fc="white", ec=col, lw=2))
    ax.text(x, y, txt, ha="center", va="center", fontsize=10, color="black")


def arrow(ax, x0, y0, x1, y1, col="black", txt=None, dx=0, dy=0.12):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="->", color=col, lw=1.8))
    if txt:
        ax.text((x0 + x1) / 2 + dx, (y0 + y1) / 2 + dy, txt, ha="center", fontsize=9, color=col)


fig, axs = plt.subplots(2, 1, figsize=(10, 7), facecolor="white")
for ax, (title, col, frm, div, step) in zip(axs, [
        ("A: divider fed from the ring (1.74 GHz)", BLUE, "ring", "÷ 69.43\nfirst stage at 1.74 GHz\n(custom cell)",
         "one step = one ring cycle = 575 ps"),
        ("B: divider fed from the ÷4 output (434 MHz)", ORANGE, "div4", "÷ 17.36\nfirst stage at 434 MHz\n(standard cells)",
         "one step = one 434 MHz cycle = 2300 ps")]):
    ax.set_xlim(0, 10); ax.set_ylim(0, 4); ax.axis("off"); ax.set_facecolor("white")
    ax.set_title(title, fontsize=12, color=col, loc="left")
    box(ax, 1.0, 3.0, 1.4, 0.7, "25 MHz\nreference")
    box(ax, 3.0, 3.0, 1.4, 0.7, "PFD +\ncharge pump")
    box(ax, 5.0, 3.0, 1.4, 0.7, "loop\nfilter")
    box(ax, 7.0, 3.0, 1.4, 0.7, "ring VCO\n1.74 GHz")
    box(ax, 9.0, 3.0, 1.2, 0.7, "÷4\n(I / Q)")
    arrow(ax, 1.7, 3.0, 2.3, 3.0)
    arrow(ax, 3.7, 3.0, 4.3, 3.0)
    arrow(ax, 5.7, 3.0, 6.3, 3.0)
    arrow(ax, 7.7, 3.0, 8.4, 3.0)
    ax.text(9.0, 3.6, "434 MHz carrier to the TX", ha="center", fontsize=9)
    box(ax, 5.0, 1.0, 2.6, 0.95, div, col)
    xs = 7.0 if frm == "ring" else 9.0
    y0 = 2.65
    ax.plot([xs, xs], [y0, 1.0], color=col, lw=1.8)
    arrow(ax, xs, 1.0, 6.3, 1.0, col)
    ax.plot([3.7, 3.0], [1.0, 1.0], color=col, lw=1.8)
    arrow(ax, 3.0, 1.0, 3.0, 2.65, col, "divided edge\n(about 25 MHz)", dx=-0.9, dy=-0.2)
    ax.text(5.0, 0.2, step, ha="center", fontsize=10, color=col)
fig.tight_layout()
fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "divider_options.png"), dpi=120, facecolor="white")
