#!/usr/bin/env python3
"""Standard-cell PFD driving the charge pump (testbench by Claude, 2026-12-21; driver sizes are Matt's to set).

--pfd latch (Matt's custom PFD, sketch 2026-12-22): per side an edge-to-pulse (clk NAND clk through --pinv
sg13g2_inv_1, odd: an active-low set pulse on the rising edge only) into a NAND SR latch (S bar into the Q gate,
R bar into the Q bar gate), one sg13g2_inv_1 on each latch output (the top one, NOT Q bar, is the true Q that feeds
the AND and the drivers; the other output gets a dummy and2 input so both latch nodes see the same load). Reset:
the AND of both true Qs; R bar = NAND(rst, rst through --rinv sg13g2_inv_1, even), so R bar falls after the chain
and releases one NAND delay after rst falls. Shared by both latches. --pfd dff (default) is the standard-cell
baseline below.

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
                                            [--pfd latch [--pinv 3] [--rinv 0]] [--drv nov]
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cplib import build_dir, run, LIBS, cpnet, bufnet, nm, pm, RESULTS, pexnet, float_ties   # noqa: E402
sys.path.insert(0, os.path.join(HERE, "..", "bias"))
from biaslib import pvt, pvt_name   # noqa: E402

STD = "/foss/pdks/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice"
# Driver sizes (um, L = 0.13 um). Defaults are an UNSKEWED starting point (PMOS about 1.5 x NMOS, as sg13g2_inv_1),
# so the first run shows the gap; Matt sets the skew.
# up side: last inverters drive the PMOS switch gates (up -> MPUD, upb -> MPU): want them to cross LOW
# dn side: last inverters drive the NMOS switch gates (dn -> MNU, dnb -> MNUD): want them to cross HIGH
D = dict(wn_up=2.0, wp_up=3.0, wn_dn=2.0, wp_dn=3.0, tgn=0.74, tgp=1.12)
# --drv nov (Matt, 2026-12-22): per switch gate, a non-overlap gate (AND in front of the PMOS switch gates: delays
# their rising = turn-off edge; OR in front of the NMOS ones: delays their falling = turn-off edge), the signal and
# its copy through ndel sg13g2_inv_1, then a 2-stage taper: stage 1 (n1 / p1) and the last stage (ln / lp, the
# 20 ps edge into about 50 fF at tt: NMOS 7, PMOS 15; unskewed to start). Make before break, whatever the corner.
NOV = dict(n1=2.0, p1=4.0, lnu=7.0, lpu=15.0, lnd=7.0, lpd=15.0, ndel=2)
T, V = 40e-9, 1.2

ap = argparse.ArgumentParser()
ap.add_argument("--corners", default="tt", help="biaslib.pvt list; a bare name runs at 1.2 V, 27 C")
ap.add_argument("--vctrl", default="0.36,0.6,0.84")
ap.add_argument("--dts", default="0,50,-50", help="divider edge later than reference by this many ps")
ap.add_argument("--sizes", default="{}", help="JSON overrides of D")
ap.add_argument("--ndly", type=int, default=0, help="sg13g2_dlygate4sd1_1 cells in the reset path")
ap.add_argument("--pfd", default="dff", choices=["dff", "latch"])
ap.add_argument("--drv", default="simple", choices=["simple", "nov"], help="nov: non-overlap gate + 2-stage taper")
ap.add_argument("--pinv", type=int, default=3, help="latch PFD: inverters in the set-pulse generator (odd)")
ap.add_argument("--rinv", type=int, default=0, help="latch PFD: inverters in the reset delay (even; 0 since Matt's decision of 2026-12-30: R bar = NAND(rst, rst))")
ap.add_argument("--tag", default="")
ap.add_argument("--analyse-only", action="store_true")
ap.add_argument("--relax", action="store_true", help="chgtol 1e-16 and rshunt 1e14 (the extraction's ss runs stop "
                "with 'timestep too small' at the default 1e-17)")
ap.add_argument("--pex", default="", choices=["", "sep", "comb"],
                help="extracted layout (needs --pfd latch --drv nov --pinv 5 --rinv 0, the laid-out PFD): sep = "
                     "layout/pex/pfd.spice + layout/pex/charge_pump.spice; comb = layout/pex/pfd_cp.spice")
A = ap.parse_args()
if A.pex:
    assert A.pfd == "latch" and A.drv == "nov" and A.pinv == 5 and A.rinv == 0, "the layout is latch / nov / 5 / 0"
PEXDIR = os.path.join(HERE, "..", "..", "layout", "pex")
DS = dict(D, **(NOV if A.drv == "nov" else {}), **json.loads(A.sizes))
TAG = (f"_{A.tag}" if A.tag else "") + (f"_pex{A.pex}" if A.pex else "")
b = build_dir("cp_pfd" + TAG)
SIG = ["ref", "div", "qu", "qd", "up", "upb", "dn", "dnb", "x", "y", "rstb"]
if A.pfd == "latch":
    assert A.pinv % 2 == 1 and A.rinv % 2 == 0
    SIG += ["sbu", "sbd"]
# extracted runs: internal nodes live inside the extracted subckts
XP = {"": {}, "sep": dict(x="xcp.x", y="xcp.y"),
      "comb": dict(x="xpc.x", y="xpc.y", up="xpc.up", upb="xpc.upb", dn="xpc.dn", dnb="xpc.dnb")}[A.pex]
for n in ("qu", "qd", "rstb", "sbu", "sbd"):
    if A.pex:
        XP[n] = ("xpfd." if A.pex == "sep" else "xpc.") + n
NODE = lambda n: XP.get(n, n)


def pex_dut():
    """The extracted PFD + charge pump and what the layout leaves outside (bias B as the schematic bench, the trim bits, Cc_r)."""
    if A.pex == "sep":
        s = open(os.path.join(PEXDIR, "pfd.spice")).read()
        s += "Xpfd ref div up upb dn dnb vdd 0 pfd\n.ic v(xpfd.lqu)=0 v(xpfd.lqbu)=1.2 v(xpfd.lqd)=0 v(xpfd.lqbd)=1.2\n"
        return s + pexnet()
    s = ".lib cornerRES.lib res_typ\n" + float_ties(open(os.path.join(PEXDIR, "pfd_cp.spice")).read())
    s += "Xpc ref div vctrl vdd vapwr 0 icp_ref hv_ref icp_trim0 icp_trim1 cz_r pb pfd_cp\n"   # relayout 2026-12-30: real bias
    s += ".ic v(xpc.lqu)=0 v(xpc.lqbu)=1.2 v(xpc.lqd)=0 v(xpc.lqbd)=1.2\n"
    tail = pexnet().split("Xcp ", 1)[1].split("\n", 1)[1]          # bias B (bench copy), the trim (code 2) and Cc_r
    return s + tail


def chain(inp, pre, n):
    """n sg13g2_inv_1 in series from inp; returns (netlist, output node)."""
    s, node = "", inp
    for k in range(n):
        s += f"X{pre}{k} {pre}{k} {node} vdd 0 sg13g2_inv_1\n"
        node = f"{pre}{k}"
    return s, node


def latch_side(clk, pre, q):
    """Edge-to-pulse + NAND SR latch + output inverters. q: true Q (to the AND and the drivers)."""
    s, dl = chain(clk, f"p{pre}", A.pinv)
    s += f"Xps{pre} sb{pre} {clk} {dl} vdd 0 sg13g2_nand2_1\n"
    s += f"Xlt{pre} lqb{pre} rstb lq{pre} vdd 0 sg13g2_nand2_1\n"       # R bar -> Q bar gate
    s += f"Xlb{pre} lq{pre} sb{pre} lqb{pre} vdd 0 sg13g2_nand2_1\n"    # S bar -> Q gate
    s += f"Xoq{pre} {q} lqb{pre} vdd 0 sg13g2_inv_1\n"                  # NOT Q bar = true Q
    s += f"Xoqb{pre} {q}b lq{pre} vdd 0 sg13g2_inv_1\n"                 # Q bar, unused
    s += f"Xdum{pre} dum{pre} {q}b vdd vdd 0 sg13g2_and2_1\n"           # dummy AND load: match the true Q's
    return s


def pfd_core():
    if A.pfd == "dff":
        chain_, node = "", "rst"
        for k in range(A.ndly):
            chain_ += f"Xdly{k} rd{k} {node} vdd 0 sg13g2_dlygate4sd1_1\n"
            node = f"rd{k}"
        return ("Xffu qu qun ref vdd rstb vdd 0 sg13g2_dfrbp_1\nXffd qd qdn div vdd rstb vdd 0 sg13g2_dfrbp_1\n"
                f"Xand rst qu qd vdd 0 sg13g2_and2_1\n{chain_}Xrst rstb {node} vdd 0 sg13g2_inv_1\n"
                ".ic v(qu)=0 v(qd)=0\n")
    r, rd = chain("rst", "rdl", A.rinv)
    return (latch_side("ref", "u", "qu") + latch_side("div", "d", "qd") +
            f"Xand rst qu qd vdd 0 sg13g2_and2_1\n{r}Xrn rstb rst {rd} vdd 0 sg13g2_nand2_1\n"
            ".ic v(lqu)=0 v(lqbu)=1.2 v(lqd)=0 v(lqbd)=1.2\n")


def drivers_simple(q, pre, a, bb):
    """Q -> (inverter, transmission gate) -> last inverters. a: output from the inverted branch (= Q), bb: from the
    TG branch (= Q bar)."""
    s = f"Xi{pre} {pre}_inv {q} vdd 0 sg13g2_inv_1\n"
    s += nm(f"TGn{pre}", f"{pre}_tg", "vdd", q, DS["tgn"], 0.13) + pm(f"TGp{pre}", f"{pre}_tg", "0", q, DS["tgp"], 0.13)
    wn, wp = (DS["wn_up"], DS["wp_up"]) if pre == "u" else (DS["wn_dn"], DS["wp_dn"])
    for out, inp in ((a, f"{pre}_inv"), (bb, f"{pre}_tg")):
        s += nm(f"L{out}n", out, inp, "0", wn, 0.13) + pm(f"L{out}p", out, inp, "vdd", wp, 0.13)
    return s


def drivers_nov(q, pre, a, bb):
    """Q -> (inverter, transmission gate) -> non-overlap gate -> 2-stage taper -> switch gate. a = Q (from the TG
    branch), bb = Q bar (from the inverter branch): an even number of inversions after each branch."""
    s = f"Xi{pre} {pre}_inv {q} vdd 0 sg13g2_inv_1\n"
    s += nm(f"TGn{pre}", f"{pre}_tg", "vdd", q, DS["tgn"], 0.13) + pm(f"TGp{pre}", f"{pre}_tg", "0", q, DS["tgp"], 0.13)
    cell = "sg13g2_and2_1" if pre == "u" else "sg13g2_or2_1"      # PMOS switches: AND; NMOS switches: OR
    ln, lp = (DS["lnu"], DS["lpu"]) if pre == "u" else (DS["lnd"], DS["lpd"])
    for out, inp in ((a, f"{pre}_tg"), (bb, f"{pre}_inv")):
        node = inp
        for k in range(int(DS["ndel"])):
            s += f"Xdl{out}{k} {out}_d{k} {node} vdd 0 sg13g2_inv_1\n"
            node = f"{out}_d{k}"
        s += f"Xg{out} {out}_g {inp} {node} vdd 0 {cell}\n"
        s += nm(f"T1{out}n", f"{out}_t1", f"{out}_g", "0", DS["n1"], 0.13)
        s += pm(f"T1{out}p", f"{out}_t1", f"{out}_g", "vdd", DS["p1"], 0.13)
        s += nm(f"L{out}n", out, f"{out}_t1", "0", ln, 0.13) + pm(f"L{out}p", out, f"{out}_t1", "vdd", lp, 0.13)
    return s


drivers = drivers_nov if A.drv == "nov" else drivers_simple


def deck(c, V, tc, vc, dt):
    pul = lambda d: f"PULSE(0 {V} {1e-9 + d} 50p 50p {T / 2 - 50e-12} {T})"
    return f"""* {A.pfd} PFD + charge pump
{LIBS.format(c=c)}.include {STD}
.temp {tc}
Vdd vdd 0 {V}
Vap vapwr 0 {3.3 * V / 1.2:.4f}
Vc vctrl 0 {vc}
Vr refi 0 {pul(0)}
Vd divi 0 {pul(dt)}
Xr1 refn refi vdd 0 sg13g2_inv_1
Xr2 ref refn vdd 0 sg13g2_inv_1
Xd1 divn divi vdd 0 sg13g2_inv_1
Xd2 div divn vdd 0 sg13g2_inv_1
{pex_dut() if A.pex else pfd_core() + drivers("qu", "u", "up", "upb") + drivers("qd", "d", "dn", "dnb") + bufnet() + cpnet(replica="real")}.nodeset v(pb)={V - 0.5}
.options method=gear reltol=1e-4 abstol=1e-13 {'chgtol=1e-16 rshunt=1e14' if A.relax else 'chgtol=1e-17'}
.save {" ".join(f"v({NODE(n)})" for n in SIG)} vc#branch
.control
tran 1p {3 * T + 2e-9} 0 2p
wrdata wave {" ".join(f"v({NODE(n)})" for n in SIG)} i(Vc)
.endc
.end
"""


def analyse(path, V=V):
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
    # switch timing: MPU (gate upb) and MNU (gate dn) carry the current; on = upb falls / dn rises, off = upb
    # rises / dn falls (first crossing of V/2 each way in the cycle, linear interpolation)
    def xing(v, rising):
        s = (v > V / 2).astype(int)
        idx = np.where(np.diff(s) == (1 if rising else -1))[0]
        if not len(idx):
            return float("nan")
        i = idx[0]
        return float(tt_[i] + (V / 2 - v[i]) * (tt_[i + 1] - tt_[i]) / (v[i + 1] - v[i]))
    out["skew_on"] = xing(ww["upb"], False) - xing(ww["dn"], True)
    out["skew_off"] = xing(ww["upb"], True) - xing(ww["dn"], False)
    lo = lambda v: np.trapezoid((v < V / 2).astype(float), tt_)
    out["t_rstb"] = lo(ww["rstb"])                       # how long R bar is low (asserted)
    if "sbu" in ww:
        out["t_sbu"], out["t_sbd"] = lo(ww["sbu"]), lo(ww["sbd"])
        # set and reset asserted together: the set pulse must end before R bar arrives
        out["t_fight"] = float(max(np.trapezoid(((ww[k] < V / 2) & (ww["rstb"] < V / 2)).astype(float), tt_)
                                   for k in ("sbu", "sbd")))
    return out


keys, decks = [], []
for c, vv, tc in pvt(A.corners, 1.2, 27):
    for vc in [float(x) for x in A.vctrl.split(",")]:
        for dt in [float(x) * 1e-12 for x in A.dts.split(",")]:
            pre = c if (vv, tc) == (1.2, 27) else pvt_name(c, vv, tc)
            n = f"{pre}_{vc:.2f}_{dt*1e12:+.0f}"
            keys.append((c, vv, tc, vc, dt, n))
            decks.append((n, deck(c, vv, tc, vc, dt).replace("wrdata wave", f"wrdata {n}.txt")))
if not A.analyse_only:
    run(b, decks)
R = {}
for c, vv, tc, vc, dt, n in keys:
    try:
        R[n] = analyse(os.path.join(b, n + ".txt"), vv)
    except Exception as e:                              # noqa: BLE001
        print("FAILED", n, e)

desc = (f"{A.ndly} delay cells in the reset path" if A.pfd == "dff" else
        f"latch PFD, {A.pinv} inverters in the set pulse, {A.rinv} in the reset delay")
print(f"{A.pfd} PFD + charge pump: {A.drv} drivers {DS}, {desc}; VAPWR = 3.3 V x VDD / 1.2 V")
print("t_up / t_dn: how long each flop's Q is high (dt = 0: the reset time). cross: voltage where each pair of switch")
print("gates cross, on the 1st and 2nd edge of the pulse. x / y jump: how far the source drains move (a gap's symptom)")
print("skew on / off: MPU's gate (upb) edge minus MNU's gate (dn) edge, at V/2, turning on / off (+: UP later)\n")
print(f"{'corner':>6} {'VDD':>5} {'T':>3} {'Vctrl':>5} {'dt ps':>6} {'Q fC':>8} {'t_up ps':>8} {'t_dn ps':>8} {'cross up/upb V':>15} "
      f"{'cross dn/dnb V':>15} {'x jump mV':>9} {'y jump mV':>9}"
      + (f" {'Rb lo ps':>7} {'set u/d ps':>11} {'fight':>6}" if A.pfd == "latch" else "")
      + f" {'skew on/off ps':>14}")
for c, vv, tc, vc, dt, n in keys:
    if n not in R:
        continue
    r = R[n]
    f2 = lambda v: "/".join(f"{x:.2f}" for x in v)
    print(f"{c:>6} {vv:5.2f} {tc:3.0f} {vc:5.2f} {dt*1e12:6.0f} {r['q']*1e15:8.2f} {r['t_up']*1e12:8.0f} {r['t_dn']*1e12:8.0f} "
          f"{f2(r['cross_up']):>15} {f2(r['cross_dn']):>15} {r['x_jump']*1e3:9.0f} {r['y_jump']*1e3:9.0f}", end="")
    if "t_sbu" in r:
        print(f" {r['t_rstb']*1e12:8.0f} {r['t_sbu']*1e12:5.0f}/{r['t_sbd']*1e12:<5.0f} {r['t_fight']*1e12:6.1f}", end="")
    print(f" {r['skew_on']*1e12:6.1f}/{r['skew_off']*1e12:<6.1f}")
json.dump(dict(sizes=DS, drv=A.drv, pfd=A.pfd, ndly=A.ndly, pinv=A.pinv, rinv=A.rinv, runs=R), open(os.path.join(RESULTS, f"cp_pfd{TAG}.json"), "w"), indent=1)

# bounding corners: which condition sets each limit (static charge at dt = 0, reset time, crossings)
z = [(n, k) for k in keys for n in [k[-1]] if n in R and k[4] == 0]
if z:
    print("\nBounding conditions at dt = 0 (corner, VDD, T, Vctrl)")
    pick = lambda f, key: f(z, key=lambda nk: key(R[nk[0]]))
    for lab, f, key, unit, sc in (("most negative Q", min, lambda r: r["q"], "fC", 1e15),
                                  ("most positive Q", max, lambda r: r["q"], "fC", 1e15),
                                  ("longest UP pulse", max, lambda r: r["t_up"], "ps", 1e12),
                                  ("shortest UP pulse", min, lambda r: r["t_up"], "ps", 1e12),
                                  ("highest up/upb crossing", max, lambda r: max(r["cross_up"] or [0]), "V", 1),
                                  ("lowest dn/dnb crossing", min, lambda r: min(r["cross_dn"] or [9]), "V", 1)):
        n, k = pick(f, key)
        print(f"  {lab:>24}: {key(R[n])*sc:8.2f} {unit} at {k[0]} {k[1]:.2f} V {k[2]:.0f} C, Vctrl {k[3]:.2f}")
