"""PFD timing with a reset delay: REF a little early, so UP is wider than DN by the phase error; both stay on for the
reset delay. Illustrative times (ns). Writes docs/img/pfd_timing.png."""
import os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

blue, orange = "#1f77b4", "#ff7f0e"
t_ref, err, t_rst = 1.0, 0.3, 0.6          # REF edge, phase error (DIV this much later), reset delay
t_div = t_ref + err
t_reset = t_div + t_rst                   # both high at t_div; the AND output resets them t_rst later
t = np.linspace(0, 3, 3000)
sig = {
    "REF (25 MHz reference)": (t >= t_ref) & (t < 2.2),
    "DIV (VCO / N)": (t >= t_div) & (t < 2.5),
    "UP": (t >= t_ref) & (t < t_reset),
    "DN": (t >= t_div) & (t < t_reset),
}
cols = ["black", "black", blue, orange]
fig, ax = plt.subplots(figsize=(9, 4.6))
for i, ((name, s), c) in enumerate(zip(sig.items(), cols)):
    y0 = (3 - i) * 1.5
    ax.plot(t, y0 + s * 1.0, color=c, lw=2)
    ax.text(-0.05, y0 + 0.4, name, ha="right", va="center", fontsize=10, color=c)
ax.axvspan(t_ref, t_div, color=blue, alpha=0.12)
ax.axvspan(t_div, t_reset, color="0.85", alpha=0.6)
ax.annotate("", xy=(t_div, 5.8), xytext=(t_ref, 5.8), arrowprops=dict(arrowstyle="<->"))
ax.text((t_ref + t_div) / 2, 6.0, "phase error", ha="center", fontsize=9)
ax.annotate("", xy=(t_reset, -0.35), xytext=(t_div, -0.35), arrowprops=dict(arrowstyle="<->"))
ax.text((t_div + t_reset) / 2, -0.75, "reset delay: UP and DN both on", ha="center", fontsize=9)
ax.text(t_ref + 0.02, 3.4, "only UP on:\nnet charge in", fontsize=8, color=blue, va="bottom")
ax.set_xlim(-1.4, 3); ax.set_ylim(-1.1, 6.5)
ax.set_yticks([]); ax.set_xticks([])
for s_ in ("left", "right", "top"):
    ax.spines[s_].set_visible(False)
ax.set_xlabel("time (not to scale)")
ax.set_title("PFD with a reset delay: the net charge is I_cp x (UP width - DN width) = I_cp x phase error")
fig.tight_layout()
fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pfd_timing.png"), dpi=150, facecolor="white")
