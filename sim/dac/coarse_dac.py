#!/usr/bin/env python3
"""Coarse DAC, Matt's sizing (2026-12-15), schematic check with an ideal reference.
Unit cell 4 x 2/5 um NMOS (1.7 uA, gm/ID about 17); bits 1/2/4/8/16/32 units, switched at the gate (here: on, gate
on vb); base 120 x 2/2 um (about 160 uA, no matching need) with its own same-L diode MDB 18 x 2/2 um fed a second ideal
24 uA (a second set of bias B copies); diode MD = 14 units fed an ideal 24 uA (bias B's output).
Each leg into its own 0 V ammeter on vg (a voltage source).
1) nominal: leg currents at ss / tt / ff, vg = 0.15 and 0.3 V (is 0.15 V enough?), 27 C.
2) Monte Carlo at tt with mismatch: NC independent copies of the whole DAC in one deck (each instance draws its own
   agauss), vg = 0.15 V: step error at every code, worst at 31 -> 32; the limit is 0.4 LSB (fine leg 1.4 coarse steps).

    tools/osic-mac python3 sim/dac/coarse_dac.py
"""
import os
import re
import subprocess
import sys

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "sim", "bias"))
from biaslib import build_dir, nm, run

IREF, NMD, BASE_F, NMDB, NC = 24e-6, 14, 120, 18, 200
BITS = [1, 2, 4, 8, 16, 32]
b = build_dir("coarse_dac")


def dac(k):
    s = f"Ir{k} 0 vb{k} {IREF}\n" + nm(f"MD{k}", f"vb{k}", f"vb{k}", "0", 2, 5, m=4 * NMD)
    for j, u in enumerate(BITS):
        s += nm(f"MB{k}_{j}", f"d{k}_{j}", f"vb{k}", "0", 2, 5, m=4 * u) + f"Va{k}_{j} vg d{k}_{j} 0\n"
    s += f"Irb{k} 0 vbb{k} {IREF}\n" + nm(f"MDB{k}", f"vbb{k}", f"vbb{k}", "0", 2, 2, m=NMDB)
    s += nm(f"MBASE{k}", f"d{k}_b", f"vbb{k}", "0", 2, 2, m=BASE_F) + f"Va{k}_b vg d{k}_b 0\n"
    return s


def currents(log, k):
    return [float(x) for x in re.search(rf"^I{k} (.*)$", log, re.M).group(1).split()]


probe = lambda k: f'echo "I{k} ' + " ".join(f"$&i(Va{k}_{j})" for j in range(len(BITS))) + f' $&i(Va{k}_b) $&v(vb{k})"\n'
# ---- nominal
decks = []
for c in ("ss", "tt", "ff"):
    ctl = ""
    for vg in (0.15, 0.3):
        ctl += f"alter Vg dc={vg}\nop\n" + probe(0).replace('echo "I0', f'echo "N {vg}')
    decks.append((f"nom_{c}", f"* dac {c}\n.lib cornerMOSlv.lib mos_{c}\n.temp 27\nVg vg 0 0.15\n{dac(0)}"
                  f".control\n{ctl}.endc\n.end\n"))
# ---- Monte Carlo
mc = "".join(dac(k) for k in range(NC))
ctl = "op\n" + "".join(probe(k) for k in range(NC))
decks.append(("mc", f"* dac mc\n.lib cornerMOSlv.lib mos_tt_mismatch\n.temp 27\nVg vg 0 0.15\n{mc}"
              f".control\n{ctl}.endc\n.end\n"))
logs = run(b, decks)

print(f"Coarse DAC, ideal {IREF*1e6:.0f} uA into MD ({NMD} units) and into MDB ({NMDB} x 2/2 um); unit 4 x 2/5 um; "
      f"base {BASE_F} x 2/2 um; 27 C")
print(f"{'corner':>6} {'vg V':>5} {'LSB uA':>7} " + " ".join(f"{'b'+str(j)+'/LSB':>7}" for j in range(6))
      + f" {'base uA':>8} {'full uA':>8} {'vb V':>6}")
nom = {}
for c in ("ss", "tt", "ff"):
    for line in logs[f"nom_{c}"].splitlines():
        p = line.split()
        if p and p[0] == "N":
            vg = float(p[1]); i = [abs(float(x)) for x in p[2:9]]; vb = float(p[9])
            lsb = i[0]
            nom[(c, vg)] = i
            print(f"{c:>6} {vg:5.2f} {lsb*1e6:7.3f} " + " ".join(f"{i[j]/lsb:7.3f}" for j in range(6))
                  + f" {i[6]*1e6:8.1f} {(sum(i[:6])+i[6])*1e6:8.1f} {vb:6.3f}")
for c in ("ss", "tt", "ff"):
    a, z = sum(nom[(c, 0.15)][:7]), sum(nom[(c, 0.3)][:7])
    print(f"{c}: full-scale current at vg 0.15 V is {(a/z-1)*100:+.2f} % against 0.3 V (saturation check)")

# ---- MC: step sizes in LSB (LSB = this chip's average step = full bits / 63)
steps = []
worst = []
for k in range(NC):
    i = [abs(x) for x in currents(logs["mc"], k)][:6]
    lsb = sum(i) / 63
    codes = np.array([sum(i[j] for j in range(6) if (n >> j) & 1) for n in range(64)])
    st = np.diff(codes) / lsb
    steps.append(st)
    worst.append(st[31])
steps = np.array(steps)
w = np.array(worst)
print(f"\nMonte Carlo, tt with mismatch, {NC} chips, vg 0.15 V: step 31->32 in LSB: mean {w.mean():.3f}, "
      f"sigma {w.std():.4f}; 4-sigma range {w.mean()-4*w.std():.3f} .. {w.mean()+4*w.std():.3f}")
print(f"largest step on any chip, any code: {steps.max():.3f} LSB; smallest {steps.min():.3f} LSB "
      f"(limits: < 1.4 for no gaps, > 0 for monotonic)")
ss = steps.std(axis=0)
print("sigma of each step (LSB), codes 0->1 .. 62->63, the major carries: "
      f"15->16 {ss[15]:.4f}, 31->32 {ss[31]:.4f}, 47->48 {ss[47]:.4f}; a single unit step {ss[0]:.4f}")
