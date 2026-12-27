#!/usr/bin/env python3
"""Plot finished sim/pll/lock.py runs (Claude, 2026-12-27): Vctrl, ring frequency per reference cycle and phase error
(divider minus reference) against time, one colour per run.
    tools/osic-mac python3 sim/pll/lock_plot.py lock_tt lock_ss --png docs/img/pll_lock_tt_ss.png
"""
import argparse, os
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ap = argparse.ArgumentParser(); ap.add_argument("tags", nargs="+"); ap.add_argument("--png", required=True)
A = ap.parse_args()
fig, ax = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
for tag, col, ls in zip(A.tags, ["tab:blue", "tab:orange", "black"], ["-", "--", ":"]):
    x = np.loadtxt(os.path.join(REPO, "build", "bias", f"pll_lock_{tag}", f"lock_{tag}.txt"))
    t, vc, ck, mo1, ref = x[:, 0], x[:, 1], x[:, 2], x[:, 3], x[:, 4]
    v = np.percentile(ref, 99.5)
    def rise(y):
        s = y > v / 2; i = np.where(~s[:-1] & s[1:])[0]
        return t[i] + (v / 2 - y[i]) / (y[i + 1] - y[i]) * (t[i + 1] - t[i])
    rc, rm, rr = rise(ck), rise(mo1), rise(ref)
    rows = []
    for k in range(len(rr) - 1):
        a, b = rr[k], rr[k + 1]; m = rm[np.argmin(abs(rm - a))]; cc = rc[(rc >= a) & (rc < b)]
        rows.append((a, m - a, (len(cc) - 1) / (cc[-1] - cc[0])))
    r = np.array(rows)
    st = r[:, 0] > 1e-6
    lab = f"{tag.replace('lock_', '')}: Vctrl mean {vc[t > 1e-6].mean():.3f} V"
    ax[0].plot(t[::200] * 1e6, vc[::200], color=col, ls=ls, lw=0.8, label=lab)
    ax[1].plot(r[:, 0] * 1e6, r[:, 2] / 1e6, color=col, ls=ls, marker="o", ms=2, lw=0.8,
               label=f"{tag.replace('lock_', '')}: mean {r[st, 2].mean() / 1e6:.2f} MHz (1-3 us)")
    ax[2].plot(r[:, 0] * 1e6, r[:, 1] * 1e9, color=col, ls=ls, marker="o", ms=2, lw=0.8,
               label=f"{tag.replace('lock_', '')}: mean {r[st, 1].mean() * 1e9:+.2f} ns, rms {r[st, 1].std() * 1e9:.2f} ns")
ax[1].axhline(69.4272 * 25, color="black", lw=0.7, ls="-.", label="target 1735.68 MHz (N 69.4272 x 25 MHz)")
ax[2].axhline(0, color="black", lw=0.7, ls="-.")
ax[0].set_ylabel("Vctrl (V)"); ax[1].set_ylabel("ring, mean per\nreference cycle (MHz)"); ax[2].set_ylabel("divider - reference\nedge (ns)")
ax[2].set_xlabel("time (us)")
for a in ax: a.grid(alpha=0.3); a.legend(fontsize=8, loc="upper right")
fig.suptitle("Full PLL at transistor level with the sigma-delta RTL: lock from Vctrl 0.64 V\n"
             "tt 1.2 V 27 C code 24; ss 1.16 V 40 C code 29", fontsize=10)
fig.tight_layout(); fig.savefig(os.path.join(REPO, A.png), dpi=110); print("wrote", A.png)
