#!/usr/bin/env python3
"""3.3 V PMOS (sg13_hv_pmos) gm/ID against width at a fixed current, for the charge pump's buffer input pair.
2 um fingers, body tied to source, |VDS| 1.0 V, 27 C. One finger is swept in VGS; width = 2 um x I / I(finger).

    tools/osic-mac python3 sim/devices/hv_pmos_gmid.py > sim/devices/results/hv_pmos_gmid.txt
"""
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bias"))
from biaslib import build_dir, run   # noqa: E402

IMG = os.path.join(HERE, "..", "..", "docs", "img", "hv_pmos_gmid.png")
ID, LS, CS = 10e-6, (0.45, 1.0), ("tt", "ss", "ff")
b = build_dir("hv_pmos_gmid")
decks = [(c, f"""* hv pmos
.lib cornerMOShv.lib mos_{c}
.temp 27
.options gmin=1e-15
Vg g 0 0
""" + "".join(f"Vd{i} d{i} 0 -1\nXM{i} d{i} g 0 0 sg13_hv_pmos w=2u l={l}u ng=1 m=1\n" for i, l in enumerate(LS)) + f"""
.control
dc Vg -0.2 -1.8 -0.005
wrdata {c}.txt i(Vd0) i(Vd1)
.endc
.end
""") for c in CS]
logs = run(b, decks)
widths = np.array([5, 10, 20, 40, 80, 160, 320.])
print("sg13_hv_pmos at 10 uA, 2 um fingers, |VDS| 1.0 V, 27 C\n")
curves = {}
for c in CS:
    d = np.loadtxt(os.path.join(b, c + ".txt"))
    vg = np.abs(d[:, 0])
    for i, l in enumerate(LS):
        cur = np.abs(d[:, 2 * i + 1])
        assert np.all(np.diff(cur) > 0), "current not monotonic"
        gmid = np.gradient(np.log(cur), vg)
        w = 2 * ID / cur                               # um, falls as |VGS| rises
        f = lambda x, y: np.interp(np.log(x), np.log(w[::-1]), y[::-1])
        curves[c, l] = (w, gmid)
        print(f"{c}, L {l} um\n{'W um':>7} {'gm/ID /V':>9} {'gm uS':>7} {'|VGS| V':>8} {'W*L um2':>8}")
        for x in widths:
            print(f"{x:7.0f} {f(x, gmid):9.1f} {f(x, gmid)*ID*1e6:7.0f} {f(x, vg):8.3f} {x*l:8.0f}")
        ok = w[gmid >= 24]
        print(f"  width for gm/ID 24: {'%.0f um' % ok.min() if len(ok) else 'not reached'}; max gm/ID {gmid.max():.1f}\n")
fig, ax = plt.subplots(figsize=(8, 5), facecolor="white")
for l, col, ls in ((0.45, "#1f77b4", "-"), (1.0, "#ff7f0e", "--")):
    w, g = curves["tt", l]
    m = (w <= 200) & (w >= 2)
    ax.plot(w[m], g[m], ls, color=col, lw=2.2, label=f"L = {l} µm")
ax.axhline(24, color="black", ls=":", lw=1.5); ax.text(198, 24.3, "target: 24 per volt (240 µS)", ha="right")
w, g = curves["tt", 1.0]
g20 = np.interp(np.log(20), np.log(w[::-1]), g[::-1])
ax.plot(20, g20, "ko", ms=8); ax.annotate("first cut: 20/1 µm", (20, g20), (40, g20 - 3.5), arrowprops=dict(arrowstyle="->"))
ax.set(xlabel="width of M1 and M2 (µm)", ylabel="gm/ID (per volt)", xlim=(0, 200), ylim=(0, 30),
       title="3.3 V PMOS carrying 10 µA, tt, 27 °C")
ax.grid(alpha=.3); ax.legend(loc="lower right")
fig.savefig(IMG, dpi=120, bbox_inches="tight", facecolor="white")
