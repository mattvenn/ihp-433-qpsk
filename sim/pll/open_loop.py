#!/usr/bin/env python3
"""Open-loop check of the full PLL netlist (Claude, 2026-12-26): the same blocks as lock_tt.py (xschem netlist, real ring
loads: clock tap, divider, ÷4) but Vctrl held by a source and the divider's p bits fixed (N = 69). Ring frequency at
coarse codes CODES with Vctrl 0.64 V, and at Vctrl 0.54 / 0.74 V at --kcode (the fine leg's direction and gain).
Resistors typical. Two passes per point (2026-12-27): 10 ns from the tt estimate of vg to measure vg, then 20 ns with vg,
vbf and vbbf started at their running values (sim/pll/dacstart.py; without it the first runs read about 35 uA, about 4
codes, too fast). The vbbf drift over the second pass is printed as a guard.

    MAXPAR=2 tools/osic-mac python3 sim/pll/open_loop.py --codes 8,12,16,20,24 --kcode 16 [--corner ss --vdd 1.16 --temp 40] > sim/pll/results/open_loop.txt
"""
import argparse, os, re, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "sim", "bias"))
from biaslib import build_dir, run  # noqa: E402
sys.path.insert(0, HERE)
from dacstart import GUARD_MV, dac_start, vg_guess  # noqa: E402
ap = argparse.ArgumentParser(); ap.add_argument("--codes", default="0,4,8,12,16"); ap.add_argument("--kcode", type=int, default=8)
ap.add_argument("--corner", default="tt"); ap.add_argument("--vdd", type=float, default=1.2); ap.add_argument("--temp", type=float, default=27)
A = ap.parse_args()
b = build_dir(f"pll_open_loop_{A.corner}")
STD = "/foss/pdks/ihp-sg13g2/libs.ref/sg13g2_stdcell/spice/sg13g2_stdcell.spice"
top = open(os.path.join(REPO, "build", "xschem", "pll_top.spice")).read()
subs = "\n".join(m.group(0) for m in re.finditer(r"^\.subckt (?!pll_top\b).*?^\.ends", top, re.M | re.S))
subs = subs.replace("R1 vctrl vc1 64k", "XR1 vctrl vc1 vss rppd w=0.5e-6 l=123e-6")
P = 5   # N = 64 + 5
HEAD = f""".lib cornerMOSlv.lib mos_{A.corner}
.lib cornerMOShv.lib mos_{A.corner}
.lib cornerRES.lib res_typ
.include {STD}
.temp {A.temp}"""


def deck(code, vc, name, vg0, vbf0, vbbf0, tstop):
    bn = lambda j: "vdd" if (code >> j) & 1 else "0"   # noqa: E731
    bb = lambda j: "0" if (code >> j) & 1 else "vdd"   # noqa: E731
    pb = " ".join("vdd" if (P >> j) & 1 else "0" for j in range(6))
    return f"""* open loop code {code} vctrl {vc}
{HEAD}
{subs}
Vdd vdd 0 {A.vdd}
Vc vctrl 0 {vc}
xfine vctrl vg vdd 0 fine_leg
xbias vdd 0 vb vbb icp_ref hv_ref bias_ref_b
xdac vb vbb {' '.join(bn(j) for j in range(6))} {' '.join(bb(j) for j in range(6))} vg 0 coarse_dac
xvco vg ck ck4 vdd 0 ring_vco
xdiv ck {pb} mo1 mo6 q6 vdd 0 divider
Cq6 q6 0 20f
xb1 mo1b mo1 vdd 0 sg13g2_inv_1
xquad ck4 ti tq tib tqb vdd 0 quad_div4
.ic v(vg)={vg0:.4f} v(xdac.vbf)={vbf0:.6f} v(xdac.vbbf)={vbbf0:.6f}
+ v(xvco.n1)=0 v(xvco.n2)={A.vdd} v(xvco.n3)=0 v(xvco.n4)={A.vdd} v(xvco.n5)=0 v(xdiv.q1)=0 v(xdiv.x1.hold)=0 v(xdiv.q2)=0 v(xdiv.x2.hold)=0
.control
save v(ck) v(vg) v(xdac.vbbf)
tran 2p {tstop:.4g} 0 2p
set wr_singlescale
wrdata {name}.txt v(ck) v(vg) v(xdac.vbbf)
.endc
.end
"""


jobs = [(c, 0.64) for c in map(int, A.codes.split(","))] + [(A.kcode, 0.54), (A.kcode, 0.74)]
name = lambda c, vc, k: f"c{c}_v{int(round(vc*100))}_{k}"  # noqa: E731


def start(c, vc, vg0, k):
    return dac_start(run, b, subs, HEAD, A.vdd, c, vc, vg0, name=f"ds_{name(c, vc, k)}")


def runpass(k, vgs, tstop):
    d = []
    for (c, vc), vg0 in zip(jobs, vgs):
        vbf0, vbbf0 = start(c, vc, vg0, k)
        d.append((name(c, vc, k), deck(c, vc, name(c, vc, k), vg0, vbf0, vbbf0, tstop), vbbf0))
    logs = run(b, [(n, t) for n, t, _ in d])
    out = []
    for n, _, vbbf0 in d:
        x = np.loadtxt(os.path.join(b, n + ".txt")); t, ck, vg, vbbf = x[:, 0], x[:, 1], x[:, 2], x[:, 3]
        s_ = ck > A.vdd / 2; r = t[1:][s_[1:] & ~s_[:-1]]; r = r[r > tstop * 0.4]
        low = logs[n].lower(); flag = " SINGULAR" if "singular" in low else ""
        out.append((1 / np.median(np.diff(r)) / 1e6, np.mean(vg[t > tstop * 0.4]), (vbbf[-1] - vbbf0) * 1e3, flag))
    return out


p1 = runpass("p1", [vg_guess(c) for c, _ in jobs], 10e-9)
p2 = runpass("p2", [o[1] for o in p1], 20e-9)
print(__doc__.split("\n\n")[0] + f"\nThis run: {A.corner} {A.vdd} V {A.temp:g} C\n")
for (c, vc), (f, vg, dv, flag) in zip(jobs, p2):
    g = "" if abs(dv) <= GUARD_MV else "  VBBF DRIFT OVER THE LIMIT"
    print(f"code {c:2d}  Vctrl {vc:.2f} V  ring {f:8.1f} MHz  vg {vg:.4f} V  vbbf drift {dv:+.2f} mV{g}{flag}")
