#!/usr/bin/env python3
"""Frequency-domain view of the closed loop (docs/img/cp_lock_freq.png):
(a) phase noise at the 433.92 MHz carrier from the loop model (model/pll_model.py: simulated ring, MASH-3 with
    whole-cycle steps, the chosen loop: 10 pF, 178 uA, 1 MHz, 60 deg), with the reference spurs measured from the
    transistor-level lock run (sim/cp/cp_lock_spur.py's method) and the earlier estimate from Table III;
(b) the loop's closed-loop response (model) - its -3 dB point and peaking;
(c) the spectrum of Vctrl in lock, transistor-level run, last 12 reference cycles.

    tools/osic-mac python3 sim/cp/cp_lock_freq.py
"""
import json
import os
import sys
from types import SimpleNamespace

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt   # noqa: E402
import numpy as np   # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "model"))
from cplib import RESULTS, IMG   # noqa: E402
import pll_model as m   # noqa: E402

sys.argv = [sys.argv[0], "--c-total", "10e-12"]
p = m.args_()
p.f_vco = p.post_div * p.f_carrier
n = p.f_vco / p.f_ref
lf = m.loop_filter(p.bw, p.pm, p.kvco, n, p.icp, p.c_total)
f = np.logspace(3, np.log10(p.f_ref / 2), 2000)
out, g = m.noise(f, p, lf, n)
car = {k: v / p.post_div ** 2 for k, v in out.items()}
car["total"] = sum(car.values())

# spurs from the transistor run
r = json.load(open(os.path.join(RESULTS, "cp_lock_tt_1.2.json")))
t, vc = np.array(r["t"]), np.array(r["vctrl"])
F = 25e6
t1 = r["t_on"] + np.floor((t[-1] - r["t_on"]) * F) / F
spec = {}
for ncyc in (10, 12):
    t0 = t1 - ncyc / F
    gg = np.linspace(t0, t1, ncyc * 4000, endpoint=False)
    v = np.interp(gg, t, vc)
    v = v - np.polyval(np.polyfit(gg - t0, v, 1), gg - t0)
    X = np.abs(np.fft.rfft(v)) / len(v) * 2
    spec[ncyc] = (np.fft.rfftfreq(len(v), gg[1] - gg[0]), X)
fx, X = spec[12]
spurs = []
for k in (1, 2, 3, 4):
    a = X[12 * k]
    a10 = spec[10][1][10 * k]
    s = 20 * np.log10(p.kvco * a / (k * F) / 2) - 20 * np.log10(p.post_div)
    s10 = 20 * np.log10(p.kvco * a10 / (k * F) / 2) - 20 * np.log10(p.post_div)
    spurs.append((k * F, s))
    print(f"{k*25} MHz: ripple {a*1e6:.1f} uV (10-cycle window {a10*1e6:.1f} uV), spur at the carrier {s:.1f} dBc "
          f"(10 cycles: {s10:.1f})")

fig, ax = plt.subplots(3, 1, figsize=(9, 12))
a = ax[0]
for k, lab in (("total", "total (model)"), ("vco", "ring, after the loop"), ("sigma_delta", "sigma-delta")):
    a.semilogx(f, 10 * np.log10(car[k] / 2 + 1e-30), m.STY[k], color=m.COLS[k], lw=2.2 if k == "total" else 1.3,
               label=lab)
a.semilogx(f, 10 * np.log10(m.vco_l(f, p) / p.post_div ** 2), ":", color="0.5", label="ring alone, no loop")
# the run can't resolve the spur: Vctrl's energy sits between the 25 MHz harmonics (panel c), i.e. it is not periodic
# (ps-level PFD edge timing in the solver). Bound: the largest Vctrl component from 20 to 30 MHz taken as a 25 MHz tone.
band = (fx > 20e6) & (fx < 30e6)
bound = 20 * np.log10(p.kvco * X[band].max() / F / 2) - 20 * np.log10(p.post_div)
print(f"upper bound on the 25 MHz spur from this run: {bound:.1f} dBc at the carrier")
a.plot(25e6, bound, "v", color="tab:blue", ms=9, label=f"transistor lock run: spur below {bound:.0f} dBc (bound, see c)")
a.plot(25e6, -80, "s", mfc="none", color="tab:orange", ms=8, label="estimate from Q(0), tt 0.6 V (−80 dBc; −74.7 worst corner)")
a.axvline(p.bw, color="0.5", ls=":", lw=0.8)
a.set_xlim(1e3, 1.2e8)
a.set_ylim(-170, -40)
a.set_xlabel("offset from the 433.92 MHz carrier (Hz)")
a.set_ylabel("L(Δf), dBc/Hz  /  spurs, dBc")
a.set_title("(a) Phase noise at the carrier (model) and reference spurs (transistor run)")
a.legend(fontsize=7.5, loc="lower left", handlelength=3)

a = ax[1]
fh = np.logspace(4, 7.4, 600)
gh, _ = m.transfer(fh, lf, p.kvco, n)
h = np.abs(gh / (1 + gh))
a.semilogx(fh, 20 * np.log10(h), "k-", label="closed loop, reference phase → VCO phase (÷ N)")
a.semilogx(fh, 20 * np.log10(np.abs(1 / (1 + gh))), "--", color="tab:blue", label="VCO noise → output (high-pass)")
f3 = fh[np.argmin(np.abs(20 * np.log10(h) + 3))]
a.axvline(f3, color="tab:orange", ls=":", label=f"−3 dB at {f3/1e6:.2f} MHz")
a.set_ylim(-30, 6)
a.set_xlabel("frequency (Hz)")
a.set_ylabel("dB")
a.set_title(f"(b) Loop response (model): peaking {20*np.log10(h.max()):.1f} dB")
a.legend(fontsize=8)

a = ax[2]
a.semilogx(fx[1:] / 1e6, 20 * np.log10(X[1:] + 1e-12), "k-", lw=1)
for fs, _ in spurs:
    a.axvline(fs / 1e6, color="tab:orange", ls=":", lw=0.8)
a.set_xlim(2, 1000)
a.set_xlabel("frequency (MHz)")
a.set_ylabel("Vctrl amplitude (dBV)")
a.set_title("(c) Vctrl in lock, transistor run, last 12 cycles: energy between the 25 MHz harmonics (dotted) = solver edge jitter")
for x in ax:
    x.grid(True, which="both", alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(IMG, "cp_lock_freq.png"), dpi=120)
print("wrote cp_lock_freq.png")
