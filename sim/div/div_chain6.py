#!/usr/bin/env python3
"""The full multi-modulus divider: six /2/3 cells, N = 64 + sum p_k 2^k (64-127). Cells 1-2: Matt's TSPC cell with
H1 = NAND(q, p, modin), mod_out = AND(d, modin) and the falling-edge latch (tspclib cell(nand3, modout, modlatch),
Matt 2026-12-24). Cells 3-6: the same logic in IHP standard cells (Matt: standard cells after the first two):
q = DFF(NOR(q, hold)), hold = DFF(AND3(q, p, modin)), mod_out = AND2(d, modin) through a latch transparent while the
cell's clock is low (sg13g2_dllrq_1), so mod_out changes on the falling edge as in the TSPC cell. Each cell is clocked
by the previous cell's q; cell k's modin is cell k+1's mod_out; cell 6's modin is tied high. Netlist and bench by
Claude; the p bits are static for each run (the reload timing is not tested here).

PASS = the last three periods of cell 6's output (q6) are each exactly N ring cycles.

    MAXPAR=2 tools/osic-mac python3 sim/div/div_chain6.py [--corners ss@1.16@40] [--f 1.74] [--ns 64,69,127]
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
NS = "64,65,66,68,69,70,72,73,80,85,96,106,127"   # every p bit alone, 69 / 70 (the operating point), alternating, all ones

ap = argparse.ArgumentParser()
ap.add_argument("--corners", default="ss@1.16@40,tt@1.2@27,ff@1.23@20")
ap.add_argument("--f", type=float, default=1.74, help="ring clock, GHz")
ap.add_argument("--ns", default=NS)
ap.add_argument("--periods", type=int, default=5, help="chain periods simulated (the last three are checked)")
ap.add_argument("--states", type=int, default=0, help="power-up test: this many random starting states (q and hold of all six cells) per N and corner")
ap.add_argument("--toggle", default="", help="p-bit reload test: comma list of delays (ps) from mod1 rising to p0 / p1 flipping (N alternates 69 / 70)")
ap.add_argument("--tclk", default="mo1", choices=["mo1", "mo6"], help="the edge the toggle test changes p after: mod1 rising (default) or mod6 rising (the sigma-delta clock, Matt 2026-12-25)")
ap.add_argument("--tpair", default="69,70", help="the two N values the toggle test alternates between (A when the toggle is 1, B when 0)")
ap.add_argument("--analyse-only", action="store_true")
A = ap.parse_args()
b = build_dir("div_chain6")
f = A.f * 1e9
T = 1 / f

TSPC = ".subckt tspc23 ck q p modin modout vdd\n" + cell(nand3=True, modout=True, modlatch=True) + ".ends tspc23\n"
STDC = """.subckt std23 ck q p modin modout vdd
XQ q qn ck d vdd vdd 0 sg13g2_dfrbp_1
XN d q hold vdd 0 sg13g2_nor2_1
XA hd q p modin vdd 0 sg13g2_and3_1
XH hold holdn ck hd vdd vdd 0 sg13g2_dfrbp_1
XM moa d modin vdd 0 sg13g2_and2_1
XL modout moa ck vdd vdd 0 sg13g2_dllrq_1
.ends std23
"""


def deck(c, v, t, N, name, seed=None, tog=None):
    p = [((N - 64) >> k) & 1 for k in range(6)]
    tstop = A.periods * N * T + 0.2e-9
    TA, TB = (int(x) for x in A.tpair.split(","))
    pa, pb = [((TA - 64) >> k) & 1 for k in range(6)], [((TB - 64) >> k) & 1 for k in range(6)]
    dif = [k for k in range(6) if pa[k] != pb[k]]
    src = "".join(f"Vp{k} p{k} 0 {v * (p[k] if tog is None else pa[k])}\n" for k in range(6) if tog is None or k not in dif)
    if tog is not None:   # toggle flip-flop on mod1 rising: the bits that differ follow Q (N = A) or not Q (N = B)
        drv = " ".join("tq" if pa[k] else "nq" for k in dif)
        outs = " ".join(f"p{k}" for k in dif)
        src += f"""Aadc [{A.tclk}] [mod] adcb
Aff nq mod null null tq nq dff1
Adac [{drv}] [{outs}] dacb
.model adcb adc_bridge(in_low={v/2 - 0.01} in_high={v/2 + 0.01} rise_delay=1e-12 fall_delay=1e-12)
.model dff1 d_dff(clk_delay={max(tog, 1) * 1e-12:.4g} set_delay=1e-12 reset_delay=1e-12 rise_delay=1e-12 fall_delay=1e-12 ic=0)
.model dacb dac_bridge(out_low=0 out_high={v} out_undef={v/2} t_rise=50p t_fall=50p)
"""
    clk = ["ck", "q1", "q2", "q3", "q4", "q5"]
    mi = ["mo2", "mo3", "mo4", "mo5", "mo6", "vdd"]
    xs = "".join(f"X{k + 1} {clk[k]} q{k + 1} p{k} {mi[k]} mo{k + 1} vdd {'tspc23' if k < 2 else 'std23'}\n" for k in range(6))
    return f"""* 6-cell multi-modulus divider, N = {N}
