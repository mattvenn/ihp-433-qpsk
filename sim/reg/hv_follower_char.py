#!/usr/bin/env python3
"""The regulator's pass device: a 3.3 V NMOS (sg13_hv_nmos) as a source follower, source at 1.2 V, body on ground
(CMOS5L has no isolated p-well, so the body effect is part of the design), drain at VAPWR. One 2 um finger swept in
V_G; the table gives, per total width at 300 uA, the gate voltage the error amplifier must reach, gm (the follower's
output conductance), gds and the intrinsic gain. Written by Claude (AI), 2026-12-30, for Matt's regulator study.

    MAXPAR=1 tools/osic-mac python3 sim/reg/hv_follower_char.py > sim/reg/results/hv_follower_char.txt
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bias"))
from biaslib import build_dir, run   # noqa: E402

ID = 300e-6
LS = (0.45, 1.0)
b = build_dir("reg_hvchar")
decks = []
for c in ("tt", "ss", "ff"):
    for vd in (2.97, 3.3):
        decks.append((f"{c}_{vd}", f"""* hv nmos follower
.lib cornerMOShv.lib mos_{c}
.temp 27
.options gmin=1e-15
Vg g 0 2
Vs s 0 1.2
Vd d 0 {vd}
Vdd dd 0 {vd + 0.01}
""" + "".join(f"XM{i} d g s{i} 0 sg13_hv_nmos w=2u l={l}u ng=1 m=1\nVs{i} s{i} s 0\nXN{i} dd g t{i} 0 sg13_hv_nmos w=2u l={l}u ng=1 m=1\nVt{i} t{i} s 0\n" for i, l in enumerate(LS)) + f"""
.control
dc Vg 1.3 3.0 0.002
wrdata {c}_{vd}.txt i(Vs0) i(Vs1) i(Vt0) i(Vt1)
.endc
.end
"""))
run(b, decks)
print(__doc__.split("\n\n")[0] + "\n")
for c in ("tt", "ss", "ff"):
    for vd in (2.97, 3.3):
        d = np.loadtxt(os.path.join(b, f"{c}_{vd}.txt"))
        vg = d[:, 0]
        for i, l in enumerate(LS):
            cur = np.abs(d[:, 2 * i + 1])
            gm = np.gradient(cur, vg)
            print(f"{c}, VD {vd} V, L {l} um: per 2 um finger, source 1.2 V, body 0")
            print(f"  {'fingers':>8} {'W um':>6} {'VG V':>7} {'VGS V':>6} {'gm mS':>6} {'1/gm ohm':>9}")
            for n in (10, 20, 40, 80, 160):
                i1 = ID / n
                if i1 > cur.max():
                    continue
                v = np.interp(i1, cur, vg)
                g = np.interp(i1, cur, gm) * n
                print(f"  {n:8d} {2 * n:6d} {v:7.3f} {v - 1.2:6.3f} {g * 1e3:6.2f} {1 / g:9.0f}")
# gds from the drain step 2.97 -> 3.3 V at the same VG
print("\nOutput conductance from VD 2.97 -> 3.3 V at the VG that gives 300 uA in 40 fingers (L as shown):")
for c in ("tt", "ss", "ff"):
    a = np.loadtxt(os.path.join(b, f"{c}_2.97.txt"))
    h = np.loadtxt(os.path.join(b, f"{c}_3.3.txt"))
    for i, l in enumerate(LS):
        ia, ih = np.abs(a[:, 2 * i + 1]), np.abs(h[:, 2 * i + 1])
        v = np.interp(ID / 40, ih, h[:, 0])
        g_ds = (np.interp(v, h[:, 0], ih) - np.interp(v, a[:, 0], ia)) / 0.33 * 40
        gm = np.interp(v, h[:, 0], np.gradient(ih, h[:, 0])) * 40
        print(f"  {c} L {l}: gm {gm * 1e3:.2f} mS, gds {g_ds * 1e6:.1f} uS, gm/gds {gm / g_ds:.0f} "
              f"({20 * np.log10(gm / g_ds):.1f} dB: the follower's own drain-to-source rejection at low frequency)")
