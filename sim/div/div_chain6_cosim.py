#!/usr/bin/env python3
"""Sigma-delta RTL driving the transistor-level 6-cell divider, end to end (ngspice d_cosim + Verilator).
Bench by Claude (2026-12-25); the divider chain is div_chain6.py's (chain6lib.py), the RTL verilog/rtl/sd_top.v.

Wiring: the chain's mod6 (cell 6's mod_out) -> adc_bridge -> sd_top.mod6 (the sigma-delta clock, through the RTL's
sd_clkgen buffer, modelled as a wire: verilog/sim/sg13g2_buf_8_beh.v). rst_n comes from a PWL through the same
adc_bridge, low for the first --reset-divs divisions; nint and frac are constant digital inputs (adc_bridge of vdd /
ground). sd_top.p[5:0] -> dac_bridge -> the chain's p0..p5 nets. The buffer + flop clock-to-p delay is modelled as
adc_bridge 100 ps + d_cosim output delay --tcq (default 0.8 ns) + dac_bridge 100 ps ramps (half to mid-supply).

Check: every division (mod1 rise to mod1 rise, in ring cycles) after the first mod6 edge is compared one for one with
the N the RTL registered at the last mod6 rise before that division began (mod6 rises about 7.8 ns before the next
mod1 rise, inside the divider's quiet window), and the post-reset divisions with the bit-exact model
(model/sd_model.py, reset(nint) then step(nint, frac)). PASS = every compared division matches exactly.
The q6 periods (the chain output) are listed too: they are the same sequence, offset by one division.

    MAXPAR=2 tools/osic-mac python3 sim/div/div_chain6_cosim.py [--corners tt@1.2@27] [--divs 8]
        [--nint 69] [--frac 27997] [--out sim/div/results/div_chain6_cosim_{corner}.txt]
    mutation tests (must FAIL): --mutant NTF (builds the RTL with -DMUTANT_NTF), --rtl-frac 16384 (the RTL gets a
        different frac from the model)
    --digital-only: an ideal 25 MHz mod6 instead of the chain (seconds; checks the d_cosim wiring and bit order)
"""
import argparse
import os
import re
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "bias"))
from biaslib import REPO, build_dir, run, pvt, pvt_name   # noqa: E402
sys.path.insert(0, HERE)
from chain6lib import STD, TSPC, STDC, chain, ic, cross   # noqa: E402
sys.path.insert(0, os.path.join(REPO, "model"))
from sd_model import Mash111   # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--corners", default="tt@1.2@27")
ap.add_argument("--f", type=float, default=1.74, help="ring clock, GHz")
ap.add_argument("--divs", type=int, default=8, help="divisions simulated after the reset")
ap.add_argument("--reset-divs", type=int, default=2, help="divisions with rst_n low at the start")
ap.add_argument("--nint", type=int, default=69)
ap.add_argument("--frac", type=int, default=27997, help="0x6D5D: N = 69.4272")
ap.add_argument("--rtl-frac", type=int, default=None, help="mutation test: frac given to the RTL (the model keeps --frac)")
ap.add_argument("--mutant", default="", help="mutation test: build the RTL with -DMUTANT_<name> (e.g. NTF)")
ap.add_argument("--tcq", type=float, default=0.8, help="d_cosim output delay, ns (plus 0.1 ns adc + 0.05 ns dac)")
ap.add_argument("--digital-only", action="store_true")
ap.add_argument("--out", default="", help="results file; {corner} is replaced by the corner name (ss / tt / ff)")
ap.add_argument("--analyse-only", action="store_true")
A = ap.parse_args()
rtl_frac = A.frac if A.rtl_frac is None else A.rtl_frac
b = build_dir("div_chain6_cosim")
T = 1 / (A.f * 1e9)
W = 16
VLSRC = "/foss/tools/ngspice/share/ngspice/scripts/src"


