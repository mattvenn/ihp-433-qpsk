#!/usr/bin/env python3
"""Can a standard-cell flip-flop divide the ring's 1.74 GHz by 2? (Claude, 2026-12-22)

sg13g2_dfrbp_1 wired as a /2 (D = Q_N), clocked through two sg13g2_inv_1 from an ideal source with 80 ps edges (about a
ring stage's), Q_N loaded by a second flip-flop's D (the next cell's load) and Q by an inv_1. Per corner, supply and
clock frequency: does Q toggle at exactly f/2 over the last 40 clock cycles? 27 C and 40 C.

    tools/osic-mac python3 sim/div/ff_maxfreq.py > sim/div/results/ff_maxfreq.txt
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bias"))
from biaslib import build_dir, run   # noqa: E402

STD = "/foss/pdks/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice"
FS = [1.5e9, 1.74e9, 2.0e9, 2.5e9, 3.0e9, 3.5e9]
CASES = [("ss", 1.14, 40), ("ss", 1.14, 27), ("tt", 1.2, 27), ("ff", 1.26, 27)]
NCYC = 60
b = build_dir("ff_maxfreq")


def deck(c, v, t, f, name):
    T = 1 / f
    return f"""* std-cell dff as /2 at {f/1e9:.2f} GHz
.lib cornerMOSlv.lib mos_{c}
.include {STD}
.temp {t}
Vdd vdd 0 {v}
Vck cki 0 PULSE(0 {v} 0.1n 80p 80p {T/2-80e-12} {T})
X1 ckn cki vdd 0 sg13g2_inv_1
X2 ck ckn vdd 0 sg13g2_inv_1
Xff q qn ck qn vdd vdd 0 sg13g2_dfrbp_1
Xld qq qqn ck qn vdd vdd 0 sg13g2_dfrbp_1
Xlq qb q vdd 0 sg13g2_inv_1
.control
tran 1p {NCYC*T + 0.1e-9} 0 5p
wrdata {name}.txt v(ck) v(q)
.endc
.end
"""


keys, decks = [], []
for c, v, t in CASES:
    for f in FS:
        n = f"{c}_{v:.2f}_{t}_{f/1e9:.2f}"
        keys.append((c, v, t, f, n))
        decks.append((n, deck(c, v, t, f, n)))
run(b, decks)


def rises(t, y, v):
    s = y > v / 2
    return t[1:][s[1:] & ~s[:-1]]


print("sg13g2_dfrbp_1 as a /2 (D = Q_N), clock through 2 x inv_1 (80 ps source edges), loaded by a 2nd flip-flop.")
print("OK = Q rises exactly once per 2 clock rises over the last 40 clock cycles; tcq = clock rise to Q change, ps.\n")
print(f"{'corner':>6} {'VDD':>5} {'T C':>4} " + " ".join(f"{f/1e9:>9.2f}G" for f in FS))
for c, v, t in CASES:
    row = []
    for f in FS:
        n = f"{c}_{v:.2f}_{t}_{f/1e9:.2f}"
        d = np.loadtxt(os.path.join(b, n + ".txt"))
        tt_, ck, q = d[:, 0], d[:, 1], d[:, 3]
        t0 = tt_[-1] - 40 / f
        rc, rq = rises(tt_, ck, v), rises(tt_, q, v)
        rc, rq = rc[rc > t0], rq[rq > t0]
        ok = abs(len(rq) - len(rc) / 2) <= 0.5
        # clock-to-Q: from each clock rise to the next Q crossing (either way)
        s = q > v / 2
        qx = tt_[1:][s[1:] != s[:-1]]
        tcq = [qx[qx > r][0] - r for r in rc[:-1] if np.any(qx > r)]
        row.append(f"{'OK' if ok else 'FAIL':>4} {np.median(tcq)*1e12 if tcq and ok else 0:4.0f}ps" if ok else f"{'FAIL':>10}")
    print(f"{c:>6} {v:5.2f} {t:4d} " + " ".join(f"{x:>10}" for x in row))
