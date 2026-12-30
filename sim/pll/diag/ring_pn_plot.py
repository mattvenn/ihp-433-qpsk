#!/usr/bin/env python3
"""Three-corner figure from ring_pn.py's .npz files (Claude, 2026-12-30).

    tools/osic-mac python3 sim/pll/diag/ring_pn_plot.py build/ringpn docs/img/pexlock_ring_pn.png

Top: carrier phase (ring / 4) against the target clock from 1 us (<dir>/<c>_1us.npz). Bottom: L(df) at the carrier
from 2 us, drift removed (<dir>/<c>_2us.npz), with the model's sigma-delta term and total (model/pll_model.py, 10 pF).
"""
import os, sys
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

d, outp = sys.argv[1], sys.argv[2]
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(REPO, "model"))
sys.argv = [sys.argv[0], "--c-total", "10e-12"]
import pll_model as pm  # noqa: E402
p = pm.args_(); p.f_vco = p.post_div * p.f_carrier; n = p.f_vco / p.f_ref
lf = pm.loop_filter(p.bw, p.pm, p.kvco, n, p.icp, p.c_total)
fm = np.logspace(5, np.log10(p.f_ref / 2), 800)
o, _ = pm.noise(fm, p, lf, n)

sty = {"tt": ("#1f77b4", "-"), "ff": ("#ff7f0e", "--"), "ss": ("black", ":")}
fig, ax = plt.subplots(2, 1, figsize=(10, 8.5))
for c, (col, ls) in sty.items():
    a = np.load(os.path.join(d, f"{c}_1us.npz"))
    ph = np.degrees(a["phi_raw"]) / 4
    ph -= ph[a["te"] >= 2e-6].mean()
    ax[0].plot(a["te"] * 1e6, ph, color=col, ls=ls, lw=0.9, label=c)
    b = np.load(os.path.join(d, f"{c}_2us.npz"))
    m = b["fr"] > 0
    rms = np.degrees(np.std(b["phi"])) / 4
    ax[1].semilogx(b["fr"][m], 10 * np.log10(b["S"][m] / 2 / 16), color=col, ls=ls, lw=0.9,
                   label=f"{c} (2-3 us: {rms:.1f} deg rms)")
ax[1].semilogx(fm, 10 * np.log10(o["sigma_delta"] / 2 / 16), color="black", ls="-.", lw=2.2, label="model: sigma-delta term")
ax[1].semilogx(fm, 10 * np.log10(sum(o.values()) / 2 / 16), color="#1f77b4", ls=(0, (1, 1)), lw=2.6, alpha=0.5, label="model: total (with device noise)")
ax[0].set_xlabel("time (us)"); ax[0].set_ylabel("carrier phase vs target clock (deg)\n(zero = mean over 2-3 us)")
ax[0].legend(); ax[0].grid(alpha=0.3)
ax[0].set_title("Ring phase (/ 4) against an ideal 433.92 MHz carrier: tt and ff still settling until about 1.9 us")
ax[1].set_xlim(8e5, 2e8); ax[1].set_ylim(-160, -80)
ax[1].set_xlabel("offset (Hz)"); ax[1].set_ylabel("L(df) at the carrier (dBc/Hz), 1 MHz bins")
ax[1].set_title("Phase noise from 2 us on (no device noise in the transient: sigma-delta and spurs only)")
ax[1].legend(fontsize=8, loc="lower left"); ax[1].grid(alpha=0.3, which="both")
fig.tight_layout(); fig.savefig(outp, dpi=130)
print("wrote", outp)