.lib cornerMOSlv.lib mos_{c}
.include {STD}
.temp {t}
{TSPC}{STDC}
Vdd vdd 0 {v}
{src}Vck ck 0 PULSE(0 {v} 0.1n 80p 80p {T/2-80e-12} {T})
{xs}Cq6 q6 0 20f
Cm1 mo1 0 5f
{ic(v, seed)}
.control
tran 1p {tstop:.4g} 0 2p
wrdata {name}.txt v(ck) v(q6) v(q1) v(q2) v(q3) v(mo1) v(p{dif[0] if tog is not None else 0}) v(mo2) v(x1.hold) v(x2.hold) v(mo6) v(mo5) v(q5) v(x3.hold) v(x4.hold) v(x5.hold) v(x6.hold) v(x3.hd) v(x4.hd) v(x5.hd) v(x6.hd) v(q4) v(mo3) v(mo4)
.endc
.end
"""


def ic(v, seed):
    """Starting state. Default: cells 1-2 cleared, as before. With a seed: q and hold of every cell random."""
    if seed is None:
        return ".ic v(q1)=0 v(X1.hold)=0 v(q2)=0 v(X2.hold)=0"
    rng = np.random.default_rng(seed)
    b = rng.integers(0, 2, 12)
    return ".ic " + " ".join(f"v(q{k + 1})={v * b[k]} v(X{k + 1}.hold)={v * b[6 + k]}" for k in range(6))


keys, decks = [], []
for c, v, t in pvt(A.corners):
    for d in ([int(x) for x in A.toggle.split(",")] if A.toggle else []):   # 69,70 toggles p0 / p1; 69,101 toggles p5 (cell 6)
        n = f"{pvt_name(c, v, t)}_{A.f:.2f}_tog{d}" + ("" if A.tpair == "69,70" else "_" + A.tpair.replace(",", "_")) + ("" if A.tclk == "mo1" else "_m6")
        keys.append((c, v, t, -d - 1, n))   # N < 0 marks a toggle run (delay = -N - 1)
        decks.append((n, deck(c, v, t, max(int(x) for x in A.tpair.split(',')), n, None, d)))
    for N in ([] if A.toggle else [int(x) for x in A.ns.split(",")]):
        for sd in (range(A.states) if A.states else [None]):
            n = f"{pvt_name(c, v, t)}_{A.f:.2f}_N{N}" + ("" if sd is None else f"_s{sd}")
            keys.append((c, v, t, N, n))
            decks.append((n, deck(c, v, t, N, n, sd)))
if not A.analyse_only:
    run(b, decks)


def cross(t, y, v):
    s = y > v / 2
    return t[1:][s[1:] & ~s[:-1]]


print(__doc__.split("\n\n")[0] + "\n")
print(f"ring clock {A.f:.2f} GHz, {A.periods} chain periods simulated.\n")
print(f"{'corner':>6} {'VDD':>5} {'T':>3} {'N':>4} {'p5..p0':>7} {'result':>6}  {'start':>5}  q6 periods (ring cycles)")
for c, v, tc, N, n in keys:
    try:
        x = np.loadtxt(os.path.join(b, n + ".txt"))
    except OSError:
        print(f"{c:>6} {v:5.2f} {tc:3.0f} {N:4d} {'':>7} {'NO RUN':>6}  {n.split('_')[-1] if A.states else ''}")
        continue
    t, q6 = x[:, 0], x[:, 3]
    per = np.round(np.diff(cross(t, q6, v)) / T).astype(int)
    if N < 0:   # p-bit reload test: PASS = the last four periods alternate 69 / 70
        l4 = per[-4:]
        ok = len(per) >= 5 and set(l4) <= {int(x) for x in A.tpair.split(',')} and bool(np.all(l4[1:] != l4[:-1]))
        r1 = cross(t, x[:, 11 if A.tclk == 'mo1' else 21], v)
        sp = x[:, 13] > v / 2
        rp = t[1:][sp[1:] != sp[:-1]]   # p0 edges, both ways
        dl = [rp[rp > a][0] - a for a in r1 if np.any(rp > a)]
        print(f"{c:>6} {v:5.2f} {tc:3.0f} {'tog':>4} {-N - 1:6d}ps {'PASS' if ok else 'FAIL':>6}  {A.tclk} -> p edge {np.median(dl) * 1e12 if dl else 0:6.0f} ps  {' '.join(map(str, per))}")
        continue
    ok = len(per) >= 3 and bool(np.all(per[-3:] == N))
    print(f"{c:>6} {v:5.2f} {tc:3.0f} {N:4d} {format(N - 64, '06b'):>7} {'PASS' if ok else 'FAIL':>6}  {n.split('_')[-1] if A.states else '':>5}  {' '.join(map(str, per))}")