def build_so(mutant):
    """sd_top as a d_cosim shared library: the steps of ngspice's vlnggen script, run from Python (in this image
    vlnggen lower-cases its shell commands, so Verilator rejects --mdir). Ports in sd_top order, buses MSB first."""
    d = os.path.join(b, "vl_" + (mutant or "rtl"))
    so = os.path.join(d, "sd_top.so")
    rtl = [os.path.join(REPO, "verilog", "rtl", f) for f in ("sd_top.v", "sd_clkgen.v", "sd_mash111.v")]
    rtl.append(os.path.join(REPO, "verilog", "sim", "sg13g2_buf_8_beh.v"))
    if os.path.exists(so) and os.path.getmtime(so) > max(os.path.getmtime(f) for f in rtl):
        return so
    os.makedirs(d, exist_ok=True)
    va = ["-Wno-fatal", "--top-module", "sd_top"] + ([f"-DMUTANT_{mutant}"] if mutant else []) + rtl
    obj = os.path.join(d, "obj")
    sh = lambda c: subprocess.run(c, cwd=d, check=True, capture_output=True, text=True)   # noqa: E731
    sh(["verilator", "--Mdir", obj, "--prefix", "Vlng", "--CFLAGS", "-fpic", "--cc"] + va)
    hdr = open(os.path.join(obj, "Vlng.h")).read()
    files = {"INOUT": "inouts.h", "IN": "inputs.h", "OUT": "outputs.h"}
    lines = {k: ["/* Generated code: do not edit. */"] for k in files}
    for m in re.finditer(r"VL_(INOUT|IN|OUT)(\d*)\(&([^)]*)\)", hdr):
        lines[m.group(1)].append(f"VL_DATA({m.group(2)},{m.group(3)})")
    for k, fn in files.items():
        open(os.path.join(obj, fn), "w").write("\n".join(lines[k]) + "\n")
    sh(["verilator", "--Mdir", obj, "--prefix", "Vlng", "--CFLAGS", f"-I{VLSRC}", "--CFLAGS", "-fpic", "--cc",
        "--build", "--exe", f"{VLSRC}/verilator_main.cpp", f"{VLSRC}/verilator_shim.cpp"] + va)
    sh(["g++", "--shared", f"{obj}/verilator_shim.o", f"{obj}/verilated.o", f"{obj}/verilated_threads.o",
        f"{obj}/Vlng__ALL.a", "-pthread", "-lpthread", "-o", so])
    return so


def bits(x, n):
    return [(x >> k) & 1 for k in reversed(range(n))]   # MSB first


def deck(c, v, t, name, so, trst, tstop):
    one = lambda bb: " ".join("d1" if x else "d0" for x in bb)   # noqa: E731
    sd = f"""Aadc [mo6 rstn vdd 0] [dmo6 drstn d1 d0] adcb
Asd [dmo6 drstn {one(bits(A.nint, 7))} {one(bits(rtl_frac, W))}] [dp5 dp4 dp3 dp2 dp1 dp0] sdm
Adac [dp0 dp1 dp2 dp3 dp4 dp5] [p0 p1 p2 p3 p4 p5] dacb
Vrst rstn 0 PWL(0 0 {trst:.4g} 0 {trst + 50e-12:.4g} {v})
.model adcb adc_bridge(in_low={v/2 - 0.01} in_high={v/2 + 0.01} rise_delay=100p fall_delay=100p)
.model sdm d_cosim(simulation="{so}" delay={A.tcq}n)
.model dacb dac_bridge(out_low=0 out_high={v} out_undef={v/2} t_rise=100p t_fall=100p)
"""
    if A.digital_only:   # an ideal 25 MHz mod6, no chain
        body = f"Vm6 mo6 0 PULSE(0 {v} 20n 100p 100p 20n 40n)\nVm1 mo1 0 PULSE(0 {v} 27.8n 100p 100p 20n 40n)\n" \
               "Vq6 q6 0 0\n" + "".join(f"Rp{k} p{k} 0 1meg\n" for k in range(6))
        mos = ""
    else:
        body = f"Vck ck 0 PULSE(0 {v} 0.1n 80p 80p {T/2-80e-12} {T})\n{chain()}Cq6 q6 0 20f\nCm1 mo1 0 5f\n{ic(v, None)}\n"
        mos = f".lib cornerMOSlv.lib mos_{c}\n.include {STD}\n{TSPC}{STDC}"
    return f"""* 6-cell divider driven by the sigma-delta RTL (d_cosim), nint {A.nint}, frac {rtl_frac}
{mos}.temp {t}
Vdd vdd 0 {v}
{body}{sd}
.control
save v(q6) v(mo1) v(mo6) v(rstn) v(p0) v(p1) v(p2) v(p3) v(p4) v(p5)
tran 1p {tstop:.4g} 0 2p
let pv = v(p0) + 2 * v(p1) + 4 * v(p2) + 8 * v(p3) + 16 * v(p4) + 32 * v(p5)
set wr_singlescale
wrdata {name}.txt v(q6) v(mo1) v(mo6) v(rstn) pv
.endc
.end
"""


