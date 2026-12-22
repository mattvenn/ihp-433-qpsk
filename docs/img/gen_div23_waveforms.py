#!/usr/bin/env python3
"""What a /2/3 cell does: /2 = toggle on every clock rise; /3 = hold for one extra clock (one 'swallowed' cycle).
Run: python3 docs/img/gen_div23_waveforms.py"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BLUE, ORANGE = "#1f77b4", "#ff7f0e"
n = 12
t = np.arange(0, n + 1e-9, 0.001)
clk = ((t % 1) < 0.5).astype(float)


def wave(edges):
    """level that toggles at each listed clock-rise index"""
    y = np.zeros_like(t)
    lvl = 0
    for k in range(n):
        if k in edges:
            lvl = 1 - lvl
        y[(t >= k) & (t < k + 1)] = lvl
    return y


d2 = wave(set(range(1, n)))                    # toggles every clock: /2
d3 = wave({1, 2, 4, 5, 7, 8, 10, 11})          # toggles, toggles, holds: /3 (pulse widths 2+1? show as period 3)
# /3 drawn as: high 1, low 2 (it holds low for one extra clock), period = 3 clocks
fig, ax = plt.subplots(figsize=(10, 4.2), facecolor="white")
off = [4.2, 2.6, 1.0]
ax.plot(t, clk * 0.9 + off[0], color="black", lw=1.8)
ax.plot(t, d2 * 0.9 + off[1], color=BLUE, lw=2)
ax.plot(t, d3 * 0.9 + off[2], color=ORANGE, lw=2, ls="-")
for k in range(n):
    ax.axvline(k, color="0.85", lw=0.8, zorder=0)
ax.text(-0.3, off[0] + 0.4, "input clock\n(1.74 GHz, 575 ps)", ha="right", va="center", fontsize=10)
ax.text(-0.3, off[1] + 0.4, "÷2: toggles on\nevery clock rise", ha="right", va="center", fontsize=10, color=BLUE)
ax.text(-0.3, off[2] + 0.4, "÷3: every third\nclock it holds\n(skips a toggle)", ha="right", va="center", fontsize=10,
        color=ORANGE)
for k0 in (1, 3, 5, 7, 9):
    ax.annotate("", xy=(k0 + 2, off[1] - 0.15), xytext=(k0, off[1] - 0.15),
                arrowprops=dict(arrowstyle="<->", color=BLUE, lw=1))
ax.text(2, off[1] - 0.45, "2 clocks", ha="center", fontsize=9, color=BLUE)
for k0 in (1, 4, 7, 10):
    if k0 + 3 <= n:
        ax.annotate("", xy=(k0 + 3, off[2] - 0.15), xytext=(k0, off[2] - 0.15),
                    arrowprops=dict(arrowstyle="<->", color=ORANGE, lw=1))
ax.text(2.5, off[2] - 0.45, "3 clocks", ha="center", fontsize=9, color=ORANGE)
for k0 in (3, 6, 9):
    ax.text(k0, off[2] + 0.12, "hold", ha="center", fontsize=8, color=ORANGE)
ax.set_xlim(-4.2, n)
ax.set_ylim(0.3, 5.4)
ax.axis("off")
ax.set_title("A ÷2/3 cell: a toggling flip-flop that can be told to hold for one extra clock", fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "div23_waveforms.png"), dpi=120, facecolor="white")
