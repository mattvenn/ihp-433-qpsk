#!/usr/bin/env python3
"""Self-heating while transmitting, and what it does to the ring frequency with two bias references.

Power from the GF180 FSK radio (gf-433-oscillator docs): TX driver 12.6 mA at 3.3 V = 41.6 mW, +6.3 dBm (4.3 mW)
delivered to the dipole, ring and the rest a few mW: about 40 mW dissipated on chip. Assume this radio ends up
similar (Matt, 2026-12-13).

Thermal model (all assumptions, none measured):
  - die: silicon 2.5 x 2.5 x 0.25 mm, heat capacity 1.63 J/(cm^3 K) -> C_die
  - die to package paddle: R_jc = 5 K/W
  - package (QFN-like) + nearby board: C_pkg = 0.1 J/K, to ambient R_ca = theta_JA - R_jc, theta_JA 30 or 60 K/W
  - local hot spot: the TX driver is a ~50 um source; the PLL sits ~300 um away. Extra rise there over the die
    average: P / (2 pi k r), k_Si = 150 W/(m K); settles within about a millisecond (diffusion over 300 um).
Ring drift per degree (this project): plain constant-gm reference (PTAT branch alone, +4430 ppm/C on 220 uA at
6.5 MHz/uA) plus the ring's own +0.45 MHz/C -> about +6.8 MHz/C; reference B: under 0.15 MHz/C (worst corner,
sim/bias/results/summary.md). Fine leg range: 15.6 MHz worst case.

Checks (2026-12-13): steady state = P x theta_JA (0.04 W x 30 / 60 K/W = 1.2 / 2.4 K; the model adds the 0.14 K hot
spot). Published 64-pin QFN theta_JA 24-33 K/W on a JEDEC 4-layer board with the pad soldered (TI LMK03806 WQFN-64,
Microchip VQFN-64); roughly double without a soldered pad or on a simple board. Die-attach time constants are
milliseconds (arXiv 0801.1007); the die tracks the package for slow changes (ADI thermal-transient note). Unknown:
whether the TT breakout solders the exposed pad. Best check: log the FSK radio's frequency while transmitting
continuously for a minute.

    tools/osic-mac python3 model/self_heating.py   ->  docs/img/self_heating.png
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = 40e-3
C_DIE = 1.63e6 * (2.5e-3 * 2.5e-3 * 0.25e-3)
R_JC, C_PKG = 5.0, 0.1
K_SI, R_LOCAL = 150.0, 300e-6
DT_LOCAL = P / (2 * np.pi * K_SI * R_LOCAL)
KF = {"plain constant-gm": 6.8, "reference B": 0.15}       # MHz per K
FINE = 15.6                                                  # MHz, worst-case fine range


def step(theta_ja, t):
    """Die temperature rise for a power step P at t = 0: two-node RC, explicit Euler on a log-spaced grid."""
    r_ca = theta_ja - R_JC
    tj = tp = 0.0
    out = np.zeros_like(t)
    tprev = 0.0
    for k, tk in enumerate(t):
        n = max(1, int((tk - tprev) / (0.2 * C_DIE * R_JC)) + 1)
        dt = (tk - tprev) / n
        for _ in range(n):
            qjp = (tj - tp) / R_JC
            tj += dt * (P - qjp) / C_DIE
            tp += dt * (qjp - tp / r_ca) / C_PKG
        out[k] = tj
        tprev = tk
    local = DT_LOCAL * (1 - np.exp(-t / 1e-3))
    return out + local


t = np.logspace(-5, 3, 400)
print(f"P = {P*1e3:.0f} mW on chip. C_die {C_DIE*1e3:.2f} mJ/K (tau die-to-package {C_DIE*R_JC*1e3:.0f} ms); "
      f"local hot-spot extra {DT_LOCAL:.2f} K at {R_LOCAL*1e6:.0f} um.")
print(f"{'theta_JA K/W':>12} {'time':>8} {'rise K':>7} " + " ".join(f"{k+' MHz':>24}" for k in KF))
fig, ax = plt.subplots(2, 1, figsize=(8, 7.5), sharex=True)
for th, st in ((30, "-"), (60, "--")):
    dT = step(th, t)
    ax[0].semilogx(t, dT, st, color="black", label=f"θJA {th} K/W")
    for (name, kf), col in zip(KF.items(), ("#1f77b4", "#ff7f0e")):
        ax[1].semilogx(t, dT * kf, st, color=col, label=f"{name}, θJA {th} K/W")
    for tt_, lab in ((16e-3, "16 ms packet"), (1.0, "1 s"), (60.0, "1 min"), (1000.0, "continuous")):
        d = float(np.interp(tt_, t, dT))
        print(f"{th:12d} {lab:>12} {d:7.2f} " + " ".join(f"{d*kf:24.2f}" for kf in KF.values()))
for a_ in ax:
    for tt_ in (16e-3, 1.0, 60.0):
        a_.axvline(tt_, color="0.75", lw=0.8)
    a_.grid(True, which="both", alpha=0.3)
ax[1].axhline(FINE, color="0.4", lw=1)
ax[1].text(1.2e-5, FINE + 0.4, f"fine-leg range, worst case ({FINE} MHz)", fontsize=8)
ax[0].set_ylabel("die temperature rise at the PLL (K)")
ax[1].set_ylabel("ring frequency drift (MHz)")
ax[1].set_xlabel("time after the transmitter switches on (s)   [grey: 16 ms packet, 1 s, 1 min]")
ax[0].set_title(f"Self-heating at {P*1e3:.0f} mW (assumed thermal model) and ring drift")
ax[0].legend(fontsize=8)
ax[1].legend(fontsize=8)
fig.tight_layout()
fig.savefig(os.path.join(REPO, "docs", "img", "self_heating.png"), dpi=150)
