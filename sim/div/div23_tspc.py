#!/usr/bin/env python3
"""Matt's TSPC /2/3 cell (sketch 2026-12-22), first test. Netlist and bench by Claude; topology and sizing rules Matt's.

Main flip-flop: 4 TSPC stages D -> A -> B (PMOS-clocked, transparent when clk is low) -> X -> Q (NMOS-clocked,
transparent when clk is high); D = NOR(Q, hold), a static NOR in the loop. Hold flip-flop: the same, its first stage a
PMOS-clocked NAND(Q, ctl) (one clock PMOS shared by the parallel pull-ups), so hold = AND(Q, ctl) one clock later.
ctl = 0: /2, ctl = 1: /3 (Q, hold: 00 -> 10 -> 01 -> 00).

Sizes (Matt's rules, um, L = 0.13): NMOS 2, PMOS 4; each transistor in a stack of two doubled; stage 4 of the main
flip-flop (drives the NOR, the hold flip-flop and the next cell) doubled again. Widths over 2 um are built from 2 um
fingers (biaslib).

Bench: tt, 27 C, 1.2 V, clock from an ideal source with 80 ps edges straight onto the 8 clock gates (no buffer yet:
about 48 um of gate); Q loaded with 20 fF for the next cell's clock input. Over the last 40 clock cycles: does Q rise
once per 2 (ctl 0) or 3 (ctl 1) clocks; clock-to-Q; how wide the hold pulse is.

    tools/osic-mac python3 sim/div/div23_tspc.py [--corners tt] [--freqs 1.74] > sim/div/results/div23_tspc_tt.txt
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bias"))
from biaslib import build_dir, run, nm, pm   # noqa: E402

L = 0.13
WN, WP = 2.0, 4.0
CASES = {"ss": (1.14, 40), "tt": (1.2, 27), "ff": (1.26, 27)}
NCYC = 60

ap = argparse.ArgumentParser()
ap.add_argument("--corners", default="tt")
ap.add_argument("--freqs", default="1.74", help="GHz, comma separated")
A = ap.parse_args()
b = build_dir("div23_tspc")


def pstage(pre, inp, out, wp=WP, wn=WN):
    """PMOS-clocked stage: VDD - P(in) - P(clk) - out - N(in) - GND (stacked PMOS doubled)."""
    return (pm(f"{pre}pi", f"{pre}m", inp, "vdd", 2 * wp, L) + pm(f"{pre}pc", out, "ck", f"{pre}m", 2 * wp, L)
            + nm(f"{pre}ni", out, inp, "0", wn, L))


def nstage(pre, inp, out, wp=WP, wn=WN):
    """NMOS-clocked stage: VDD - P(in) - out - N(clk) - N(in) - GND (stacked NMOS doubled)."""
    return (pm(f"{pre}pi", out, inp, "vdd", wp, L) + nm(f"{pre}nc", out, "ck", f"{pre}m", 2 * wn, L)
            + nm(f"{pre}ni", f"{pre}m", inp, "0", 2 * wn, L))


def cell():
    s = "* main flip-flop\n"
    s += pstage("S1", "d", "a") + pstage("S2", "a", "bb") + nstage("S3", "bb", "x")
    s += nstage("S4", "x", "q", wp=2 * WP, wn=2 * WN)                      # drives NOR, hold flop, next cell: x2
    s += "* NOR(q, hold) -> d: PMOS in series (doubled), NMOS in parallel\n"
    s += pm("Npq", "nm", "q", "vdd", 2 * WP, L) + pm("Nph", "d", "hold", "nm", 2 * WP, L)
    s += nm("Nnq", "d", "q", "0", WN, L) + nm("Nnh", "d", "hold", "0", WN, L)
    s += "* hold flip-flop: first stage a PMOS-clocked NAND(q, ctl)\n"
    s += pm("H1pq", "h1m", "q", "vdd", 2 * WP, L) + pm("H1pc", "h1m", "ctl", "vdd", 2 * WP, L)
    s += pm("H1pk", "ha", "ck", "h1m", 2 * WP, L)
    s += nm("H1nq", "ha", "q", "h1n", 2 * WN, L) + nm("H1nc", "h1n", "ctl", "0", 2 * WN, L)
    s += pstage("H2", "ha", "hb") + nstage("H3", "hb", "hx") + nstage("H4", "hx", "hold")
    return s


def deck(c, f, ctl, name):
    v, t = CASES[c]
    T = 1 / f
    return f"""* TSPC /2/3 cell at {f/1e9:.2f} GHz, ctl {ctl}
.lib cornerMOSlv.lib mos_{c}
.temp {t}
Vdd vdd 0 {v}
Vctl ctl 0 {v * ctl}
Vck ck 0 PULSE(0 {v} 0.1n 80p 80p {T/2-80e-12} {T})
{cell()}Cq q 0 20f
.ic v(q)=0 v(hold)=0
.control
tran 1p {NCYC*T + 0.1e-9} 0 2p
wrdata {name}.txt v(ck) v(q) v(hold) i(Vck)
.endc
.end
"""


keys, decks = [], []
for c in A.corners.split(","):
    for ctl in (0, 1):
        for fg in [float(x) for x in A.freqs.split(",")]:
            n = f"{c}_{ctl}_{fg:.2f}"
            keys.append((c, ctl, fg * 1e9, n))
            decks.append((n, deck(c, fg * 1e9, ctl, n)))
run(b, decks)


def cross(t, y, v, rising=True):
    s = y > v / 2
    m = (s[1:] & ~s[:-1]) if rising else (~s[1:] & s[:-1])
    return t[1:][m]


print("Matt's TSPC /2/3 cell (30 transistors, Matt's sizing rules), ideal clock with 80 ps edges onto the clock gates,")
print("Q loaded with 20 fF. Over the last 40 clock cycles: OK = Q rises once per 2 (ctl 0) or 3 (ctl 1) clock rises.\n")
print(f"{'corner':>6} {'f GHz':>6} {'divide':>6} {'result':>6} {'clk->Q ps':>9} {'hold pulse ps':>13} {'Q period ps':>11}")
for c, ctl, f, n in keys:
    v = CASES[c][0]
    d = np.loadtxt(os.path.join(b, n + ".txt"))
    t, ck, q, hold = d[:, 0], d[:, 1], d[:, 3], d[:, 5]
    t0 = t[-1] - 40 / f
    rc, rq = cross(t, ck, v), cross(t, q, v)
    rc, rq = rc[rc > t0], rq[rq > t0]
    k = 3 if ctl else 2
    ok = abs(len(rq) - len(rc) / k) <= 0.5
    s = q > v / 2
    qx = t[1:][s[1:] != s[:-1]]
    qx = qx[qx > t0]
    tcq = [qx[qx > r][0] - r for r in rc[:-1] if np.any(qx > r) and qx[qx > r][0] - r < 0.5 / f]
    hu, hd = cross(t, hold, v), cross(t, hold, v, rising=False)
    hu = hu[hu > t0]
    hw = [hd[hd > u][0] - u for u in hu if np.any(hd > u)]
    per = np.median(np.diff(rq)) if len(rq) > 1 else 0
    print(f"{c:>6} {f/1e9:6.2f} {'/3' if ctl else '/2':>6} {'OK' if ok else 'FAIL':>6} "
          f"{np.median(tcq)*1e12 if tcq else 0:9.0f} {np.median(hw)*1e12 if hw else 0:13.0f} {per*1e12:11.0f}")
