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
from biaslib import build_dir, run, pvt, pvt_name   # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tspclib import cell   # noqa: E402

CASES = {"ss": (1.14, 40), "tt": (1.2, 27), "ff": (1.26, 27)}   # a bare corner name keeps its old supply / temperature
NCYC = 60

ap = argparse.ArgumentParser()
ap.add_argument("--corners", default="tt", help="corner list (biaslib.pvt): tt,ss / full / ss@1.10@40")
ap.add_argument("--freqs", default="1.74", help="GHz, comma separated")
ap.add_argument("--analyse-only", action="store_true")
ap.add_argument("--nand3", action="store_true", help="H1 as NAND(q, p, modin): '/3' = p 1, modin 1; '/2' = p 0, modin 1")
ap.add_argument("--modout", action="store_true", help="with --nand3: add mod_out = AND(d, modin) (and2_1) and the wider NOR")
ap.add_argument("--latch", action="store_true", help="with --modout: mod_out through the falling-edge latch")
ap.add_argument("--pex", default="", help="extracted cell instead of the schematic, e.g. layout/pex/tspc23.spice (needs --latch)")
ap.add_argument("--save", default="", help="extra nodes to write, comma separated (e.g. d,a,bb,x)")
A = ap.parse_args()
b = build_dir(("div23_tspc3l" + ("_pex" if A.pex else "")) if A.latch else "div23_tspc3m" if A.modout else "div23_tspc3" if A.nand3 else "div23_tspc")
if A.modout:
    A.save = ",".join(x for x in ["modout"] + A.save.split(",") if x)
COND = [(c,) + CASES[c] if c in CASES and "@" not in c else None for c in A.corners.split(",")]
COND = [x for x in COND if x] + [x for tok in A.corners.split(",") if tok not in CASES for x in pvt(tok)]


STD = "/foss/pdks/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice"
# mod_out's load: the faster cell's H1 modin devices (NMOS 3 x 2 um, PMOS 2 x 4 um gates)
LOAD = (f".include {STD}\n" + "".join(f"XLn{i} 0 modout 0 0 sg13_lv_nmos w=2u l=0.13u ng=1 m=1\n" for i in range(3))
        + "".join(f"XLp{i} vdd modout vdd vdd sg13_lv_pmos w=4u l=0.13u ng=1 m=1\n" for i in range(2)))
if A.pex:
    assert A.latch, "the extracted cell is cell(nand3, modout, modlatch): use --nand3 --modout --latch"
    PEXF = os.path.abspath(A.pex)
H = "xc." if A.pex else ""   # internal nodes inside the extracted cell
EXTRA = "".join(f" v({n if n in ('modout', 'q', 'ck') else H + n})" for n in A.save.split(",") if n)


def dut():
    if A.pex:
        return f".include {PEXF}\nXc ck p modin q modout vdd 0 tspc23\n"
    return cell(nand3=A.nand3, modout=A.modout, modlatch=A.latch)


def deck(c, v, t, f, ctl, name):
    T = 1 / f
    return f"""* TSPC /2/3 cell at {f/1e9:.2f} GHz, ctl {ctl}
.lib cornerMOSlv.lib mos_{c}
.temp {t}
Vdd vdd 0 {v}
{f"Vp p 0 {v * ctl}{chr(10)}Vm modin 0 {v}" if A.nand3 else f"Vctl ctl 0 {v * ctl}"}
Vck ck 0 PULSE(0 {v} 0.1n 80p 80p {T/2-80e-12} {T})
{dut()}Cq q 0 20f
{LOAD if A.modout else ""}
.ic v(q)=0 v({H}hold)=0
.control
tran 1p {NCYC*T + 0.1e-9} 0 2p
wrdata {name}.txt v(ck) v(q) v({H}hold) i(Vck){EXTRA}
.endc
.end
"""


keys, decks = [], []
for c, v, t in COND:
    for ctl in (0, 1):
        for fg in [float(x) for x in A.freqs.split(",")]:
            n = (f"{c}_{ctl}_{fg:.2f}" if (c, v, t) == ((c,) + CASES.get(c, (0, 0))) else f"{pvt_name(c, v, t)}_{ctl}_{fg:.2f}")
            keys.append((c, v, t, ctl, fg * 1e9, n))
            decks.append((n, deck(c, v, t, fg * 1e9, ctl, n)))
if not A.analyse_only:
    run(b, decks)


def cross(t, y, v, rising=True):
    s = y > v / 2
    m = (s[1:] & ~s[:-1]) if rising else (~s[1:] & s[:-1])
    return t[1:][m]


