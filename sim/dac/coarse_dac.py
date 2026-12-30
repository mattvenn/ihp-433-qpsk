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
    tools/osic-mac python3 sim/dac/coarse_dac.py --pex   # the layout against the xschem sheet (below)

--pex (Claude, 2026-12-29): the whole coarse_dac sheet (switches, RF / CF, RB / CBB, dummies) from its xschem
netlist ("sch"), the layout extraction layout/pex/coarse_dac.spice ("pex", magic C only) and the R+C one
layout/pex/coarse_dac_rc.spice ("rc", layout/gen/rd_pexrc.sh), the same deck:
ideal 24 uA into vb and into vbb, vg held at 0.15 / 0.3 V, ss / tt / ff, 27 C; the current into vg at codes 0, 1,
2, 4, 8, 16, 31, 32, 63 (DC op). Bit j = I(2^j) - I(0), LSB = I(1) - I(0), base = I(0). No Monte Carlo on the
extraction (mismatch is the same model on both). Results: sim/dac/results/coarse_dac_pex.txt.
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
if "--pex" in sys.argv:
    from biaslib import header
    import subprocess as sp
    xs = os.path.join(REPO, "build", "ring_dac", "xs")
    os.makedirs(xs, exist_ok=True)
    sp.run(["xschem", "-n", "-s", "-q", "-x", "-o", xs, "coarse_dac.sch"], cwd=os.path.join(REPO, "xschem"), check=True,
           capture_output=True)
    t = open(os.path.join(xs, "coarse_dac.spice")).read()
    t = re.sub(r"^\*\*\.subckt", ".subckt", t, flags=re.M)
    t = re.sub(r"^\*\*\.ends", ".ends", t, flags=re.M)
    t = re.sub(r"^\.end\s*$", "", t, flags=re.M)
    sch_path = os.path.join(xs, "coarse_dac_sub.spice")
    open(sch_path, "w").write(t)
    NETS = {"sch": sch_path, "pex": os.path.join(REPO, "layout", "pex", "coarse_dac.spice"),
            "rc": os.path.join(REPO, "layout", "pex", "coarse_dac_rc.spice")}   # R+C (layout/gen/rd_pexrc.sh)
    CODES = [0, 1, 2, 4, 8, 16, 31, 32, 63]
    bp = build_dir("coarse_dac_pex")
    decks = []
    for var, path in NETS.items():
        for c in ("ss", "tt", "ff"):
            src = "".join(f"Vb{j} b{j} 0 0\nVbn{j} bn{j} 0 1.2\n" for j in range(6))
            ctl = ""
            for vg in (0.15, 0.3):
                for code in CODES:
                    ctl += f"alter Vg dc={vg}\n" + "".join(
                        f"alter Vb{j} dc={1.2 if (code >> j) & 1 else 0}\nalter Vbn{j} dc={0 if (code >> j) & 1 else 1.2}\n"
                        for j in range(6))
                    ctl += f'op\necho "P {vg} {code} $&i(Vg) $&v(xdac.vbf) $&v(xdac.vbbf) $&v(vb)"\n'
            decks.append((f"{var}_{c}", f"* coarse_dac {var} {c}\n{header(c)}.temp 27\n.include {path}\n"
                          f"Ir 0 vb {IREF}\nIrb 0 vbb {IREF}\nVg vg 0 0.15\n{src}"
                          "Xdac vb vbb b0 b1 b2 b3 b4 b5 bn0 bn1 bn2 bn3 bn4 bn5 vg 0 coarse_dac\n"
                          f".control\n{ctl}.endc\n.end\n"))
    logs = run(bp, decks)
    out = ["Coarse DAC sheet, xschem netlist (sch) against the layout extraction (pex, layout/pex/coarse_dac.spice, "
           "magic C only; rc, layout/pex/coarse_dac_rc.spice, R+C); 31>32-1 = step 31 -> 32 minus 1, in LSB; ideal 24 uA into vb and vbb, 27 C, DC op",
           f"{'corner':>6} {'vg V':>5} {'net':>4} {'LSB uA':>7} " + " ".join(f"{'b' + str(j) + '/LSB':>7}" for j in range(6))
           + f" {'base uA':>8} {'full uA':>8} {'vbf V':>7} {'vbbf V':>7} {'31>32-1':>8}"]
    for c in ("ss", "tt", "ff"):
        for vg in (0.15, 0.3):
            for var in NETS:
                I, V = {}, {}
                for line in logs[f"{var}_{c}"].splitlines():
                    p = line.split()
                    if p and p[0] == "P" and float(p[1]) == vg:
                        I[int(p[2])] = -float(p[3])
                        V[int(p[2])] = (float(p[4]), float(p[5]))
                lsb = I[1] - I[0]
                out.append(f"{c:>6} {vg:5.2f} {var:>4} {lsb * 1e6:7.4f} "
                           + " ".join(f"{(I[1 << j] - I[0]) / lsb:7.3f}" for j in range(6))
                           + f" {I[0] * 1e6:8.2f} {I[63] * 1e6:8.2f} {V[0][0]:7.4f} {V[0][1]:7.4f}"
                           + f" {(I[32] - I[31]) / lsb - 1:+8.4f}")
    bad = [k for k, v in logs.items() for w in ("singular", "rror", "too small") if w in v]
    out.append("ngspice logs: " + ("clean" if not bad else "PROBLEMS in " + ", ".join(bad)))
    txt = "\n".join(out) + "\n"
    print(txt)
    # TAG=<suffix> keeps earlier results: sim/dac/results/coarse_dac_pex<suffix>.txt
    open(os.path.join(REPO, "sim", "dac", "results", f"coarse_dac_pex{os.environ.get('TAG', '')}.txt"), "w").write(txt)
    sys.exit(0)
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
