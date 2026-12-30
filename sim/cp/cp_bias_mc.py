#!/usr/bin/env python3
"""Mismatch of the charge pump's bias chain (Claude, 2026-12-30, for Matt's choice of MNR's size).

Chain (Matt): a third output on bias B, k PTAT + k CTAT PMOS fingers (2/4 um, as bias B's own outputs, gates on its
n2 / zc), sends a current down a wire into the charge pump's local NMOS diode MNR (k fingers of 2/1 um, as MNS),
which MNS (80 fingers of 2/1 um, the DN sink) mirrors: I_cp = 80 / k x I_wire, about 178 uA.
Step 1: a nominal operating point of bias B's schematic (tt, loaded by the DAC's two diodes as in the PLL) gives the
gate voltages n2 and zc. Step 2: NC chips in one deck, every finger its own instance (the PDK draws the mismatch once
per instance), gates on ideal n2 / zc, mos_tt_mismatch; MNS's drain held at --vy. Only this chain's mismatch: bias B's
own core and the resistor corner (about +-10 %) come on top.

    tools/osic-mac python3 sim/cp/cp_bias_mc.py [--k 2,4,8] [--nc 200] [--vy 0.3]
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
ap.add_argument("--k", default="2,4,8", help="fingers of MNR (and k PTAT + k CTAT at bias B)")
ap.add_argument("--nc", type=int, default=200)
ap.add_argument("--vy", type=float, default=0.3, help="MNS drain voltage (V)")
ap.add_argument("--vdd", type=float, default=1.2)
A = ap.parse_args()
KS = [int(x) for x in A.k.split(",")]

sch = open(os.path.join(REPO, "build", "xschem", "pll_top.spice")).read()
bias_sub = re.search(r"^\.subckt bias_ref_b\b.*?^\.ends", sch, re.M | re.S).group(0)
LIB = ".lib cornerMOSlv.lib mos_{c}\n.lib cornerRES.lib res_typ\n.temp 27\n"

b = build_dir("cp_bias_mc")
nom = f"""* bias B nominal op, DAC diodes as loads
{LIB.format(c='tt')}{bias_sub}
Vdd vdd 0 {A.vdd}
Xb vdd 0 vb vbb bicp bhv bias_ref_b
XMD vb vb 0 0 sg13_lv_nmos w=2u l=5u ng=1 m=56
XMDB vbb vbb 0 0 sg13_lv_nmos w=2u l=2u ng=1 m=18
.control
op
echo "NOM $&v(xb.n2) $&v(xb.zc) $&v(vb)"
.endc
.end
"""
log = run(b, [("nom", nom)])["nom"]
n2, zc, vb = map(float, re.search(r"NOM (\S+) (\S+) (\S+)", log).groups())
print(f"bias B nominal (tt, 27 C, {A.vdd} V): n2 {n2:.4f} V, zc {zc:.4f} V, vb {vb:.4f} V")


def deck(k, nc, corner):
    s = ""
    for c in range(nc):
        for f in range(k):
            s += f"XP{c}_{f} w{c} gp vdd vdd sg13_lv_pmos w=2u l=4u ng=1 m=1\n"
            s += f"XC{c}_{f} w{c} gc vdd vdd sg13_lv_pmos w=2u l=4u ng=1 m=1\n"
            s += f"XR{c}_{f} w{c} w{c} 0 0 sg13_lv_nmos w=2u l=1u ng=1 m=1\n"
        for f in range(80):
            s += f"XS{c}_{f} y{c} w{c} 0 0 sg13_lv_nmos w=2u l=1u ng=1 m=1\n"
        s += f"Vy{c} vy y{c} 0\n"
    # echo prints 6 digits: print each current's offset from 160 uA, so the resolution is about 1 pA
    ctl = "op\n" + "".join(f'let d{c} = abs(i(Vy{c})) - 160e-6\necho "I{c} $&d{c}"\n' for c in range(nc))
    return (f"* cp bias chain k={k}\n{LIB.format(c=corner)}Vdd vdd 0 {A.vdd}\nVgp gp 0 {n2}\nVgc gc 0 {zc}\n"
            f"Vy vy 0 {A.vy}\n{s}.control\n{ctl}.endc\n.end\n")


decks = []
for k in KS:
    decks += [(f"nom_k{k}", deck(k, 1, "tt")), (f"mc_k{k}", deck(k, A.nc, "tt_mismatch"))]
logs = run(b, decks)
rows = []
for k in KS:
    i0 = 160e-6 + float(re.search(r"^I0 (\S+)", logs[f"nom_k{k}"], re.M).group(1))
    i = np.array([160e-6 + float(re.search(rf"^I{c} (\S+)", logs[f"mc_k{k}"], re.M).group(1)) for c in range(A.nc)])
    dup = len(set(np.round(i, 11))) < A.nc   # 10 pA bins
    rows.append((k, i0, i.mean(), i.std() / i.mean(), dup))
out = [f"Charge-pump bias chain mismatch, tt 27 C, {A.vdd} V, MNS drain {A.vy} V, {A.nc} chips per row "
       f"(sim/cp/cp_bias_mc.py, 2026-12-30)",
       f"gates: n2 {n2:.4f} V, zc {zc:.4f} V (bias B nominal); every finger its own instance",
       "| MNR fingers | bias B fingers | MNS / MNR | wire current (nominal) | I_cp nominal | I_cp sigma | 3 sigma | duplicates |",
       "|---|---|---|---|---|---|---|---|"]
for k, i0, m, sd, dup in rows:
    out.append(f"| {k} | {k} + {k} | {80 // k} | {i0 * k / 80 * 1e6:.2f} uA | {i0 * 1e6:.1f} uA | {sd * 100:.2f} % | "
               f"{3 * sd * 100:.2f} % | {'YES' if dup else 'none'} |")
txt = "\n".join(out)
print(txt)
os.makedirs(os.path.join(REPO, "sim", "cp", "results"), exist_ok=True)
open(os.path.join(REPO, "sim", "cp", "results", "cp_bias_mc.txt"), "w").write(txt + "\n")
for name, lg in logs.items():
    if re.search(r"singular|Transient op started", lg, re.I):
        print(f"WARNING {name}: singular / transient op in the log")
