#!/usr/bin/env python3
"""Fine tuning leg: Kvco against the control voltage for three ways of turning Vctrl into a current, with the
ideal square law (no simulation). Each is scaled so Kvco is 45 MHz/V at the middle of the swing.

  plain:        one transistor, overdrive 0.4 V at the middle (gm/ID = 5)
  degenerated:  the same with a source resistor, gm*R = 4 at the middle (gm_eff = gm / (1 + gm R))
  diff pair:    Vctrl against a fixed reference on the other side; tail split, overdrive 0.25 V per side at balance

    tools/osic-mac python3 model/fine_leg_options.py   ->  docs/img/fine_leg_options.png
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
x = np.linspace(-0.3, 0.3, 601)          # Vctrl minus its middle value, V

# plain: gm = beta * Vov, Vov = 0.4 + x
k_plain = np.clip(0.4 + x, 0, None) / 0.4

# degenerated: Vg - Vth = u + (bR/2) u^2 with u the device overdrive; gm_eff = b u / (1 + b u R)
bR, u0 = 10.0, 0.4                        # b*R*u0 = 4
u = np.linspace(0, 1.0, 20001)
vin = u + bR / 2 * u**2
x_u = vin - (u0 + bR / 2 * u0**2)
geff = u / (1 + bR * u)
k_deg = np.interp(x, x_u, geff) / (u0 / (1 + bR * u0))

# diff pair, one output side: I1 = (It + dI) / 2, dI = (b/2) x sqrt(4 It / b - x^2), It = b Vov0^2
v0 = 0.25
xs = np.clip(x, -np.sqrt(2) * v0, np.sqrt(2) * v0)
di = 0.5 * xs * np.sqrt(np.clip(4 * v0**2 - xs**2, 0, None))
i1 = (v0**2 + di) / 2
g1 = np.gradient(i1, x)
k_dp = g1 / g1[len(x) // 2]

fig, ax = plt.subplots(figsize=(8, 5))
for k, lab, st, c in ((k_plain, "1. plain transistor (Vov 0.4 V)", "-", "C0"),
                      (k_deg, "2. with a source resistor (gm·R = 4)", "--", "C1"),
                      (k_dp, "3. differential pair (Vov 0.25 V per side)", "-.", "k")):
    ax.plot(x, 45 * k, st, color={"C0": "#1f77b4", "C1": "#ff7f0e", "k": "black"}[c], lw=2, label=lab)
ax.axhspan(45 * 0.7, 45 * 1.3, color="0.85", zorder=0, label="±30 % of 45 MHz/V")
ax.axvspan(-0.1, 0.1, ymax=0.05, color="0.5", label="option 1: use only ±0.1 V")
ax.set_xlabel("Vctrl, relative to the middle of its range (V)")
ax.set_ylabel("Kvco (MHz/V)")
ax.set_title("Fine leg: Kvco across the control range (ideal square law)")
ax.set_xlim(-0.3, 0.3)
ax.set_ylim(0, 90)
ax.grid(True, alpha=0.3)
ax.legend(loc="upper left", fontsize=9)
fig.tight_layout()
out = os.path.join(REPO, "docs", "img", "fine_leg_options.png")
fig.savefig(out, dpi=150)
for name, k in (("plain", k_plain), ("degenerated", k_deg), ("diff pair", k_dp)):
    m = np.abs(x) <= 0.3
    print(f"{name:12s} Kvco at -0.3 / 0 / +0.3 V: {45*k[0]:5.1f} / {45:5.1f} / {45*k[-1]:5.1f} MHz/V; "
          f"within +-0.1 V: {45*np.interp(-0.1, x, k):5.1f}-{45*np.interp(0.1, x, k):5.1f}")
