#!/usr/bin/env python3
"""Fig. 1 of sim/reg/results/summary.md: the example ring regulator's schematic (sim/reg/reglib.py), drawn with
matplotlib (blue / orange / black on white). Written by Claude (AI), 2026-12-30.

    tools/osic-mac python3 sim/reg/plot_schematic.py
Figure: docs/img/reg_schematic.png
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "docs", "img", "reg_schematic.png")
B, O, K = "tab:blue", "tab:orange", "black"

fig, ax = plt.subplots(figsize=(15, 8.2), facecolor="white")
ax.set_xlim(0, 150)
ax.set_ylim(0, 82)
ax.axis("off")


def w(xs, ys, c=K, lw=1.6, ls="-"):
    ax.plot(xs, ys, color=c, lw=lw, ls=ls, solid_capstyle="round")


def dot(x, y, c=K):
    ax.plot([x], [y], "o", color=c, ms=4.5)


def t(x, y, s, c=K, size=9, ha="center", va="center", **kw):
    ax.text(x, y, s, color=c, fontsize=size, ha=ha, va=va, **kw)


def cap(x, y, label, c=K, gnd=True):
    """vertical capacitor, top plate at y; ground below."""
    w([x, x], [y + 2, y + 0.6], c)
    w([x - 2, x + 2], [y + 0.6, y + 0.6], c, 2.2)
    w([x - 2, x + 2], [y - 0.6, y - 0.6], c, 2.2)
    w([x, x], [y - 0.6, y - 3], c)
    if gnd:
        ground(x, y - 3)
    t(x + 2.8, y, label, c, 8, ha="left")


def ground(x, y):
    for k, hw in enumerate((1.6, 1.0, 0.4)):
        w([x - hw, x + hw], [y - 0.6 * k, y - 0.6 * k], K, 1.4)


def res_v(x, y0, y1, label, c=K):
    n = 6
    ys = [y0 + (y1 - y0) * k / (2 * n) for k in range(2 * n + 1)]
    xs = [x + (0 if k in (0, 2 * n) else (1.0 if k % 2 else -1.0)) for k in range(2 * n + 1)]
    w(xs, ys, c)
    t(x + 2, (y0 + y1) / 2, label, c, 8, ha="left")


def res_h(x0, x1, y, label, c=K):
    n = 6
    xs = [x0 + (x1 - x0) * k / (2 * n) for k in range(2 * n + 1)]
    ys = [y + (0 if k in (0, 2 * n) else (1.0 if k % 2 else -1.0)) for k in range(2 * n + 1)]
    w(xs, ys, c)
    t((x0 + x1) / 2, y + 2.4, label, c, 8)


def nmos(x, y, c=K, label=""):
    """NMOS: gate on the left at (x-4, y), drain up at (x, y+4), source down at (x, y-4)."""
    w([x - 4, x - 1.6], [y, y], c)
    w([x - 1.6, x - 1.6], [y - 2, y + 2], c, 2)
    w([x - 0.8, x - 0.8], [y - 2.4, y + 2.4], c, 2)
    w([x - 0.8, x, x], [y + 1.8, y + 1.8, y + 4], c)
    w([x - 0.8, x, x], [y - 1.8, y - 1.8, y - 4], c)
    ax.annotate("", xy=(x - 0.2, y - 1.8), xytext=(x - 0.8, y - 1.8), arrowprops=dict(arrowstyle="-|>", color=c, lw=1))
    if label:
        t(x + 1.5, y, label, c, 8, ha="left")


# rails
w([3, 147], [76, 76], O, 2.5)
t(4, 78.2, "VAPWR 3.3 V (2.97 V at ss, assumed -10 %)", O, 10, ha="left")
w([3, 147], [6, 6], K, 2.5)
t(4, 3.6, "local ground: the chip's VGND at the ring, shared with the digital (VAPWR, VDPWR and the ring all return here)",
  K, 9, ha="left")

# reference: VDPWR -> R_F -> vref, C_F
t(9, 60, "VDPWR\n1.2 V", B, 9)
w([12, 14], [60, 60], B)
res_h(14, 30, 60, "R_F  rhigh 0.5 × 620 µm, 2 MΩ", B)
w([30, 37], [60, 60], B)
dot(30, 60, B)
cap(30, 54, "", B)
t(28, 51, "C_F 5 pF\nhv NMOS\n10/10 × 12", B, 8, ha="right")
t(36, 62.2, "vref", B, 9)
t(22, 67.5, "reference: VDPWR low-passed at 16 kHz\n(board regulator 1.2 V ± 2 %)", B, 8)

# OTA
ota = Polygon([[40, 50], [40, 66], [56, 58]], closed=True, fill=False, ec=K, lw=1.8)
ax.add_patch(ota)
t(42, 62, "+", K, 12)
t(42, 54, "−", K, 14)
w([37, 40], [60, 60], B)

t(48, 58, "OTA", K, 9)
w([48, 48], [62, 76], O)
t(49, 70, "on VAPWR", O, 8, ha="left")
t(18, 40, "5-transistor OTA, hv devices:\nM1 / M2 NMOS 2 × 2/1 µm\nM3 / M4 PMOS 2/2 µm (mirror)\n"
  "MT tail 2/4 µm from hb, 2 µA\nDC gain 40 dB", K, 8)

# gate node, C_G
w([56, 70], [58, 58], K)
dot(64, 58)
t(64, 60.3, "vgp ≈ 2.1 V", K, 9)
cap(64, 50, "C_G 4.4 pF\nhv NMOS 10/10 × 10\n(dominant pole:\nunity gain 0.5-0.6 MHz)", K)

# pass device
nmos(74, 58, O, "MPASS  hv NMOS\n40 × 2/0.45 µm\nsource follower")
w([74, 74], [62, 76], O)
dot(74, 76, O)
w([74, 74], [54, 40], B, 2)
dot(74, 40, B)
t(76, 38.5, "vreg 1.2 V", B, 10, ha="left", weight="bold")

# feedback
w([74, 84], [40, 40], B, 2)
w([74, 74, 38, 38, 40], [40, 32, 32, 54, 54], B)
t(56, 30.5, "feedback: vreg to the OTA's − input (unity gain, no divider)", B, 8)

# C_OUT and bleed
dot(84, 40, B)
cap(84, 34, "C_OUT 28 pF\nlv NMOS 10/10 × 22", B)
w([84, 100], [40, 40], B, 2)
dot(96, 40, B)
w([96, 96], [40, 30], B)
ax.add_patch(plt.Circle((96, 27), 3, fill=False, ec=K, lw=1.5))
ax.annotate("", xy=(96, 25.2), xytext=(96, 28.8), arrowprops=dict(arrowstyle="-|>", color=K, lw=1.2))
w([96, 96], [24, 6], K)
t(92.5, 23.5, "MBL bleed 4 µA\nhv NMOS 2 × 2/4 µm", K, 8, ha="right")

# ring + feed
ax.add_patch(Rectangle((104, 44), 24, 14, fill=False, ec=B, lw=2))
t(116, 53, "5-stage ring\n(PMOS sources on vreg)", B, 9)
t(116, 46.5, "200 µA, K_r 450-550 MHz/V", B, 8)
w([100, 100, 116, 116], [40, 41, 41, 44], B, 2)
ax.add_patch(Rectangle((104, 18), 24, 16, fill=False, ec=K, lw=1.6))
t(116, 28.5, "feed: coarse DAC, base,\nfine leg (sinks from vg)", K, 9)
t(116, 21.5, "bias / fine-leg PMOS on VDPWR\n(K_f 2-3 MHz/V)", K, 8)
w([116, 116], [44, 34], K)
t(117, 39, "vg", K, 9, ha="left")
w([116, 116], [18, 6], K)
ax.add_patch(Rectangle((132, 18), 15, 16, fill=False, ec=K, lw=1.2, ls="--"))
t(139.5, 26, "clock tap\n(AC-coupled)\nstays on\nVDPWR", K, 8)
w([128, 132], [51, 51, ], K, 1, ":")
w([132, 132], [51, 34], K, 1, ":")

# bias
ax.add_patch(Rectangle((3, 14), 30, 14, fill=False, ec=K, lw=1.2))
t(18, 23.5, "bias B (on VDPWR): hv_ref 16 µA\ninto MHR, hv NMOS 8 × 2/4 µm", K, 8)
t(18, 17, "(the charge pump's own MHR: line hb)", K, 8)
w([33, 46], [21, 21], K, 1.0, "--")
t(39, 23, "hb", K, 9)
w([46, 48, 48], [21, 21, 54], K, 1.0, "--")
t(49, 48, "tail", K, 8, ha="left")
w([48, 92, 92, 93], [21, 21, 27, 27], K, 1.0, "--")
ax.set_title("Fig. 1. Example ring regulator from VAPWR (sim/reg/reglib.py): NMOS source follower from 3.3 V, error "
             "amplifier on 3.3 V, reference = filtered VDPWR", fontsize=11)
fig.tight_layout()
fig.savefig(OUT, dpi=130, facecolor="white")
print("Figure:", os.path.relpath(OUT, os.path.join(HERE, "..", "..")))
