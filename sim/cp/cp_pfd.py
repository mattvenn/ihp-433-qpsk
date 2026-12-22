#!/usr/bin/env python3
"""Standard-cell PFD driving the charge pump (testbench by Claude, 2026-12-21; driver sizes are Matt's to set).

Tri-state PFD from the PDK's standard cells: two sg13g2_dfrbp_1 (D high, async reset), sg13g2_and2_1, an optional
chain of NDLY sg13g2_dlygate4sd1_1, then sg13g2_inv_1 to RESET_B. Drive (Matt's plan, STATUS item 2a): from Q only,
the complement through sg13g2_inv_1 and the true signal through a transmission gate of matched delay, then one last
inverter per switch gate, sized by D below (skew it so the switches make before they break). Load: the charge pump
(cplib.cpnet, real replica, real dummy buffer), Vctrl held by an ideal source. Clocks: 50 ps ideal edges through two
sg13g2_inv_1.

Per run, over the 3rd reference cycle: Q = net charge into Vctrl; t_up / t_dn = how long Q of each flop is high
(with dt = 0, that is the reset time); the voltage where each pair of switch gates cross on each edge; and how far
nodes x (PMOS source drains) and y (NMOS) jump away from their settled value, the symptom of a gap.

    tools/osic-mac python3 sim/cp/cp_pfd.py [--corners tt,ss,ff] [--vctrl 0.36,0.6,0.84] [--dts 0,50,-50]
                                            [--sizes '{"wn_up": 4}'] [--ndly 0] [--tag name] [--analyse-only]
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cplib import build_dir, run, LIBS, cpnet, bufnet, nm, pm, RESULTS   # noqa: E402

STD = "/foss/pdks/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice"
# Driver sizes (um, L = 0.13 um). Defaults are an UNSKEWED starting point (PMOS about 1.5 x NMOS, as sg13g2_inv_1),
# so the first run shows the gap; Matt sets the skew.
# up side: last inverters drive the PMOS switch gates (up -> MPUD, upb -> MPU): want them to cross LOW
# dn side: last inverters drive the NMOS switch gates (dn -> MNU, dnb -> MNUD): want them to cross HIGH
D = dict(wn_up=2.0, wp_up=3.0, wn_dn=2.0, wp_dn=3.0, tgn=0.74, tgp=1.12)
T, V = 40e-9, 1.2

ap = argparse.ArgumentParser()
ap.add_argument("--corners", default="tt")
ap.add_argument("--vctrl", default="0.36,0.6,0.84")
ap.add_argument("--dts", default="0,50,-50", help="divider edge later than reference by this many ps")
ap.add_argument("--sizes", default="{}", help="JSON overrides of D")
ap.add_argument("--ndly", type=int, default=0, help="sg13g2_dlygate4sd1_1 cells in the reset path")
ap.add_argument("--tag", default="")
ap.add_argument("--analyse-only", action="store_true")
A = ap.parse_args()
DS = dict(D, **json.loads(A.sizes))
TAG = f"_{A.tag}" if A.tag else ""
b = build_dir("cp_pfd" + TAG)
SIG = ["ref", "div", "qu", "qd", "up", "upb", "dn", "dnb", "x", "y", "rstb"]


def drivers(q, pre, a, bb):
    """Q -> (inverter, transmission gate) -> last inverters. a: output from the inverted branch (= Q), bb: from the
    TG branch (= Q bar)."""
    s = f"Xi{pre} {pre}_inv {q} vdd 0 sg13g2_inv_1\n"
    s += nm(f"TGn{pre}", f"{pre}_tg", "vdd", q, DS["tgn"], 0.13) + pm(f"TGp{pre}", f"{pre}_tg", "0", q, DS["tgp"], 0.13)
    wn, wp = (DS["wn_up"], DS["wp_up"]) if pre == "u" else (DS["wn_dn"], DS["wp_dn"])
    for out, inp in ((a, f"{pre}_inv"), (bb, f"{pre}_tg")):
        s += nm(f"L{out}n", out, inp, "0", wn, 0.13) + pm(f"L{out}p", out, inp, "vdd", wp, 0.13)
    return s


def deck(c, vc, dt):
    pul = lambda d: f"PULSE(0 {V} {1e-9 + d} 50p 50p {T / 2 - 50e-12} {T})"
    chain, node = "", "rst"
    for k in range(A.ndly):
        chain += f"Xdly{k} rd{k} {node} vdd 0 sg13g2_dlygate4sd1_1\n"
        node = f"rd{k}"
    return f"""* standard-cell PFD + charge pump
{LIBS.format(c=c)}.include {STD}
.temp 27
Vdd vdd 0 {V}
Vap vapwr 0 3.3
Vc vctrl 0 {vc}
Vr refi 0 {pul(0)}
Vd divi 0 {pul(dt)}
Xr1 refn refi vdd 0 sg13g2_inv_1
Xr2 ref refn vdd 0 sg13g2_inv_1
Xd1 divn divi vdd 0 sg13g2_inv_1
Xd2 div divn vdd 0 sg13g2_inv_1
Xffu qu qun ref vdd rstb vdd 0 sg13g2_dfrbp_1
Xffd qd qdn div vdd rstb vdd 0 sg13g2_dfrbp_1
Xand rst qu qd vdd 0 sg13g2_and2_1
{chain}Xrst rstb {node} vdd 0 sg13g2_inv_1
{drivers("qu", "u", "up", "upb")}{drivers("qd", "d", "dn", "dnb")}{bufnet()}{cpnet(replica="real")}.nodeset v(pb)={V - 0.5}
.ic v(qu)=0 v(qd)=0
.options method=gear reltol=1e-4 abstol=1e-13 chgtol=1e-17
.control
tran 1p {3 * T + 2e-9} 0 2p
wrdata wave {" ".join(f"v({n})" for n in SIG)} i(Vc)
.endc
.end
"""


def analyse(path):
    d = np.loadtxt(path)
    t = d[:, 0]
    w = {n: d[:, 2 * k + 1] for k, n in enumerate(SIG + ["ic"])}
    m = (t > 2 * T + 0.5e-9) & (t < 3 * T + 0.5e-9)
    tt_, ww = t[m], {k: v[m] for k, v in w.items()}
    q = np.trapezoid(ww["ic"], tt_)                       # same sign convention as cp_deadzone.py (meas integ i(Vc))
    hi = lambda v: np.trapezoid((v > V / 2).astype(float), tt_)
    out = dict(q=q, t_up=hi(ww["qu"]), t_dn=hi(ww["qd"]))
    for a, bb in (("up", "upb"), ("dn", "dnb")):
        s = np.sign(ww[a] - ww[bb])
        idx = np.where(np.diff(s) != 0)[0]
        out[f"cross_{a}"] = [float((ww[a][i] + ww[a][i + 1]) / 2) for i in idx][:2]
    # how far x and y jump away from where they sit between pulses (settled value: median over the cycle)
    out["x_jump"] = float(ww["x"].max() - np.median(ww["x"]))
    out["y_jump"] = float(np.median(ww["y"]) - ww["y"].min())
    return out


keys, decks = [], []
for c in A.corners.split(","):
    for vc in [float(x) for x in A.vctrl.split(",")]:
        for dt in [float(x) * 1e-12 for x in A.dts.split(",")]:
            n = f"{c}_{vc:.2f}_{dt*1e12:+.0f}"
            keys.append((c, vc, dt, n))
            decks.append((n, deck(c, vc, dt).replace("wrdata wave", f"wrdata {n}.txt")))
if not A.analyse_only:
    run(b, decks)
R = {}
for c, vc, dt, n in keys:
    try:
        R[n] = analyse(os.path.join(b, n + ".txt"))
    except Exception as e:                              # noqa: BLE001
        print("FAILED", n, e)

print(f"Standard-cell PFD + charge pump: drivers {DS}, {A.ndly} delay cells in the reset path, 27 C, VDD 1.2 V")
print("t_up / t_dn: how long each flop's Q is high (dt = 0: the reset time). cross: voltage where each pair of switch")
print("gates cross, on the 1st and 2nd edge of the pulse. x / y jump: how far the source drains move (a gap's symptom)\n")
print(f"{'corner':>6} {'Vctrl':>5} {'dt ps':>6} {'Q fC':>8} {'t_up ps':>8} {'t_dn ps':>8} {'cross up/upb V':>15} "
      f"{'cross dn/dnb V':>15} {'x jump mV':>9} {'y jump mV':>9}")
for c, vc, dt, n in keys:
    if n not in R:
        continue
    r = R[n]
    f2 = lambda v: "/".join(f"{x:.2f}" for x in v)
    print(f"{c:>6} {vc:5.2f} {dt*1e12:6.0f} {r['q']*1e15:8.2f} {r['t_up']*1e12:8.0f} {r['t_dn']*1e12:8.0f} "
          f"{f2(r['cross_up']):>15} {f2(r['cross_dn']):>15} {r['x_jump']*1e3:9.0f} {r['y_jump']*1e3:9.0f}")
json.dump(dict(sizes=DS, ndly=A.ndly, runs=R), open(os.path.join(RESULTS, f"cp_pfd{TAG}.json"), "w"), indent=1)