tag = ("_dig" if A.digital_only else "") + (f"_m{A.mutant}" if A.mutant else "") + \
      ("" if A.rtl_frac is None else f"_rf{A.rtl_frac}") + ("" if A.frac == 27997 and A.nint == 69 else f"_{A.nint}_{A.frac}")
so = build_so(A.mutant)
trst = (A.reset_divs + 0.5) * 64 * T          # the first divisions are N = 64 (p = 0 before the first mod6 edge)
tstop = (A.reset_divs + A.divs + 1.6) * (A.nint + 4) * T if not A.digital_only else (A.reset_divs + A.divs + 1.5) * 40e-9
trst = trst if not A.digital_only else (A.reset_divs + 0.25) * 40e-9 + 20e-9
keys, decks = [], []
for c, v, t in pvt(A.corners):
    n = f"{pvt_name(c, v, t)}_{A.f:.2f}_d{A.divs}{tag}"
    keys.append((c, v, t, n))
    decks.append((n, deck(c, v, t, n, so, trst, tstop)))
if not A.analyse_only:
    t0 = time.time()
    run(b, decks)
    wall = time.time() - t0


for c, v, tc, n in keys:
    out = []
    pr = lambda s="": out.append(s)   # noqa: E731
    pr(__doc__.split("\n\n")[0])
    pr(f"\ncorner {c} {v:.2f} V {tc:g} C, ring {A.f:.2f} GHz; nint {A.nint}, frac {A.frac} (model), {rtl_frac} (RTL)"
       f"{', RTL built with -DMUTANT_' + A.mutant if A.mutant else ''}; {A.reset_divs} reset divisions, {A.divs} after")
    log = open(os.path.join(b, n + ".log")).read() if os.path.exists(os.path.join(b, n + ".log")) else ""
    low = log.lower()
    pr(f"log: 'singular' {'FOUND' if 'singular' in low else 'none'}, 'timestep too small' "
       f"{'FOUND' if 'timestep too small' in low else 'none'}, 'Transient op started' {'yes' if 'transient op started' in low else 'no'}"
       f" (this ngspice prints 'Initial Transient Solution' instead: {'yes' if 'initial transient solution' in low else 'NO'})")
    try:
        x = np.loadtxt(os.path.join(b, n + ".txt"))
    except (OSError, ValueError):
        pr("NO RUN (no waveform file)")
        print("\n".join(out))
        continue
    t = x[:, 0]
    q6, mo1, mo6, rst = x[:, 1], x[:, 2], x[:, 3], x[:, 4]
    P = np.clip(np.round(x[:, 5] / v), 0, 63).astype(int)   # the p bits on the analog nets (pv = sum v(p_k) 2^k)
    pr(f"simulated {t[-1] * 1e9:.1f} ns" + (f", wall {wall:.0f} s ({wall / max(1, len(keys)):.0f} s per corner run)"
                                            if not A.analyse_only else ""))
    r1, r6, rq = cross(t, mo1, v), cross(t, mo6, v), cross(t, q6, v)
    # what the RTL registered at each mod6 rise: reset (rst_n low when the edge arrives) -> p = nint - 64, else a model step
    m = Mash111(W)
    pexp, isrst, nstep = [], [], 0
    for e in r6:
        if np.interp(e, t, rst) < v / 2:
            pexp.append(m.reset(A.nint)); isrst.append(True)
        else:
            pexp.append(m.step(A.nint, A.frac)); isrst.append(False); nstep += 1
    pexp = np.array(pexp)
    # clock-to-p: first change of the decoded p (a bit through mid-supply) after each mod6 rise (edges where p changes)
    pe = t[1:][P[1:] != P[:-1]]
    dl = [pe[pe > e][0] - e for e in r6 if np.any(pe > e) and pe[pe > e][0] - e < 5e-9]
    if dl:
        pr(f"mod6 rise -> p net mid-supply: median {np.median(dl) * 1e9:.2f} ns over {len(dl)} edges "
           f"(adc 0.1 + d_cosim {A.tcq} + dac ramp 0.05 ns)")
    if A.digital_only:   # p on the nets just before each next mod6 rise vs the model
        got = [int(P[np.searchsorted(t, e2) - 2]) for e2 in r6[1:]]
        ok = bool(np.all(np.array(got) == pexp[:len(got)]))
        pr("p after each mod6 edge, RTL : " + " ".join(map(str, got)))
        pr("                      model : " + " ".join(map(str, pexp[:len(got)])))
        pr("reset edges: " + " ".join("R" if s else "." for s in isrst[:len(got)]))
        pr(f"RESULT {'PASS' if ok else 'FAIL'} (digital only)")
        print("\n".join(out))
        continue
    # division j = mod1 rise j -> j+1; the p in force = the last mod6 rise before mod1 rise j
    rows, bad, Ns, lagm = [], 0, [], {}
    divlen = np.round(np.diff(r1) / T).astype(int)
    kk = np.searchsorted(r6, r1[:-1]) - 1          # index of the last mod6 rise before each division start
    for L in (-2, -1, 0, 1, 2):                    # alignment scan: which offset of the RTL sequence fits
        idx = [(j, k + L) for j, k in enumerate(kk) if k >= 0 and 0 <= k + L < len(pexp) and not isrst[k]]
        lagm[L] = (sum(divlen[j] == pexp[i] + 64 for j, i in idx), len(idx))
    for j, k in enumerate(kk):
        if k < 0:
            continue
        want = int(pexp[k]) + 64
        pnet = int(P[np.searchsorted(t, r1[j])]) + 64   # p on the nets at the division's start
        okj = divlen[j] == want and pnet == want
        if not isrst[k]:
            bad += not okj
            Ns.append(int(divlen[j]))
        lead = (r1[j] - r6[k]) * 1e9
        rows.append(f"{j:4d} {r1[j] * 1e9:9.2f} {k:4d} {'reset' if isrst[k] else 'step ' + str(sum(1 for s in isrst[:k + 1] if not s)):>8}"
                    f" {lead:7.2f} {want:5d} {pnet:5d} {divlen[j]:5d}  {'ok' if okj else 'MISMATCH'}")
    pr("\ndiv = division index (mod1 rise j to j+1); k = the mod6 rise whose p it uses (the last one before mod1 rise j);")
    pr("lead = mod1 rise j - mod6 rise k; want = 64 + p registered at k (model); p net = 64 + p on the nets at mod1 rise j;")
    pr("meas = division length in ring cycles.")
    pr(f"{'div':>4} {'mod1 ns':>9} {'k':>4} {'edge':>8} {'lead':>7} {'want':>5} {'p net':>5} {'meas':>5}")
    out += rows
    qper = np.round(np.diff(rq) / T).astype(int)
    pr("\nq6 periods (ring cycles): " + " ".join(map(str, qper)))
    pr("mod1 divisions           : " + " ".join(map(str, divlen)))
    qa = rq[rq > r1[0]]
    if len(qa):
        off = np.median([q - r1[r1 < q][-1] for q in qa]) * 1e9
        sh = [d for d in range(-2, 3) if len(qper) > d >= 0 and np.array_equal(qper[d:d + len(divlen)], divlen[:len(qper) - d])]
        pr(f"q6 rises {off:.2f} ns after the mod1 rise before it (median); q6 period i+{sh[0] if sh else '?'} = division i"
           f" ({'the same sequence' if sh else 'NOT the same sequence'}): q6 period = division, shifted by its rise offset")
    pr("alignment scan (division j vs the RTL value at mod6 edge k+L, post-reset): " +
       ", ".join(f"L={L:+d}: {a}/{nn}" for L, (a, nn) in lagm.items()))
    if Ns:
        Ns = np.array(Ns)
        avg = np.cumsum(Ns) / np.arange(1, len(Ns) + 1)
        tgt = A.nint + A.frac / 2 ** W
        pr(f"post-reset divisions compared: {len(Ns)}; N min {Ns.min()}, max {Ns.max()}; average {Ns.mean():.4f} "
           f"(target {tgt:.4f}, 1735.68 / 25 = 69.4272); running error {np.sum(Ns) - len(Ns) * tgt:+.3f} cycles")
        pr("running average: " + " ".join(f"{a:.3f}" for a in avg))
    ok = len(Ns) >= max(1, A.divs - 2) and bad == 0
    pr(f"\nRESULT {'PASS' if ok else 'FAIL'}: {len(Ns) - bad}/{len(Ns)} post-reset divisions match the model one for one")
    print("\n".join(out))
    if A.out:
        p = A.out.replace("{corner}", c)
        open(os.path.join(REPO, p) if not os.path.isabs(p) else p, "w").write("\n".join(out) + "\n")
