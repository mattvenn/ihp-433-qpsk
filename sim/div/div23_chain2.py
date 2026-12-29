#!/usr/bin/env python3
"""Two of Matt's TSPC /2/3 cells as a multi-modulus chain (N = 4 + 2 p1 + p0): cell 1 clocked by the ring, cell 2 by
cell 1's q; cell 2's mod_out (AND(d, modin), standard cell) drives cell 1's modin; cell 2's modin is tied high (the last
cell). Each cell is cell(nand3=True, modout=True) from tspclib (Matt's design, 2026-12-24). Netlist and bench by Claude.

PASS = over the last 60 ring cycles, cell 2's output (q2) rises once every N ring cycles exactly.

    MAXPAR=2 tools/osic-mac python3 sim/div/div23_chain2.py [--corners ss@1.16@40,tt@1.2@27] [--f 1.74]
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bias"))
from biaslib import build_dir, run, pvt, pvt_name   # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tspclib import cell   # noqa: E402

STD = "/foss/pdks/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice"
NCYC = 140

ap = argparse.ArgumentParser()
ap.add_argument("--corners", default="ss@1.16@40,tt@1.2@27")
ap.add_argument("--f", type=float, default=1.74, help="ring clock, GHz")
ap.add_argument("--ns", default="4,5,6,7")
ap.add_argument("--delays", default="", help="ps, extra ideal delay from mod_out2 to cell 1's modin (empty: none)")
ap.add_argument("--latch", action="store_true", help="mod_out through the falling-edge latch (cell(modlatch=True))")
ap.add_argument("--pex", default="", help="extracted cell instead of the schematic, e.g. layout/pex/tspc23.spice (needs --latch)")
ap.add_argument("--analyse-only", action="store_true")
A = ap.parse_args()
b = build_dir(("div23_chain2l" + ("_pex" if A.pex else "")) if A.latch else "div23_chain2")
f = A.f * 1e9
T = 1 / f
SUB = ".subckt tspc23 ck q p modin modout vdd\n" + cell(nand3=True, modout=True, modlatch=A.latch) + ".ends tspc23\n"
if A.pex:   # the extracted cell (ports ck p modin q modout vdd vss) behind a wrapper with the bench's port order
    assert A.latch, "the extracted cell has the mod latch: use --latch"
    SUB = (f".include {os.path.abspath(A.pex)}\n.subckt tspc23w ck q p modin modout vdd\nXp ck p modin q modout vdd 0 tspc23\n"
           ".ends tspc23w\n")
CELL = "tspc23w" if A.pex else "tspc23"
IC = (".ic v(q1)=0 v(X1.xp.hold)=0 v(q2)=0 v(X2.xp.hold)=0" if A.pex else ".ic v(X1.q)=0 v(X1.hold)=0 v(X2.q)=0 v(X2.hold)=0")


# the extra delay: cell 2's mod_out (mo2, loaded like cell 1's H1 modin devices) -> ideal delay -> mo2d (50 ps edges) -> cell 1
DLOAD = ("".join(f"XLn{i} 0 mo2 0 0 sg13_lv_nmos w=2u l=0.13u ng=1 m=1\n" for i in range(3))
         + "".join(f"XLp{i} vdd mo2 vdd vdd sg13_lv_pmos w=4u l=0.13u ng=1 m=1\n" for i in range(2)))


def deck(c, v, t, N, name, dly=None):
    ex = "" if dly is None else (DLOAD + f"""Aadc [mo2] [mo2a] adcb
Abuf mo2a mo2b dbuf
Adac [mo2b] [mo2d] dacb
.model adcb adc_bridge(in_low={v/2 - 0.01} in_high={v/2 + 0.01} rise_delay=1e-12 fall_delay=1e-12)
.model dbuf d_buffer(rise_delay={max(1e-12, dly*1e-12):.4g} fall_delay={max(1e-12, dly*1e-12):.4g})
.model dacb dac_bridge(out_low=0 out_high={v} out_undef={v/2} t_rise=50p t_fall=50p)
""")
    p0, p1 = (N - 4) & 1, ((N - 4) >> 1) & 1
    return f"""* 2-cell TSPC chain, N = {N}
.lib cornerMOSlv.lib mos_{c}
.include {STD}
.temp {t}
{SUB}
Vdd vdd 0 {v}
Vp0 p0 0 {v * p0}
Vp1 p1 0 {v * p1}
Vck ck 0 PULSE(0 {v} 0.1n 80p 80p {T/2-80e-12} {T})
X1 ck q1 p0 {"mo2" if dly is None else "mo2d"} mo1 vdd {CELL}
{ex}
X2 q1 q2 p1 vdd mo2 vdd {CELL}
Cq2 q2 0 20f
Cm1 mo1 0 5f
{IC}
.control
tran 1p {NCYC*T + 0.1e-9} 0 2p
wrdata {name}.txt v(ck) v(q1) v(q2) v({"mo2" if dly is None else "mo2d"})
.endc
.end
"""


keys, decks = [], []
for c, v, t in pvt(A.corners):
    for N in [int(x) for x in A.ns.split(",")]:
        for dly in ([float(x) for x in A.delays.split(",")] if A.delays else [None]):
            n = f"{pvt_name(c, v, t)}_{A.f:.2f}_N{N}" + ("" if dly is None else f"_d{dly:.0f}")
            keys.append((c, v, t, N, n, dly))
            decks.append((n, deck(c, v, t, N, n, dly)))
if not A.analyse_only:
    run(b, decks)


def cross(t, y, v, rising=True):
    s = y > v / 2
    return t[1:][(s[1:] & ~s[:-1]) if rising else (~s[1:] & s[:-1])]


print(__doc__.split("\n\n")[0] + "\n")
print(f"ring clock {A.f:.2f} GHz. Last 60 ring cycles. mod2: q1 rise -> cell 1's modin rise / fall (after any extra delay; median, ps).\n")
print(f"{'corner':>6} {'VDD':>5} {'T':>3} {'N':>2} {'extra':>5} {'result':>6} {'mod2 r':>6} {'mod2 f':>6}  q2 periods (ring cycles) / q1 periods")
for c, v, tc, N, n, dly in keys:
    x = np.loadtxt(os.path.join(b, n + ".txt"))
    t, q1, q2, m2 = x[:, 0], x[:, 3], x[:, 5], x[:, 7]
    t0 = t[-1] - 60 * T
    r1, r2 = cross(t, q1, v), cross(t, q2, v)
    p2 = np.round(np.diff(r2[r2 > t0]) / T).astype(int)
    p1 = np.round(np.diff(r1[r1 > t0]) / T).astype(int)
    ok = len(p2) >= 5 and bool(np.all(p2 == N))
    mr, mf = cross(t, m2, v), cross(t, m2, v, False)

    def dl(e):
        return [e[e > r][0] - r for r in r1[r1 > t0] if np.any(e > r) and e[e > r][0] - r < 2 * T]
    a, bb = dl(mr), dl(mf)
    print(f"{c:>6} {v:5.2f} {tc:3.0f} {N:2d} {'-' if dly is None else f'{dly:.0f}':>5} {'PASS' if ok else 'FAIL':>6} {np.median(a)*1e12 if a else 0:6.0f} "
          f"{np.median(bb)*1e12 if bb else 0:6.0f}  {' '.join(map(str, p2[:8]))} / {' '.join(map(str, p1[:10]))}")
