"""Why charge-pump mismatch folds sigma-delta noise in band. A MASH-1-1-1 sigma-delta dithers the divide ratio; the
phase error it leaves at the PFD (in VCO periods) is high-pass shaped. A linear charge pump turns it into charge in
proportion; one whose UP current is eps stronger than DN multiplies positive errors by (1 + eps): a slightly
rectified copy, which has low-frequency content. Plots the spectrum of the charge per cycle for eps = 0, 2 %, 10 %.
Writes docs/img/cp_folding.png."""
import os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import signal

F_REF, N_S = 25e6, 2 ** 20
frac, rng = 0.4272, np.random.default_rng(1)          # N = 69.4272; tiny dither so the sequence isn't periodic
a1 = a2 = a3 = 0.0
c1p = c2p = c2pp = c3p = c3pp = c3ppp = 0
y = np.empty(N_S)
x = frac + 1e-6 * rng.standard_normal(N_S)          # input with the tiny dither
for n in range(N_S):
    a1 += x[n]; c1 = int(a1 >= 1); a1 -= c1
    a2 += a1; c2 = int(a2 >= 1); a2 -= c2
    a3 += a2; c3 = int(a3 >= 1); a3 -= c3
    # MASH-1-1-1 output: c1 + (1 - z^-1) c2 + (1 - z^-1)^2 c3
    y[n] = c1 + (c2 - c2p) + (c3 - 2 * c3p + c3pp)
    c2p = c2; c3pp = c3p; c3p = c3
err = np.cumsum(y - x)                                 # phase error at the PFD, in VCO periods
err -= err.mean()
blue, orange = "#1f77b4", "#ff7f0e"
fig, ax = plt.subplots(figsize=(9, 5.4))
for eps, c, ls, lab in ((0.0, "black", "-", "matched (linear)"), (0.02, blue, "--", "UP 2 % stronger"),
                        (0.10, orange, "-.", "UP 10 % stronger")):
    q = np.where(err > 0, (1 + eps) * err, err)        # charge per cycle, in units of I_cp x one VCO period
    q -= q.mean()                                       # the average is the static offset the loop cancels
    f, p = signal.welch(q, fs=F_REF, nperseg=2 ** 14)
    ax.loglog(f[2:], p[2:], color=c, ls=ls, lw=1.6, label=lab)
ax.axvspan(f[2], 1e6, color="0.9", zorder=0)
ax.text(3e4, 1e-14, "inside the 1 MHz\nloop bandwidth", fontsize=9)
ax.set_xlabel("frequency (Hz)")
ax.set_ylabel("charge-pump error, power per Hz (relative)")
ax.set_title("Sigma-delta phase error through the charge pump: mismatch fills the low frequencies")
ax.legend(fontsize=9); ax.grid(True, which="both", alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cp_folding.png"), dpi=150, facecolor="white")