if A.nand3:
    print("H1 as a 3-input NAND(q, p, modin), stack ha-modin-q-p, NMOS 3 x 2 um each, third PMOS 2 x 4 um (Matt, 2026-12-24);")
    print("'/3' is p = 1, modin = 1; '/2' is p = 0, modin = 1 (p alone must block the swallow).\n")
print("Matt's TSPC /2/3 cell (30 transistors, Matt's sizing rules), ideal clock with 80 ps edges onto the clock gates,")
print("Q loaded with 20 fF. Over the last 40 clock cycles: OK = Q rises once per 2 (ctl 0) or 3 (ctl 1) clock rises.\n")
print("clk->Q is measured per edge (to Q rising, to Q falling): a median over both mixes the two delays")
print("differently in /2 and /3 and once made /3 look 35 ps faster than /2.\n")
print(f"{'corner':>6} {'VDD':>5} {'T':>3} {'f GHz':>6} {'divide':>6} {'result':>6} {'clk->Qr ps':>10} {'clk->Qf ps':>10} {'hold pulse ps':>13} {'Q period ps':>11}")
RES = {}
for c, v, tc, ctl, f, n in keys:
    d = np.loadtxt(os.path.join(b, n + ".txt"))
    t, ck, q, hold = d[:, 0], d[:, 1], d[:, 3], d[:, 5]
    t0 = t[-1] - 40 / f
    rc, rq = cross(t, ck, v), cross(t, q, v)
    rc, rq = rc[rc > t0], rq[rq > t0]
    k = 3 if ctl else 2
    qp = np.diff(rq)                                   # every Q period k clocks (+-5 %): catches one missed cycle
    ok = abs(len(rq) - len(rc) / k) <= 0.5 and len(qp) > 3 and bool(np.all(np.abs(qp * f - k) < 0.05 * k))
    RES[(c, v, tc, ctl, f)] = ok
    fq = cross(t, q, v, rising=False)
    fq = fq[fq > t0]

    def tcq(qe):
        return [qe[qe > r][0] - r for r in rc[:-1] if np.any(qe > r) and qe[qe > r][0] - r < 1 / f]
    tr, tf = tcq(rq), tcq(fq)
    hu, hd = cross(t, hold, v), cross(t, hold, v, rising=False)
    hu = hu[hu > t0]
    hw = [hd[hd > u][0] - u for u in hu if np.any(hd > u)]
    per = np.median(np.diff(rq)) if len(rq) > 1 else 0
    print(f"{c:>6} {v:5.2f} {tc:3.0f} {f/1e9:6.2f} {'/3' if ctl else '/2':>6} {'OK' if ok else 'FAIL':>6} "
          f"{np.median(tr)*1e12 if tr else 0:10.0f} {np.median(tf)*1e12 if tf else 0:10.0f} "
          f"{np.median(hw)*1e12 if hw else 0:13.0f} {per*1e12:11.0f}")

if A.modout:   # mod_out = AND(d, modin): delay from the clock's rising edge (mid-swing) to mod_out's edges
    print("\nmod_out (modin held high, so mod_out = d): clock rise -> mod_out rise / fall, ps (budget: about 310 ps for rise)")
    for c, v, tc, ctl, f, n in keys:
        d = np.loadtxt(os.path.join(b, n + ".txt"))
        t, ck, mo = d[:, 0], d[:, 1], d[:, 9]
        t0 = t[-1] - 40 / f
        rc = cross(t, ck, v); rc = rc[rc > t0]
        mr, mf = cross(t, mo, v), cross(t, mo, v, rising=False)
        def dl(e):
            return [e[e > r][0] - r for r in rc if np.any(e > r) and e[e > r][0] - r < 1 / f]
        r_, f_ = dl(mr), dl(mf)
        print(f"{c:>6} {v:5.2f} {tc:3.0f} {f/1e9:6.2f} {'/3' if ctl else '/2':>3}  rise {np.median(r_)*1e12 if r_ else 0:5.0f}  fall {np.median(f_)*1e12 if f_ else 0:5.0f}")

# highest frequency that works with every lower one working too (the first failure ends the run of passes)
fl = sorted({f for *_, f in RES})
print("\nHighest working frequency (all lower ones work too), GHz, and margin over 1.74 GHz")
print(f"{'corner':>6} {'VDD':>5} {'T':>3} {'/2':>6} {'/3':>6} {'margin':>7}")
for c, v, tc in COND:
    mx = []
    for ctl in (0, 1):
        m = 0
        for f in fl:
            if RES.get((c, v, tc, ctl, f)):
                m = f
            else:
                break
        mx.append(m)
    print(f"{c:>6} {v:5.2f} {tc:3.0f} {mx[0]/1e9:6.2f} {mx[1]/1e9:6.2f} {min(mx)/1.74e9:6.2f}x")
