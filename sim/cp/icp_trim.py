#!/usr/bin/env python3
"""Can one start-up frequency reading tell the firmware the loop gain? (Claude, 2026-12-30, for Matt's I_cp trim.)

Loop gain ~ I_cp x Kvco, Kvco = fine-leg gm x ring MHz/uA at 1.74 GHz. Both I_cp (bias B, Matt's 9 + 9 PTAT / CTAT
fingers into MNR 8 x 2/4 um (2/1 until 2026-12-30), MNS x 10) and the fine leg's gm (its rppd) move with the resistor corner. The predictor is
what the chip can measure alone: the ring frequency at a fixed coarse code with Vctrl held (the calibration's hold point).
At each MOS corner x resistor corner (27 C, 1.2 V), from the xschem netlists (build/xschem/pll_top.spice):
  - one deck: bias B + coarse DAC (fixed code) + ring + fine leg (Vctrl held) + the I_cp output: op gives I_cp,
    a 40 ns transient gives the ring frequency (the predictor);
  - one DC sweep of the fine leg (vg held 0.28 V): gm where its output is 2 uA;
  - ring MHz/uA at 1.74 GHz per MOS corner from sim/vco/results/ring_vco_pex_relayout.txt (no resistor in the ring;
    the calibration brings it to the same current at every resistor corner).

    tools/osic-mac python3 sim/cp/icp_trim.py [--code 29] [--vctrl 0.64] [--temp 27] [--vdd 1.2]
"""
import argparse
import os
import re
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "sim", "bias"))
from biaslib import build_dir, run

ap = argparse.ArgumentParser()
ap.add_argument("--code", type=int, default=29)
ap.add_argument("--vctrl", type=float, default=0.64)
ap.add_argument("--temp", type=float, default=27)
ap.add_argument("--vdd", type=float, default=1.2)
A = ap.parse_args()
MOS, RES = ["ss", "tt", "ff"], ["res_bcs", "res_typ", "res_wcs"]
KRING = {"ss": 5.80, "tt": 6.15, "ff": 6.55}   # MHz/uA at 1.74 GHz (ss at 1.16 V, ff at 1.26 V: the nearest runs)

sch = open(os.path.join(REPO, "build", "xschem", "pll_top.spice")).read()
sub = lambda n: re.search(rf"^\.subckt {n}\b.*?^\.ends", sch, re.M | re.S).group(0)
bias = sub("bias_ref_b").replace(".subckt bias_ref_b vdd vss vb vbb icp_ref hv_ref",
                                 ".subckt bias_ref_b vdd vss vb vbb icp_ref hv_ref n2 zc", 1)   # ports since 2026-12-30
subs = "\n".join([bias, sub("coarse_dac"), sub("ring_vco"), sub("fine_leg")])
bn = " ".join("vdd" if (A.code >> j) & 1 else "0" for j in range(6))
bb = " ".join("0" if (A.code >> j) & 1 else "vdd" for j in range(6))
lib = lambda m, r: f".lib cornerMOSlv.lib mos_{m}\n.lib cornerRES.lib {r}\n.temp {A.temp:g}\n"
b = build_dir("icp_trim")
decks = []
for m in MOS:
    for r in RES:
        decks.append((f"ring_{m}_{r}", f"""* bias B + DAC code {A.code} + ring + fine leg, I_cp output
{lib(m, r)}{subs}
Vdd vdd 0 {A.vdd}
Vc vctrl 0 {A.vctrl}
Xb vdd 0 vb vbb bicp bhv n2 zc bias_ref_b
Xd vb vbb {bn} {bb} vg 0 coarse_dac
Xr vg ck ck4 vdd 0 ring_vco
Xf vctrl vg vdd 0 fine_leg
XP lv n2 vdd vdd sg13_lv_pmos w=2u l=4u ng=1 m=9
XC lv zc vdd vdd sg13_lv_pmos w=2u l=4u ng=1 m=9
Vm lv lvm 0
XMNR lvm lvm 0 0 sg13_lv_nmos w=2u l=4u ng=1 m=8
.nodeset v(vg)=0.25
.ic v(xr.n1)=0 v(xr.n2)={A.vdd} v(xr.n3)=0 v(xr.n4)={A.vdd} v(xr.n5)=0
.control
op
echo "IMNR $&i(Vm)"
save v(ck)
tran 2p 40n
wrdata ring_{m}_{r}.dat v(ck)
.endc
.end
"""))
        decks.append((f"fine_{m}_{r}", f"""* fine leg gm
{lib(m, r)}{sub("fine_leg")}
Vdd vdd 0 {A.vdd}
Vc vctrl 0 0.6
Xf vctrl o vdd 0 fine_leg
Vvg o 0 0.28
.control
dc Vc 0.3 1.0 0.002
wrdata fine_{m}_{r}.dat i(Vvg)
.endc
.end
"""))
logs = run(b, decks)


