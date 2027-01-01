#!/usr/bin/env python3
"""Phase noise from the example regulator's output noise (sim/reg/reg_ac.py), against the ring's own and against the
ETSI EN 300 220-1 margin of model/pn_mask.py. Written by Claude (AI), 2026-12-30, for Matt's regulator study.

The regulator's output noise S_v(f) frequency-modulates the ring through K_r (the ring rail's sensitivity,
sim/reg/results/ring_split_<corner>.txt): S_phi = K_r^2 S_v / f^2 at the ring (one-sided, rad^2/Hz), high-passed by
the PLL (model/pll_model.py's 1 / (1 + G), default loop: 10 pF, 1 MHz, 60 deg), / 4^2 at the carrier, L = S_phi / 2.
The ring's own curve (sim/pn/results/ring_pn_bf.json, as pll_model.py uses it) includes an assumed VDD term
(100 nV/rtHz white, K_vdd 504 MHz/V); here that term is taken out and the regulator's put in its place.

    tools/osic-mac python3 sim/reg/reg_pn.py > sim/reg/results/reg_pn.txt
Figure: docs/img/reg_pn.png
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.join(HERE, "..", "..")
sys.path.insert(0, os.path.join(REPO, "model"))
sys.argv = [sys.argv[0], "--c-total", "10e-12"]
import pll_model as pm  # noqa: E402
import etsi_mask as em  # noqa: E402

K_R = {"tt": 501.4e6, "ss": 554.0e6, "ff": 453.6e6}     # ring_split_<c>.txt
P_OUT = 5.0


def setup():
    sys.argv = [sys.argv[0], "--c-total", "10e-12", "--sd-step", "1"]
    p = pm.args_()
    p.f_vco = p.post_div * p.f_carrier
    n = p.f_vco / p.f_ref
    lf = pm.loop_filter(p.bw, p.pm, p.kvco, n, p.icp, p.c_total)
    return p, n, lf


def main():
    p, n, lf = setup()
    f = np.logspace(2, np.log10(p.f_ref / 2), 6000)
    out, g = pm.noise(f, p, lf, n)
    h2 = np.abs(1 / (1 + g)) ** 2
    d = json.load(open(p.vco_file))
    c = d["curve"]
    fs = np.array(c["f"])
    key = [k for k in c if k.startswith("VDD")][0]
    l_vdd = 10 ** (np.interp(np.log10(f), np.log10(fs), np.array(c[key])) / 10) * (p.f_vco / d["f0"]) ** 2
    l_vdd[f < fs[0]] = l_vdd[f >= fs[0]][0] * (fs[0] / f[f < fs[0]]) ** 2
    base_tot = sum(out.values()) / p.post_div ** 2 / 2                    # L at the carrier, linear
    no_vdd = base_tot - 2 * l_vdd * h2 / p.post_div ** 2 / 2
    ac = np.load(os.path.join(HERE, "results", "reg_ac.npz"))
    fn = ac["fn"]
    print(__doc__.split("\n\n")[0] + "\n")
    print(f"Loop: BW {p.bw / 1e6:.1f} MHz, PM {p.pm:.0f} deg, N {n:.2f}; carrier = ring / {p.post_div}; P_out {P_OUT:+.0f} dBm\n")
    offs = [1e4, 1e5, 1e6, 3e6, 1e7]
    db = lambda x: 10 * np.log10(np.maximum(x, 1e-30))
    at = lambda y, x: np.interp(np.log10(x), np.log10(f), db(y))
    print("L at the carrier (dBc/Hz):")
    print(f"  {'term':<58} " + " ".join(f"{x / 1e3:>8g}" for x in offs) + "  (kHz)")
    ring_free = pm.vco_l(f, p) / p.post_div ** 2
    print(f"  {'ring free-running (ring_pn_bf.json, incl. its VDD term)':<58} " + " ".join(f"{at(ring_free, x):8.1f}" for x in offs))
    print(f"  {'  of which the assumed VDD term, 100 nV/rtHz, free-running':<58} " +
          " ".join(f"{at(l_vdd / p.post_div ** 2, x):8.1f}" for x in offs))
    print(f"  {'PLL total today (pn_mask.py)':<58} " + " ".join(f"{at(base_tot, x):8.1f}" for x in offs))
    print(f"  {'PLL total without the VDD term':<58} " + " ".join(f"{at(no_vdd, x):8.1f}" for x in offs))
    res = {}
    for cr, kr in K_R.items():
        sv = np.interp(np.log10(f), np.log10(fn), ac[f"{cr}_noise"] ** 2)
        l_free = kr ** 2 * sv / f ** 2 / 2 / p.post_div ** 2
        l_reg = l_free * h2
        res[cr] = (l_free, l_reg, no_vdd + l_reg)
        print(f"  {'regulator ' + cr + ', free-running (K_r ' + format(kr / 1e6, '.0f') + ' MHz/V)':<58} " +
              " ".join(f"{at(l_free, x):8.1f}" for x in offs))
        print(f"  {'regulator ' + cr + ', after the loop':<58} " + " ".join(f"{at(l_reg, x):8.1f}" for x in offs))
        print(f"  {'PLL total with the regulator ' + cr:<58} " + " ".join(f"{at(no_vdd + l_reg, x):8.1f}" for x in offs))
    lo, hi = 1e3, p.f_ref / 2
    m = (f >= lo) & (f <= hi)
    rms = lambda l: np.degrees(np.sqrt(2 * np.trapezoid(l[m], f[m])))
    print(f"\nIntegrated phase error at the carrier, {lo / 1e3:.0f} kHz - {hi / 1e6:.1f} MHz (deg rms): today {rms(base_tot):.2f}, "
          f"without VDD {rms(no_vdd):.2f}, " + ", ".join(f"with the regulator {k} {rms(v[2]):.2f} (its own {rms(v[1]):.3f})" for k, v in res.items()))

    print(f"\nETSI phase-noise margin at {P_OUT:+.0f} dBm (as pn_mask.py: worst over offsets, both sides; negative fails):")
    for ocw in (200e3, 100e3):
        offs2 = np.unique(np.concatenate([np.linspace(0.5 * ocw + 1e3, 2.5 * ocw, 60),
                                          np.logspace(np.log10(2.5 * ocw), np.log10(12.4e6), 200)]))
        line = []
        for name, l in [("today (assumed VDD)", base_tot), ("no VDD term", no_vdd)] + [(f"regulator {k}", v[2]) for k, v in res.items()]:
            rows = []
            for df in offs2:
                for sg in (1, -1):
                    lim, rbw = em.limit(sg * df, ocw)
                    if lim is None:
                        continue
                    ff = np.linspace(df - rbw / 2, df + rbw / 2, 41)
                    pw = P_OUT + 10 * np.log10(np.trapezoid(np.interp(ff, f, l), ff))
                    rows.append((lim - pw, df))
            w = min(rows)
            line.append(f"{name} {w[0]:.1f} dB at {w[1] / 1e3:.0f} kHz")
        print(f"  channel {ocw / 1e3:.0f} kHz: " + "; ".join(line))

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8), facecolor="white")
    for cr, col, ls in (("tt", "tab:blue", "-"), ("ss", "tab:orange", "--"), ("ff", "black", ":")):
        ax[0].loglog(fn, ac[f"{cr}_noise"] * 1e9, ls, color=col, label=f"regulator output, {cr}")
    ax[0].axhline(100, color="black", lw=1, ls="-.", label="ring_pn's assumed VDD noise, 100 nV/√Hz")
    ax[0].set_xlim(1e3, 1e9)
    ax[0].set_xlabel("frequency (Hz)")
    ax[0].set_ylabel("noise on the ring rail (nV/√Hz)")
    ax[0].set_title(f"Fig. 3a: regulator output noise ({np.interp(1e6, fn, ac['tt_noise']) * 1e9:.0f} nV/√Hz at 1 MHz, tt)")
    ax[0].grid(True, which="both", alpha=0.3)
    ax[0].legend(fontsize=8)
    ax[1].semilogx(f, db(ring_free), ":", color="black", label="ring free-running (at the carrier)")
    ax[1].semilogx(f, db(base_tot), "-", color="black", lw=2, label="PLL total, today's model")
    ax[1].semilogx(f, db(res["tt"][2]), "--", color="tab:orange", lw=2, label="PLL total with the regulator (tt)")
    ax[1].semilogx(f, db(res["tt"][0]), "-.", color="tab:blue", label="regulator noise, free-running ring")
    ax[1].semilogx(f, db(res["tt"][1]), "-", color="tab:blue", label="regulator noise after the loop")
    ax[1].set_xlim(1e3, 12.5e6)
    ax[1].set_ylim(-170, -60)
    ax[1].set_xlabel("offset from the carrier (Hz)")
    ax[1].set_ylabel("L(f) at 433.92 MHz (dBc/Hz)")
    ax[1].set_title(f"Fig. 3b: regulator's term {at(res['tt'][1], 1e6):.0f} dBc/Hz at 1 MHz, total {at(res['tt'][2], 1e6):.0f}")
    ax[1].grid(True, which="both", alpha=0.3)
    ax[1].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(REPO, "docs", "img", "reg_pn.png"), dpi=130, facecolor="white")
    print("\nFigure: docs/img/reg_pn.png")


if __name__ == "__main__":
    main()
