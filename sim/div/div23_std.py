#!/usr/bin/env python3
"""Standard-cell /2/3 cell at the ring's frequency: does it keep up at ss? (Claude, 2026-12-22; a feasibility check,
the real cell is Matt's to design.)

Two sg13g2_dfrbp_1 on the same clock. A (the output): D_A = NOR(A, B): toggles, held low one extra clock when B = 1.
B (the hold): D_B = AND(A, ctl). ctl = 0: /2; ctl = 1: /3 (states AB 00 -> 10 -> 01 -> 00). One gate in each fast
loop (Q -> gate -> D). ctl held static (in the real chain it is modin AND p, changing once per output cycle: its
timing is not tested here). Clock through two sg13g2_inv_1 from an ideal 80 ps-edge source; A loaded by the next
cell's clock input (an inv_1 into a flip-flop).

    tools/osic-mac python3 sim/div/div23_std.py > sim/div/results/div23_std.txt
    tools/osic-mac python3 sim/div/div23_std.py --fine > sim/div/results/div23_std_fine.txt   (ss limit)
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bias"))
from biaslib import build_dir, run   # noqa: E402

STD = "/foss/pdks/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice"
FS = [1.25e9, 1.5e9, 1.74e9, 2.0e9, 2.5e9]
CASES = [("ss", 1.14, 40), ("tt", 1.2, 27), ("ff", 1.26, 27)]
if len(sys.argv) > 1 and sys.argv[1] == "--fine":     # the ss limit in finer steps
    FS = [1.74e9, 1.80e9, 1.85e9, 1.90e9, 1.95e9]
    CASES = [("ss", 1.14, 40)]
NCYC = 60
b = build_dir("div23_std" + ("_fine" if "--fine" in sys.argv else ""))


def deck(c, v, t, f, ctl, name):
    T = 1 / f
    return f"""* std-cell /2/3 at {f/1e9:.2f} GHz, ctl {ctl}
.lib cornerMOSlv.lib mos_{c}
.include {STD}
.temp {t}
Vdd vdd 0 {v}
Vctl ctl 0 {v * ctl}
Vck cki 0 PULSE(0 {v} 0.1n 80p 80p {T/2-80e-12} {T})
X1 ckn cki vdd 0 sg13g2_inv_1
X2 ck ckn vdd 0 sg13g2_inv_1
XA a an ck da vdd vdd 0 sg13g2_dfrbp_1
XB bq bn ck db vdd vdd 0 sg13g2_dfrbp_1
Xg1 da a bq vdd 0 sg13g2_nor2_1
Xg2 db a ctl vdd 0 sg13g2_and2_1
Xn1 nck a vdd 0 sg13g2_inv_1
Xn2 nq nqn nck nqn vdd vdd 0 sg13g2_dfrbp_1
.ic v(a)=0 v(bq)=0
.control
tran 1p {NCYC*T + 0.1e-9} 0 5p
wrdata {name}.txt v(ck) v(a)
.endc
.end
"""


keys, decks = [], []
for c, v, t in CASES:
    for ctl in (0, 1):
        for f in FS:
            n = f"{c}_{ctl}_{f/1e9:.2f}"
            keys.append(n)
            decks.append((n, deck(c, v, t, f, ctl, n)))
run(b, decks)


def rises(t, y, v):
    s = y > v / 2
    return t[1:][s[1:] & ~s[:-1]]


print("Standard-cell /2/3 cell (2 x sg13g2_dfrbp_1, nor2 + and2, one gate per loop), clock through 2 x inv_1 from")
print("80 ps source edges. OK = the output rises exactly once per 2 (ctl 0) or 3 (ctl 1) clock rises over the last")
print("40 clock cycles. ss at 1.14 V and 40 C; tt 1.2 V; ff 1.26 V, both 27 C.\n")
print(f"{'corner':>6} {'divide':>6} " + " ".join(f"{f/1e9:>7.2f}G" for f in FS))
for c, v, t in CASES:
    for ctl in (0, 1):
        row = []
        for f in FS:
            n = f"{c}_{ctl}_{f/1e9:.2f}"
            d = np.loadtxt(os.path.join(b, n + ".txt"))
            tt_, ck, a = d[:, 0], d[:, 1], d[:, 3]
            t0 = tt_[-1] - 40 / f
            rc, ra = rises(tt_, ck, v), rises(tt_, a, v)
            rc, ra = rc[rc > t0], ra[ra > t0]
            k = 3 if ctl else 2
            row.append("OK" if abs(len(ra) - len(rc) / k) <= 0.5 else "FAIL")
        print(f"{c:>6} {'/3' if ctl else '/2':>6} " + " ".join(f"{x:>8}" for x in row))
