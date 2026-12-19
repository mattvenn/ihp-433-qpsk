#!/usr/bin/env python3
"""Teaching figure: why the loop bandwidth goes where the ring's and the reference path's phase noise cross.
Illustrative numbers only (not this design): ring L = -100 dBc/Hz at 1 MHz, -20 dB/decade; reference path (already
x N) flat -100 dBc/Hz. Output = ref x |H|^2 + ring x |1 - H|^2, H a second-order type-II-like low-pass (zeta 0.7).
    tools/osic-mac python3 model/pll_bw_tradeoff.py  ->  docs/img/pll_bw_tradeoff.png
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
f = np.logspace(3, 8, 600)
ring = 10 ** ((-100 - 20 * np.log10(f / 1e6)) / 10)
ref = np.full_like(f, 10 ** (-100 / 10))
fig, ax = plt.subplots(figsize=(8.5, 5))
ax.semilogx(f, 10 * np.log10(ring), color="0.6", lw=1.5, ls=":", label="ring alone (free running)")
ax.semilogx(f, 10 * np.log10(ref), color="0.6", lw=1.5, ls="-.", label="reference path alone (× N)")
for fbw, col, st in ((0.2e6, "#1f77b4", "--"), (1e6, "black", "-"), (5e6, "#ff7f0e", "--")):
    wn, z = 2 * np.pi * fbw / 2.0, 0.7
    s = 1j * 2 * np.pi * f
    H = (2 * z * wn * s + wn ** 2) / (s ** 2 + 2 * z * wn * s + wn ** 2)
    out = ref * np.abs(H) ** 2 + ring * np.abs(1 - H) ** 2
    rms = np.sqrt(2 * np.trapezoid(out, f)) * 180 / np.pi
    ax.semilogx(f, 10 * np.log10(out), color=col, ls=st, lw=2.2,
                label=f"PLL output, bandwidth {fbw/1e6:g} MHz: {rms:.2f}° rms (1 kHz-100 MHz)")
ax.axvline(1e6, color="0.8", lw=1)
ax.text(1.1e6, -138, "the two cross\nat 1 MHz", fontsize=9)
ax.set_ylim(-150, -60)
ax.set_xlabel("offset from the carrier (Hz)")
ax.set_ylabel("phase noise L(f) (dBc/Hz)")
ax.set_title("Loop bandwidth: inside it the output follows the reference path, outside it the ring\n"
             "(illustrative numbers, not this design)")
ax.grid(True, which="both", alpha=0.3)
ax.legend(fontsize=8, loc="lower left")
fig.tight_layout()
fig.savefig(os.path.join(REPO, "docs", "img", "pll_bw_tradeoff.png"), dpi=150, facecolor="white")
