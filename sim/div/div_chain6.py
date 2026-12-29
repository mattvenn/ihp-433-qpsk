#!/usr/bin/env python3
"""The full multi-modulus divider: six /2/3 cells, N = 64 + sum p_k 2^k (64-127). Cells 1-3 (cell 3 since 2026-12-29, Matt): Matt's TSPC cell with
H1 = NAND(q, p, modin), mod_out = AND(d, modin) and the falling-edge latch (tspclib cell(nand3, modout, modlatch),
Matt 2026-12-24). Cells 4-6: the same logic in IHP standard cells (Matt: standard cells after the first two):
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
from chain6lib import STD, TSPC, STDC, NTSPC, chain, ic, cross   # noqa: E402,F401  (netlist pieces shared with div_chain6_cosim.py)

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
ap.add_argument("--pex", default="", help="the extracted divider (layout/pex/divider.spice), ck an ideal pulse with the extracted clock tap's edges; only top-level nodes are saved")
ap.add_argument("--edges", default="", help="--pex: ck rise,fall in ps (full-swing ramp) in place of the tap's")
ap.add_argument("--tag", default="")
ap.add_argument("--tspcpex", default="", help="--hyb tspc: this tspc23 extraction in place of layout/pex/tspc23.spice")
ap.add_argument("--stdpex", default="", help="--hyb std: this std23 extraction in place of layout/pex/std23.spice")
ap.add_argument("--hyb", default="", help="diagnostic: comma list of tspc / std / chan: the extracted tspc23 or std23 cells "
                "(layout/pex/) in place of the schematic ones, chan = lumped C on q1..q6, mo2..mo6 (CHAN, from the divider extraction)")
ap.add_argument("--analyse-only", action="store_true")
A = ap.parse_args()
b = build_dir("div_chain6" + ("_pex" if A.pex else "") + ("_hyb_" + A.hyb.replace(",", "_") if A.hyb else "") + A.tag)
f = A.f * 1e9
T = 1 / f

# --pex: ck edges of the ring's extracted clock tap driving the extracted first TSPC cell (layout/ring_dac_notes.md
# "Clock tap: sweep and fix", final extraction: 10-90 % rise / fall ss 1.16 V 78.8 / 69.1 ps, tt 61.9 / 53.6 ps, ff 1.26 V
# 48.7 / 47.4 ps), as full-swing linear ramps (10-90 % / 0.8)
PEX_EDGE = {"ss": (78.8e-12 / 0.8, 69.1e-12 / 0.8), "tt": (61.9e-12 / 0.8, 53.6e-12 / 0.8), "ff": (48.7e-12 / 0.8, 47.4e-12 / 0.8)}


# --hyb chan: wiring C of the divider's row-1 jogs and Metal4 channel per net (divider extraction net total minus the
# pin C of the cell extractions on that net, layout/pex/divider.spice, 2026-12-29), lumped to ground
CHAN = {"q1": 40.7 - 17.4 - 23.3, "q2": 64.5 - 17.4 - 10.3, "q3": 33.6 - 9.8 - 10.3, "q4": 36.9 - 9.8 - 10.3,
        "q5": 35.5 - 9.8 - 10.3, "mo2": 14.0 - 2.8 - 10.8, "mo3": 33.2 - 0.9 - 10.8, "mo4": 43.1 - 0.9 - 9.8,
        "mo5": 40.5 - 0.9 - 9.8, "mo6": 21.6 - 0.9 - 9.8}
CHAN = {n: max(c, 0.0) for n, c in CHAN.items()}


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
    xs = chain()
    cells = TSPC + STDC
    ick = ic(v, seed)
    save = (f"v(ck) v(q6) v(q1) v(q2) v(q3) v(mo1) v(p{dif[0] if tog is not None else 0}) v(mo2) v(x1.hold) v(x2.hold) v(mo6) v(mo5) "
            "v(q5) v(x3.hold) v(x4.hold) v(x5.hold) v(x6.hold) "
            # hd exists only in the standard cells: a TSPC cell's slot repeats its hold (keeps the columns in place)
            + " ".join(f"v(x{k}.{'hd' if k > NTSPC else 'hold'})" for k in range(3, 7)) + " v(q4) v(mo3) v(mo4)")
    edge = (80e-12, 80e-12)
    if A.hyb:
        hy = A.hyb.split(",")
        cells = ""
        for nm_, on, sch in (("tspc23", "tspc" in hy, TSPC), ("std23", "std" in hy, STDC)):
            if on:   # the extracted cell behind a wrapper with the bench's port order; internal nodes under .xp
                pp_ = A.stdpex if (nm_ == "std23" and A.stdpex) else A.tspcpex if (nm_ == "tspc23" and A.tspcpex) else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "layout", "pex", nm_ + ".spice")
                src_ = open(pp_).read()
                cells += (src_.replace(f".subckt {nm_} ", f".subckt {nm_}_x ") + f".subckt {nm_} ck q p modin modout vdd\n"
                          f"Xp ck p modin q modout vdd 0 {nm_}_x\n.ends {nm_}\n")
                ks = tuple(range(1, NTSPC + 1)) if nm_ == "tspc23" else tuple(range(NTSPC + 1, 7))
                for k in ks:
                    ick = ick.replace(f"v(X{k}.hold)", f"v(X{k}.xp.hold)")
                    save = save.replace(f"v(x{k}.hold)", f"v(x{k}.xp.hold)").replace(f"v(x{k}.hd)", f"v(x{k}.xp.hd)")
            else:
                cells += sch
        if "chan" in hy:
            xs += "".join(f"Cch_{n} {n} 0 {c}f\n" for n, c in CHAN.items())
    if A.pex:   # the extracted divider (6 cells, ck an input); ck an ideal pulse with the extracted tap's edges
        assert tog is None and seed is None, "--pex: static p bits, default start only"
        cells = f".include {os.path.abspath(A.pex)}\n"
        xs = "Xd ck p0 p1 p2 p3 p4 p5 mo1 mo6 q6 vdd 0 divider\n"
        ick = ""
        save = "v(ck) v(q6) v(xd.q1) v(xd.q2) v(xd.q3) v(mo1) v(p0) v(xd.mo2) v(xd.q4) v(mo6) v(xd.mo3) v(xd.mo4)"
        edge = tuple(float(x) * 1e-12 for x in A.edges.split(",")) if A.edges else PEX_EDGE[c]
    tr_, tf_ = edge
    return f"""* 6-cell multi-modulus divider, N = {N}
.lib cornerMOSlv.lib mos_{c}
.include {STD}
.temp {t}
{cells}
Vdd vdd 0 {v}
{src}Vck ck 0 PULSE(0 {v} 0.1n {tr_:.4g} {tf_:.4g} {T/2 - (tr_ + tf_) / 2:.4g} {T})
{xs}Cq6 q6 0 20f
Cm1 mo1 0 5f
{ick}
.control
tran 1p {tstop:.4g} 0 2p
wrdata {name}.txt {save}
.endc
.end
"""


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