def freq(path):
    a = np.loadtxt(path)
    t, v = a[:, 0], a[:, 1]
    k = np.where((v[:-1] < A.vdd / 2) & (v[1:] >= A.vdd / 2))[0]
    tc = t[k] + (A.vdd / 2 - v[k]) / (v[k + 1] - v[k]) * (t[k + 1] - t[k])
    tc = tc[tc > 15e-9]
    return (len(tc) - 1) / (tc[-1] - tc[0])


R = {}
for m in MOS:
    for r in RES:
        icp = 10 * abs(float(re.search(r"IMNR (\S+)", logs[f"ring_{m}_{r}"]).group(1)))
        f = freq(os.path.join(b, f"ring_{m}_{r}.dat"))
        a = np.loadtxt(os.path.join(b, f"fine_{m}_{r}.dat"))
        vc, io = a[:, 0], -a[:, 1]
        v0 = np.interp(2e-6, io, vc)
        gm = np.interp(v0, vc, np.gradient(io, vc))
        R[(m, r)] = dict(icp=icp, f=f, gm=gm, kv=gm * 1e6 * KRING[m], g=icp * gm * KRING[m])
        for k in (f"ring_{m}_{r}", f"fine_{m}_{r}"):
            if re.search(r"singular|Transient op started", logs[k], re.I):
                print(f"WARNING {k}: singular / transient op")
ref = R[("tt", "res_typ")]
out = [f"Loop gain against a start-up frequency reading (sim/cp/icp_trim.py, 2026-12-30): code {A.code}, Vctrl held "
       f"{A.vctrl} V, {A.temp:g} C, {A.vdd} V; I_cp = 9 + 9 bias B fingers into MNR (8), x10; Kvco = fine-leg gm x ring "
       f"MHz/uA (ss 5.80 / tt 6.15 / ff 6.55)",
       "| MOS | resistors | ring at the fixed code | f / f(tt, typ) | I_cp | fine gm | Kvco | loop gain / tt typ |",
       "|---|---|---|---|---|---|---|---|"]
xs, ys = [], []
for m in MOS:
    for r in RES:
        d = R[(m, r)]
        x, y = d["f"] / ref["f"], d["g"] / ref["g"]
        xs.append(x); ys.append(y)
        out.append(f"| {m} | {r} | {d['f'] / 1e6:.0f} MHz | {x:.3f} | {d['icp'] * 1e6:.1f} uA | {d['gm'] * 1e6:.2f} uA/V | "
                   f"{d['kv']:.1f} MHz/V | {y:.3f} |")
xs, ys = np.array(xs), np.array(ys)
p = np.polyfit(np.log(xs), np.log(ys), 1)
res = ys / np.exp(np.polyval(p, np.log(xs)))
out.append(f"fit: loop gain = (f / f_tt)^{p[0]:.2f} x {np.exp(p[1]):.3f}; residual {100 * (res.min() - 1):+.1f} .. "
           f"{100 * (res.max() - 1):+.1f} % (what a trim chosen from the reading leaves, before trim steps and mismatch)")
txt = "\n".join(out)
print(txt)
open(os.path.join(REPO, "sim", "cp", "results", "icp_trim.txt"), "w").write(txt + "\n")
